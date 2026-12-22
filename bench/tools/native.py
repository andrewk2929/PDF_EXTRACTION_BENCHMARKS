"""The PDF's own text layer. Free and exact when it exists, empty on scans."""
import pdfplumber

from .base import Extraction, Tool


class Native(Tool):
    def call(self, pdf_path):
        with pdfplumber.open(pdf_path) as pdf:
            p = pdf.pages[0]
            w, h = float(p.width), float(p.height)
            return {"text": p.extract_text() or "", "tables": p.extract_tables(),
                    "words": [{"text": x["text"], "box": [x["x0"] / w, x["top"] / h, x["x1"] / w, x["bottom"] / h]}
                              for x in p.extract_words()]}

    def parse(self, raw):
        tables = [[[c or "" for c in row] for row in t] for t in raw["tables"]]
        return Extraction(raw["text"], raw["words"], tables)
