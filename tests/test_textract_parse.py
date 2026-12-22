"""Checks the parser against small hand-written responses in Textract's
documented block format. These are test inputs, not Textract output."""
from bench.tools.registry import REGISTRY


def box(x):
    return {"BoundingBox": {"Left": x, "Top": 0.1, "Width": 0.1, "Height": 0.02}}


def block(kind, i, text=None, kids=(), **kw):
    b = {"BlockType": kind, "Id": i, "Geometry": box(0.1), **kw}
    if text:
        b["Text"] = text
    if kids:
        b["Relationships"] = [{"Type": "CHILD", "Ids": list(kids)}]
    return b


LINES = [block("LINE", "l1", "left one", ["w1"]), block("LINE", "l2", "right one"),
         block("LINE", "l3", "left two"), block("LINE", "l4", "page 1"), block("WORD", "w1", "left")]


def test_detect_keeps_line_order_and_reports_no_tables():
    ex = REGISTRY["textract-detect"].parse({"Blocks": LINES})
    assert ex.text == "left one\nright one\nleft two\npage 1"
    assert ex.tables is None
    assert [round(v, 6) for v in ex.words[0]["box"]] == [0.1, 0.1, 0.2, 0.12]


def test_analyze_uses_layout_order_without_losing_or_repeating_lines():
    layout = [block("LAYOUT_LIST", "a", kids=["b"]), block("LAYOUT_TEXT", "b", kids=["l1", "l3"]),
              block("LAYOUT_TEXT", "c", kids=["l2"])]
    ex = REGISTRY["textract-analyze"].parse({"Blocks": LINES + layout})
    assert ex.text == "left one\nleft two\nright one\npage 1"


def test_analyze_builds_table_grid():
    raw = [block("TABLE", "t", kids=["c1", "c2"]),
           block("CELL", "c1", kids=["w1"], RowIndex=1, ColumnIndex=1),
           block("CELL", "c2", RowIndex=2, ColumnIndex=2), block("WORD", "w1", "Item")]
    assert REGISTRY["textract-analyze"].parse({"Blocks": raw}).tables == [[["Item", ""], ["", ""]]]
