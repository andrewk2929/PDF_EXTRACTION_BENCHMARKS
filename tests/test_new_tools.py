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
