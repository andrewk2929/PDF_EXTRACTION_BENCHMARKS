import json

import numpy as np
import pytest

from bench.corpus import TEMPLATES, generate
from bench.degrade import move_box, skew
from bench.metrics import score_page
from bench.tools.registry import REGISTRY


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    out = tmp_path_factory.mktemp("clean")
    generate(out)
    return out


def test_same_seed_gives_same_files(clean, tmp_path):
    generate(tmp_path)
    for p in clean.iterdir():
        assert p.read_bytes() == (tmp_path / p.name).read_bytes()


def test_answer_key_matches_what_is_printed(clean):
    """The clean text layer is exact, so any gap here is an answer-key bug."""
    tool = REGISTRY["native"]
    keys = [json.loads(p.read_text()) for p in sorted(clean.glob("*.json"))]
    assert len(keys) == len(TEMPLATES)
    for k in keys:
        s = score_page(k, tool.parse(tool.call(clean / f"{k['id']}.pdf")))
        assert s["word_f1"] == 1, k["id"]
        assert s["words_located"] == 1, k["id"]
        # Court captions and the two-column report have side-by-side text,
        # which a plain text layer really does scramble.
        if k["doc_type"] not in ("court_filing", "report"):
            assert s["text_accuracy"] == 1, k["id"]
            assert s["reading_order"] == 1, k["id"]


def test_boxes_follow_the_skew():
    img = np.full((1100, 850), 255, np.uint8)
    img[200:220, 100:300] = 0
    turned, m = skew(img, 1.2)
    ys, xs = np.where(turned < 128)
    x0, y0, x1, y1 = move_box([100 / 850, 200 / 1100, 300 / 850, 220 / 1100], m, 850, 1100)
    assert np.allclose([x0 * 850, y0 * 1100, x1 * 850, y1 * 1100],
                       [xs.min(), ys.min(), xs.max(), ys.max()], atol=2)
