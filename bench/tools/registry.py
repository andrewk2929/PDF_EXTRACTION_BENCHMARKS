from .native import Native
from .tesseract import Tesseract
from .textract import Textract

REGISTRY = {t.name: t for t in [
    Native("native"),
    Tesseract("tesseract"),
    Textract("textract-detect", 0.0015, True, {"analyze": False}),
    Textract("textract-analyze", 0.015, True, {"analyze": True}),
]}
