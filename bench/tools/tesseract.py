"""Tesseract, run locally. It has no table output."""
import os

import pypdfium2 as pdfium
import pytesseract

from .base import Extraction, Tool

# One thread per page. Tesseract's own threading is often slower than none.
os.environ.setdefault("OMP_THREAD_LIMIT", "1")


class Tesseract(Tool):
    def call(self, pdf_path):
        doc = pdfium.PdfDocument(str(pdf_path))
        img = doc[0].render(scale=300 / 72).to_pil().convert("L")
        doc.close()
        d = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        return {"width": img.width, "height": img.height, "data": d,
                "version": str(pytesseract.get_tesseract_version())}

    def parse(self, raw):
        d, w, h = raw["data"], raw["width"], raw["height"]
        words, lines = [], {}
        for i, t in enumerate(d["text"]):
            if not t.strip():
                continue
            x, y = d["left"][i], d["top"][i]
            words.append({"text": t, "box": [x / w, y / h, (x + d["width"][i]) / w, (y + d["height"][i]) / h]})
            lines.setdefault((d["block_num"][i], d["par_num"][i], d["line_num"][i]), []).append(t)
        return Extraction("\n".join(" ".join(ws) for ws in lines.values()), words, None)
