from .azure_di import AzureDI
from .native import Native
from .reducto import Reducto
from .tesseract import Tesseract
from .textract import Textract

REGISTRY = {t.name: t for t in [
    Native("native"),
    Tesseract("tesseract"),
    Textract("textract-detect", 0.0015, True, {"analyze": False}),
    Textract("textract-analyze", 0.015, True, {"analyze": True}),
    Reducto("reducto", 0.01, True),  # r-1 parse: $10 / 1,000 pages (reducto.ai/pricing, Dec 2026)
    AzureDI("azure-layout", 0.01, True, {"model": "prebuilt-layout"}),  # S0 prebuilt layout: $10 / 1,000 pages (Azure retail price API, Dec 2026)
]}
