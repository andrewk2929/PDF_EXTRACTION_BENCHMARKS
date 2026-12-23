# Thin slice benchmark: 10 documents, 5 tools, all metrics

Run Dec 22, 2026. The first deliverable was one paid tool (AWS Textract) end to end on 10 generated documents, with every metric scored. Reducto and Azure Document Intelligence were added the same day, on the same 20 pages. Native text and Tesseract are included for comparison. What each metric means is in the [README](README.md#metrics).

**10 pages per row at most, so this is a check that the harness works, not a ranking of tools.** The full corpus will be 300-500 pages.

## The 10 documents

Each document comes in two versions: **clean** (a digital PDF with a real text layer) and **distorted** (the same page turned into an image only, slightly tilted, with one type of damage). That makes 20 PDFs.

| # | Document | Clean | Distorted (type) |
|---|---|---|---|
| 01 | Scheduling email | ✓ | ✓ (light) |
| 02 | Email thread | ✓ | ✓ (photocopy) |
| 03 | Email with a table | ✓ | ✓ (fax) |
| 04 | HR email | ✓ | ✓ (light) |
| 05 | Demand letter on letterhead | ✓ | ✓ (photocopy) |
| 06 | Records request letter | ✓ | ✓ (fax) |
| 07 | Federal court motion | ✓ | ✓ (light) |
| 08 | State court declaration | ✓ | ✓ (photocopy) |
| 09 | Court reporting invoice (table) | ✓ | ✓ (fax) |
| 10 | Two-column incident report | ✓ | ✓ (light) |

Distortion types:
- **Light:** slight blur and noise, like a decent office scanner.
- **Photocopy:** ink bleed, missing-ink lines, and dark streaks from a dirty copier drum (made with Augraphy), plus blur and noise.
- **Fax:** half the vertical resolution, pure black and white, with speckles.

## Scores

| Tool | Set | Pages | Text accuracy | Reading order | Tables | Word positions | PII exact | Sec/page | Cost per 1,000 pages | Failures |
|---|---|---|---|---|---|---|---|---|---|---|
| Native | Clean | 10 | 91.9% | 89.1% | 50.0% | 100.0% | 98.3% | 0.03 | $0 | 0% |
| Native | Distorted (all types) | 10 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.00 | $0 | 0% |
| Tesseract | Clean | 10 | 97.8% | 93.8% | n/a | 98.6% | 86.7% | 1.39 | $0 | 0% |
| Tesseract | Distorted (light) | 4 | 98.1% | 94.4% | n/a | 99.0% | 87.0% | 2.64 | $0 | 0% |
| Tesseract | Distorted (photocopy) | 3 | 77.9% | 67.3% | n/a | 86.0% | 81.2% | 3.40 | $0 | 0% |
| Tesseract | Distorted (fax) | 3 | 87.9% | 89.7% | n/a | 75.0% | 47.6% | 1.15 | $0 | 0% |
| Textract | Clean | 10 | 99.4% | 99.0% | 100.0% | 99.3% | 98.3% | 1.71 | $15 | 0% |
| Textract | Distorted (light) | 4 | 99.9% | 100.0% | n/a | 99.6% | 100.0% | 2.58 | $15 | 0% |
| Textract | Distorted (photocopy) | 3 | 94.7% | 86.7% | n/a | 92.7% | 100.0% | 2.61 | $15 | 0% |
| Textract | Distorted (fax) | 3 | 99.8% | 100.0% | 100.0% | 98.9% | 95.2% | 1.87 | $15 | 0% |
| Reducto | Clean | 10 | 99.6% | 99.0% | 100.0% | 99.7% | 100.0% | 1.69 | $10 | 0% |
| Reducto | Distorted (light) | 4 | 100.0% | 100.0% | n/a | 99.3% | 100.0% | 3.06 | $10 | 0% |
| Reducto | Distorted (photocopy) | 3 | 98.5% | 96.7% | n/a | 95.7% | 100.0% | 2.99 | $10 | 0% |
| Reducto | Distorted (fax) | 3 | 100.0% | 100.0% | 100.0% | 97.3% | 100.0% | 2.07 | $10 | 0% |
| Azure | Clean | 10 | 99.5% | 99.0% | 100.0% | 99.0% | 96.7% | 4.46 | $10 | 0% |
| Azure | Distorted (light) | 4 | 99.9% | 100.0% | n/a | 99.6% | 95.7% | 4.96 | $10 | 0% |
| Azure | Distorted (photocopy) | 3 | 94.7% | 96.7% | n/a | 93.0% | 100.0% | 5.17 | $10 | 0% |
| Azure | Distorted (fax) | 3 | 99.9% | 100.0% | 97.2% | 99.1% | 95.2% | 4.50 | $10 | 0% |

- **Native** copies the text that is already built into a digital PDF, with no OCR. It gets every word right on clean pages, but it reads straight across the page. That jumbles the two-column report (32% text accuracy on that page alone) and the court caption boxes, and it loses the invoice's table structure. Distorted pages are images with no text layer, so it gets nothing from them.
- **Tesseract** is free open-source OCR. It was run only to test the setup and is not one of the planned tools.
- **Textract** is run in AnalyzeDocument mode with the TABLES and LAYOUT features (`textract-analyze`), which returns text, word boxes, tables and reading-order layout. Its errors are checked by eye in [`results/textract_notes.md`](results/textract_notes.md). Most of its photocopy loss comes from streaks that cover words a person can't read either.
- **Reducto** is the hosted parse API with its default R-1 model (`reducto`), one chunk per page, tables as HTML, OCR word boxes on and figure summaries off. Its inline HTML formatting (`<b>`, `&lt;`) is stripped before scoring. It made no PII errors. On the streaked court declaration it produced `CHRIS WARD`, which is barely legible under the streak. R-1 is a vision-language model, so it may infer text from context, which is useful here but a risk worth testing on real legal pages.
- **Azure** is Azure AI Document Intelligence with the `prebuilt-layout` model (`azure-layout`). Its errors: an extra space inside two email addresses on the HR email (`brightwell. example.com`), the same `l`→`I` misread as Textract on the faxed invoice email, and `$3,421.52` read as `$3;421.52` on the faxed table. Its time per page includes the Azure SDK's default polling wait, so it overstates the service's own speed.
- A table score is `n/a` when none of the pages in that row has a table: the light and photocopy rows have no table pages. Tesseract doesn't return tables at all.
- Breakdowns by document type and `word_f1` are in [`results/summary.md`](results/summary.md). Per-page scores and every missed PII value are in [`results/pages.csv`](results/pages.csv).
