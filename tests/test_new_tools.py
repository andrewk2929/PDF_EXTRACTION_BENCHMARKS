from bench.__main__ import redact, scrub
from bench.tools.reducto import _plain, html_tables
from bench.tools.registry import REGISTRY


def test_reducto_plain_keeps_angle_bracket_emails():
    # Reducto sometimes leaves page text like <name@x.com> unescaped.
    got = _plain("<b>FROM:</b> Justin Watson <jwatson@brightwell.example.com><br>A &lt;b&gt; <i>c</i>")
    assert got == "FROM: Justin Watson <jwatson@brightwell.example.com>\nA <b> c"


def test_html_tables_handles_spans():
    html = ("<table><tr><th colspan=2>Head</th><th>X</th></tr>"
            "<tr><td rowspan=2>a</td><td>b</td><td>c</td></tr><tr><td>d</td><td>e</td></tr></table>")
    assert html_tables(html) == [[["Head", "Head", "X"], ["a", "b", "c"], ["a", "d", "e"]]]


def test_reducto_parse_text_tables_words():
    raw = {"result": {"type": "full", "chunks": [{"blocks": [
        {"type": "Title", "content": "<b>Invoice</b>"},
        {"type": "Table", "content": "<table><tr><td>Qty</td><td>Rate</td></tr><tr><td>2</td><td>$5</td></tr></table>"},
    ]}], "ocr": {"words": [{"text": "Invoice", "bbox": {"left": 0.1, "top": 0.2, "width": 0.3, "height": 0.05}}]}}}
    ex = REGISTRY["reducto"].parse(raw)
    assert ex.text == "Invoice\nQty Rate\n2 $5"
    assert ex.tables == [[["Qty", "Rate"], ["2", "$5"]]]
    assert ex.words[0]["box"] == [0.1, 0.2, 0.1 + 0.3, 0.2 + 0.05]


def test_azure_parse_normalises_boxes_and_spans():
    raw = {"content": "Hi there", "pages": [{"width": 8.5, "height": 11, "words": [
        {"content": "Hi", "polygon": [0.85, 1.1, 1.7, 1.1, 1.7, 2.2, 0.85, 2.2]}]}],
        "tables": [{"rowCount": 2, "columnCount": 2, "cells": [
            {"rowIndex": 0, "columnIndex": 0, "columnSpan": 2, "content": "H"},
            {"rowIndex": 1, "columnIndex": 0, "content": "a"}, {"rowIndex": 1, "columnIndex": 1, "content": "b"}]}]}
    ex = REGISTRY["azure-layout"].parse(raw)
    assert ex.text == "Hi there"
    assert [round(v, 3) for v in ex.words[0]["box"]] == [0.1, 0.1, 0.2, 0.2]
    assert ex.tables == [[["H", "H"], ["a", "b"]]]


def test_saved_responses_have_no_live_credentials():
    rec = {"raw": {"pdf_url": "https://b.s3.amazonaws.com/f.pdf?X-Amz-Credential=ASIAXXXX&X-Amz-Signature=ab",
                   "sas": "https://a.blob.core.windows.net/c/f?sv=2024&sig=abc", "page": "https://example.com/a?q=1"}}
    out = scrub(rec)["raw"]
    assert out["pdf_url"] == out["sas"] == "<signed-url-removed>"
    assert out["page"] == "https://example.com/a?q=1"
    msg = redact("User: arn:aws:iam::123456789012:user/x key AKIAABCDEFGHIJKLMNOP")
    assert "123456789012" not in msg and "AKIA" not in msg


def _setup_cache(tmp_path, monkeypatch, saved_sha):
    import json
    from types import SimpleNamespace
    import bench.__main__ as cli
    from bench.tools.base import Tool

    calls = []

    class Fake(Tool):
        def call(self, pdf_path):
            calls.append(pdf_path)
            return {}

    (tmp_path / "corpus" / "scanned").mkdir(parents=True)
    (tmp_path / "corpus" / "scanned" / "p1.json").write_text(json.dumps({"id": "p1"}))
    (tmp_path / "corpus" / "scanned" / "p1.pdf").write_bytes(b"%PDF-1.4 new content")
    raw = tmp_path / "results" / "raw" / "fake" / "scanned" / "p1.json"
    raw.parent.mkdir(parents=True)
    rec = {"raw": {}, "seconds": 1.0}
    if saved_sha:
        rec["pdf_sha256"] = saved_sha
    raw.write_text(json.dumps(rec))
    monkeypatch.setattr(cli, "CORPUS", tmp_path / "corpus")
    monkeypatch.setattr(cli, "RESULTS", tmp_path / "results")
    monkeypatch.setitem(cli.REGISTRY, "fake", Fake("fake", 1.0, True))
    return cli, SimpleNamespace(tool="fake", set="scanned", only=None, max_calls=10), calls, raw


def test_saved_result_is_never_resent(tmp_path, monkeypatch):
    import json
    cli, args, calls, raw = _setup_cache(tmp_path, monkeypatch, saved_sha=None)
    cli.cmd_run(args)
    assert calls == []  # cached, so nothing was sent
    assert json.loads(raw.read_text())["pdf_sha256"] == cli.fingerprint(tmp_path / "corpus/scanned/p1.pdf")


def test_changed_pdf_stops_before_sending(tmp_path, monkeypatch):
    import pytest
    cli, args, calls, _ = _setup_cache(tmp_path, monkeypatch, saved_sha="0" * 64)
    with pytest.raises(SystemExit, match="changed since its result was saved"):
        cli.cmd_run(args)
    assert calls == []
