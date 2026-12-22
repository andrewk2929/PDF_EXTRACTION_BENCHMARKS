# PDF extraction benchmark

Runs PDF text extraction tools over the same pages and scores them against a known answer key. This is the first thin slice: 10 documents, all metrics, end to end.

## Results so far (thin slice, Dec 22, 2026)

**10 pages per row at most, so this is a check that the harness works, not a ranking of tools.** The full corpus will be 300-500 pages.

### The 10 documents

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

### Scores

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

- **Native** copies the text that is already built into a digital PDF, with no OCR. It gets every word right on clean pages, but it reads straight across the page. That jumbles the two-column report (32% text accuracy on that page alone) and the court caption boxes, and it loses the invoice's table structure. Distorted pages are images with no text layer, so it gets nothing from them.
- **Tesseract** is free open-source OCR. It was run only to test the setup and is not one of the planned tools.
- **Textract** is AWS AnalyzeDocument with tables and layout. Phaselaw uses Textract for scans today; whether it uses this mode or plain text (DetectDocumentText) is not confirmed yet. Its errors are checked by eye in [`results/textract_notes.md`](results/textract_notes.md). Most of its photocopy loss comes from streaks that cover words a person can't read either.
- A table score is `n/a` when none of the pages in that row has a table: the light and photocopy rows have no table pages. Tesseract doesn't return tables at all.
- Breakdowns by document type and `word_f1` are in [`results/summary.md`](results/summary.md). Per-page scores and every missed PII value are in [`results/pages.csv`](results/pages.csv).

## Set up

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Tesseract is a separate program: `brew install tesseract` or `apt-get install tesseract-ocr`.

## Run

```
python -m bench corpus                 # rebuild the PDFs and answer keys
python -m bench run native --set clean
python -m bench run tesseract          # the default set is "scanned"
python -m bench run textract-analyze   # needs AWS access, see below
python -m bench score                  # writes results/summary.md and pages.csv
pytest
```

Raw responses are saved in `results/raw/`. A saved page is never sent again, so changing a metric costs nothing. Failed pages are retried on the next run. If you change the corpus, delete `results/raw/` first, because the saved responses will no longer match.

## AWS access

1. In the AWS console, create an IAM user with this policy and nothing else:

   ```json
   {"Version": "2012-10-17", "Statement": [{"Effect": "Allow",
     "Action": ["textract:AnalyzeDocument", "textract:DetectDocumentText"], "Resource": "*"}]}
   ```
2. Create an access key for it, then run `aws configure` and choose region `us-east-1`. Never put the key in this repo.
3. Run `python -m bench run textract-analyze`. It sends 10 pages: $0.15 at list price, $0 inside the free tier.

Paid tools print the list price first and refuse to send more than `--max-calls` pages (default 10).

## Corpus

| Folder | What it is |
|---|---|
| `corpus/clean/` | Generated PDFs with a real text layer |
| `corpus/scanned/` | The **distorted** set: the same pages as images only, with skew and light, photocopy or fax damage. In the code and `results/` files this set is called `scanned` |

Each PDF has a `.json` answer key with the text, blocks in reading order, tables, planted PII and word boxes. Templates in `bench/corpus.py` write the PDF and the key from the same strings. All people, companies and ID numbers are invented.

## Metrics

Every score is graded against the answer key, never against another tool. Higher is better for every percentage.

| Metric (column) | What it measures | How it is scored |
|---|---|---|
| **Text accuracy** (`text_accuracy`) | Overall, how close the tool's text is to the true text. This is the main score. | 1 minus the edit distance: the number of single-character changes needed to turn the output into the answer key, divided by the length of the longer text. Wrong letters, missing words and text in the wrong order all lower it. |
| **Word F1** (`word_f1`) | Whether the right words were read, wherever they ended up. | Word overlap between output and key, ignoring order. A high word F1 with low text accuracy means the words are right but out of order. |
| **Reading order** (`reading_order`) | Whether paragraphs, columns and form fields come out in the sequence a person would read them. | The answer key splits each page into blocks in reading order. Each block is found in the output, and the score is the share of neighbouring block pairs that appear in the right order. Very short or repeated blocks are skipped because they could match the wrong place. |
| **Tables** (`table_cells`) | Whether a table's structure survives. | The share of table cells whose exact text lands in the right row and column. The output may start up to two rows off, so a stray title row doesn't zero the whole table. |
| **Word positions** (`words_located`) | Whether the tool returns where each word sits on the page (word-level bounding boxes), which is needed for highlighting and redaction. | The share of words returned with the right text, where the centre of the returned box falls inside the word's true box. |
| **PII exact** (`pii_exact`) | Whether names, emails, phone numbers, ID/case numbers and addresses come out exactly right. One wrong character in a case number or email makes it useless downstream. | The share of planted PII values found in the output character for character. A value with extra letters or digits touching either end counts as a miss. |
| **Sec/page** (`seconds_per_page`) | Speed. | Wall-clock time per page, including the network round trip for cloud tools. |
| **Cost per 1,000 pages** (`usd_per_1000`) | Price. | List price, before any free tier or credits, and leaving out our own compute. Textract with tables + layout is $15 (layout is free when used with tables). |
| **Failures** (`failure_rate`) | Reliability. | The share of pages where the tool errored or returned nothing. A failed page scores 0 on everything. |

`n/a` means the tool does not return that kind of output, or none of the pages in that group have it (for example, no tables). Quotes, dashes and spacing are normalised first, so curly versus straight quotes is not counted as an error.

## Add a tool

Copy `bench/tools/tesseract.py`, write `call` (returns the raw response) and `parse` (turns it into text, words and tables), and add it to `bench/tools/registry.py`.
