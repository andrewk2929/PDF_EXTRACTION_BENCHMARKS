"""Azure AI Document Intelligence, prebuilt-layout model (hosted).

Layout returns the page text in reading order (`content`), word polygons and
tables with row and column indexes, which covers every metric.

Needs DOCUMENTINTELLIGENCE_ENDPOINT and DOCUMENTINTELLIGENCE_API_KEY (read
from .env by `python -m bench`).
"""
import os
from pathlib import Path

from .base import Extraction, Tool


class AzureDI(Tool):
    def call(self, pdf_path):
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        from azure.core.credentials import AzureKeyCredential
        client = DocumentIntelligenceClient(os.environ["DOCUMENTINTELLIGENCE_ENDPOINT"],
                                            AzureKeyCredential(os.environ["DOCUMENTINTELLIGENCE_API_KEY"]))
        with open(Path(pdf_path), "rb") as f:
            result = client.begin_analyze_document(self.settings["model"], body=f).result()
        return result.as_dict()

    def parse(self, raw):
        words = []
        for page in raw.get("pages", []):
            w, h = page["width"], page["height"]
            for wd in page.get("words", []):
                xs, ys = wd["polygon"][0::2], wd["polygon"][1::2]
                words.append({"text": wd["content"], "box": [min(xs) / w, min(ys) / h, max(xs) / w, max(ys) / h]})

        tables = []
        for t in raw.get("tables", []):
            grid = [[""] * t["columnCount"] for _ in range(t["rowCount"])]
            for c in t["cells"]:
                # A spanned cell fills every slot it covers, so later cells keep their positions.
                for dr in range(c.get("rowSpan", 1)):
                    for dc in range(c.get("columnSpan", 1)):
                        grid[c["rowIndex"] + dr][c["columnIndex"] + dc] = c.get("content", "")
            tables.append(grid)
        return Extraction(raw.get("content", ""), words, tables)
