"""What every tool adapter must provide.

To add a tool: write a module with a Tool subclass and list it in REGISTRY
in bench/tools/registry.py.
"""
from dataclasses import dataclass, field


@dataclass
class Extraction:
    text: str
    # [{"text": str, "box": [x0, y0, x1, y1]}], page fractions from the top left.
    # None means the tool does not return word boxes.
    words: list | None = None
    # [[[cell, ...], ...], ...]. None means the tool does not return tables.
    tables: list | None = None


@dataclass
class Tool:
    name: str = ""
    usd_per_page: float = 0.0  # list price, ignoring free tiers
    paid: bool = False  # paid tools need --max-calls so a bug can't run up a bill
    settings: dict = field(default_factory=dict)

    def call(self, pdf_path):
        """Run the tool. Return its raw response as JSON-serialisable data."""
        raise NotImplementedError

    def parse(self, raw):
        """Turn a raw response into an Extraction. Must not call the tool."""
        raise NotImplementedError
