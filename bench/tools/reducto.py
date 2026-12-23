"""Reducto parse API (hosted).

Settings: default model (r-1), default hybrid extraction (OCR plus any text
layer), one chunk per document so blocks stay in Reducto's reading order,
tables as HTML so cell structure can be read back, OCR word boxes returned,
figure summaries off (they add text that is not on the page).

Needs REDUCTO_API_KEY (read from .env by `python -m bench`).
"""
import html
import os
import re
from html.parser import HTMLParser
from pathlib import Path

from .base import Extraction, Tool


class _TableHTML(HTMLParser):
    """HTML <table> -> list of grids. Spanned cells repeat their text so the
    row and column positions of later cells stay right."""

    def __init__(self):
        super().__init__()
        self.tables, self._rows, self._row, self._cell, self._span = [], None, None, None, (1, 1)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self._rows = []
        elif tag == "tr" and self._rows is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
            self._span = (int(a.get("rowspan") or 1), int(a.get("colspan") or 1))
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append((" ".join("".join(self._cell).split()), *self._span))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self._rows.append(self._row)
            self._row = None
        elif tag == "table" and self._rows is not None:
            self.tables.append(_grid(self._rows))
            self._rows = None


def _grid(rows):
    grid, taken = [], {}
    for r, row in enumerate(rows):
        out, c = [], 0
        for text, rs, cs in row:
            while (r, c) in taken:
                out.append(taken.pop((r, c)))
                c += 1
            for dc in range(cs):
                out.append(text)
                for dr in range(1, rs):
                    taken[(r + dr, c + dc)] = text
            c += cs
        while (r, c) in taken:
            out.append(taken.pop((r, c)))
            c += 1
        grid.append(out)
    return grid


def html_tables(html):
    p = _TableHTML()
    p.feed(html)
    return p.tables


def _md_table(text):
    """Markdown pipe table -> grid, in case Reducto ignores the HTML setting."""
    rows = [l.strip() for l in text.strip().splitlines() if l.strip().startswith("|")]
    rows = [r for r in rows if not re.fullmatch(r"\|[\s:|-]+\|?", r)]
    return [[c.strip() for c in r.strip("|").split("|")] for r in rows] if rows else None


def _plain(content):
    """Reducto marks up text blocks with inline HTML (<b>, <i>, &lt;). The
    markup is formatting, not page text, so strip it before scoring."""
    content = re.sub(r"<br\s*/?>", "\n", content, flags=re.I)
    # Only known formatting tags. Reducto sometimes leaves page text such as
    # "<jwatson@example.com>" unescaped, and a generic tag pattern would delete it.
    content = re.sub(r"</?(?:b|i|u|s|em|strong|sup|sub|span|p|mark|strike|del|ins|code|a)(?:\s[^>]*)?>",
                     "", content, flags=re.I)
    return html.unescape(content)


class Reducto(Tool):
    def call(self, pdf_path):
        from reducto import Reducto as Client
        client = Client(api_key=os.environ["REDUCTO_API_KEY"])
        up = client.upload(file=Path(pdf_path))
        r = client.parse.run(
            input=up.file_id,
            enhance={"summarize_figures": False},
            formatting={"table_output_format": "html"},
            retrieval={"chunking": {"chunk_mode": "disabled"}},
            settings={"return_ocr_data": True},
        )
        raw = r.model_dump(mode="json")
        # pdf_url is a presigned S3 link with live credentials; studio_link points
        # into our Reducto account. Neither is needed for scoring, and raw
        # responses are committed, so drop both.
        raw.pop("pdf_url", None)
        raw.pop("studio_link", None)
        return raw

    def parse(self, raw):
        res = raw["result"]
        if res.get("type") != "full":
            raise ValueError("Reducto returned a URL result; it was not fetched")
        lines, tables = [], []
        for chunk in res["chunks"]:
            for b in chunk["blocks"]:
                content = b.get("content") or ""
                if b["type"] == "Table":
                    grids = html_tables(content) if "<t" in content else ([_md_table(content)] if _md_table(content) else [])
                    tables.extend(grids)
                    # The reading text gets the table row by row, cells separated by spaces.
                    lines.extend(" ".join(c for c in row if c) for g in grids for row in g)
                    if not grids:
                        lines.append(content)
                else:
                    lines.append(_plain(content))
        words = None
        ocr = res.get("ocr")
        if ocr and ocr.get("words"):
            words = [{"text": w["text"], "box": [w["bbox"]["left"], w["bbox"]["top"],
                                                 w["bbox"]["left"] + w["bbox"]["width"],
                                                 w["bbox"]["top"] + w["bbox"]["height"]]}
                     for w in ocr["words"]]
        return Extraction("\n".join(l for l in lines if l.strip()), words, tables)
