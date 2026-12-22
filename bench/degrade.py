"""Turn clean PDFs into image-only scans with a matching answer key.

Skew is applied here, not by Augraphy, because we need the exact transform to
move the answer key's word boxes along with the pixels. Augraphy supplies the
ink and paper damage, which moves nothing.
"""
import io
import json
import random
from pathlib import Path

import cv2
import numpy as np
import pypdfium2 as pdfium
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

DPI = 200
LEVELS = ("light", "photocopy", "fax")


def rasterize(pdf):
    doc = pdfium.PdfDocument(str(pdf))
    img = doc[0].render(scale=DPI / 72).to_pil().convert("L")
    doc.close()
    return np.array(img)


def skew(img, degrees):
    h, w = img.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), degrees, 1.0)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_CUBIC, borderValue=255), m


def move_box(box, m, w, h):
    x0, y0, x1, y1 = box
    pts = np.array([[x0 * w, y0 * h, 1], [x1 * w, y0 * h, 1], [x0 * w, y1 * h, 1], [x1 * w, y1 * h, 1]])
    q = pts @ m.T
    return [float(q[:, 0].min() / w), float(q[:, 1].min() / h),
            float(q[:, 0].max() / w), float(q[:, 1].max() / h)]


def damage(img, level, seed):
    rng = np.random.default_rng(seed)
    if level == "light":
        img = cv2.GaussianBlur(img, (0, 0), 0.7)
        return np.clip(img * 0.95 + rng.normal(6, 4, img.shape), 0, 255).astype(np.uint8)
    if level == "photocopy":
        from augraphy import AugraphyPipeline, DirtyDrum, InkBleed, LowInkRandomLines
        random.seed(seed)
        np.random.seed(seed)
        cv2.setRNGSeed(seed)
        pipe = AugraphyPipeline(
            ink_phase=[InkBleed(intensity_range=(0.3, 0.5), kernel_size=(3, 3), severity=(0.2, 0.3), p=1),
                       LowInkRandomLines(count_range=(4, 8), p=1)],
            paper_phase=[],
            post_phase=[DirtyDrum(line_width_range=(1, 3), line_concentration=0.05, direction=0,
                                  noise_intensity=0.4, p=1)])
        out = np.asarray(pipe(cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)))
        if out.shape[:2] != img.shape:
            raise ValueError("Augraphy changed the page size, so the boxes would no longer match")
        out = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY) if out.ndim == 3 else out
        out = cv2.GaussianBlur(out, (0, 0), 1.0)
        return np.clip(out + rng.normal(0, 12, out.shape), 0, 255).astype(np.uint8)
    if level == "fax":  # standard fax: half vertical resolution, one bit per pixel
        h, w = img.shape
        small = cv2.resize(img, (w, h // 2), interpolation=cv2.INTER_AREA)
        small = np.where(small + rng.normal(0, 22, small.shape) < 168, 0, 255).astype(np.uint8)
        small[rng.random(small.shape) < 0.002] = 0
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
    raise ValueError(level)


def write_scan(img, pdf, level):
    """Fax is one-bit and lossless. The others are JPEG, as scanners save them."""
    buf = io.BytesIO()
    if level == "fax":
        Image.fromarray(img).save(buf, "PNG")
    else:
        Image.fromarray(img).save(buf, "JPEG", quality=80)
    buf.seek(0)
    c = canvas.Canvas(str(pdf), pagesize=(612, 792), invariant=1)
    c.drawImage(ImageReader(buf), 0, 0, 612, 792)
    c.save()


def degrade(clean_dir, out_dir, seed=2026):
    """One scan per document. Levels rotate so every level is represented."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for i, key_path in enumerate(sorted(Path(clean_dir).glob("*.json"))):
        key = json.loads(key_path.read_text())
        level = LEVELS[i % len(LEVELS)]
        limit = {"light": 0.5, "photocopy": 1.2, "fax": 0.8}[level]
        angle = random.Random(seed + i).uniform(0.3, 1) * limit * (-1) ** i
        img, m = skew(rasterize(key_path.with_suffix(".pdf")), angle)
        h, w = img.shape
        write_scan(damage(img, level, seed + i), out / f"{key['id']}.pdf", level)
        key.update(degradation=level, skew_degrees=round(angle, 3),
                   words=[{"text": x["text"], "box": move_box(x["box"], m, w, h)} for x in key["words"]])
        (out / f"{key['id']}.json").write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n")
        n += 1
    return n
