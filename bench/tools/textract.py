"""AWS Textract.

textract-detect   DetectDocumentText: words, lines and boxes.
textract-analyze  AnalyzeDocument with TABLES and LAYOUT: also tables and
                  reading order.

Prices: https://aws.amazon.com/textract/pricing/ (US West, checked Dec 21 2026).
"""
import os
from pathlib import Path

from .base import Extraction, Tool


class Textract(Tool):
    def call(self, pdf_path):
        import boto3
        from botocore.config import Config
        # Region: AWS_REGION, else the one set in `aws configure`, else us-east-1.
        # New-experience AWS projects are tied to one region, so this must follow the profile.
        region = os.environ.get("AWS_REGION") or boto3.session.Session().region_name or "us-east-1"
        client = boto3.client("textract", region_name=region,
                              config=Config(retries={"max_attempts": 3, "mode": "standard"}))
        doc = {"Bytes": Path(pdf_path).read_bytes()}
        if self.settings["analyze"]:
            r = client.analyze_document(Document=doc, FeatureTypes=["TABLES", "LAYOUT"])
        else:
            r = client.detect_document_text(Document=doc)
        r.pop("ResponseMetadata", None)
        return r

    def parse(self, raw):
        blocks = raw["Blocks"]
        by_id = {b["Id"]: b for b in blocks}

        def children(b):
            return [by_id[i] for r in b.get("Relationships", []) if r["Type"] == "CHILD"
                    for i in r["Ids"] if i in by_id]

        def words_in(b):
            return " ".join(c["Text"] for c in children(b) if c["BlockType"] == "WORD")

        words = []
        for b in blocks:
            if b["BlockType"] == "WORD":
                g = b["Geometry"]["BoundingBox"]
                words.append({"text": b["Text"], "box": [g["Left"], g["Top"], g["Left"] + g["Width"],
                                                         g["Top"] + g["Height"]]})

        # LAYOUT blocks come back in reading order. Lists nest other layout
        # blocks, so each line is taken only once. Lines that no layout block
        # claims are appended instead of being lost.
        ordered, seen = [], set()

        def take(b):
            if b["BlockType"] == "LINE":
                if b["Id"] not in seen:
                    seen.add(b["Id"])
                    ordered.append(b["Text"])
            else:
                for c in children(b):
                    take(c)

        for b in blocks:
            if b["BlockType"].startswith("LAYOUT_"):
                take(b)
        for b in blocks:
            if b["BlockType"] == "LINE":
                take(b)

        tables = None
        if self.settings["analyze"]:
            tables = []
            for t in (b for b in blocks if b["BlockType"] == "TABLE"):
                cells = [c for c in children(t) if c["BlockType"] == "CELL"]
                if not cells:
                    continue
                grid = [[""] * max(c["ColumnIndex"] for c in cells)
                        for _ in range(max(c["RowIndex"] for c in cells))]
                for c in cells:
                    grid[c["RowIndex"] - 1][c["ColumnIndex"] - 1] = words_in(c)
                tables.append(grid)
        return Extraction("\n".join(ordered), words, tables)
