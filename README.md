# PDF extraction benchmark

A rerunnable benchmark for PDF text extraction. Every tool reads the same pages, and the output is scored against a known answer key: the exact text each page was generated from. It answers one question: which extraction approach works best on legal-style documents (email printouts, letters, court filings, invoices, reports), on both clean digital PDFs and damaged scans?

## What it covers

- **Corpus:** generated documents with invented people and numbers, each in a clean version and a distorted version (light scan, photocopy or fax damage). Planned: 300-500 pages, including about 40-50 hand-corrected real public pages.
- **Tools:** native PDF text, AWS Textract, Reducto and Azure AI Document Intelligence so far. Planned: one open-source tool (Docling proposed) and optionally one vision model. New tools plug in with one small adapter file (see [Add a tool](#add-a-tool)).
- **Metrics:** text accuracy, reading order, tables, PII survival, word coordinates, and operations (speed, cost, failures). See [Metrics](#metrics).

## Status

| Stage | State | Results |
|---|---|---|
| Thin slice: 10 documents, Textract, Reducto and Azure end to end, all metrics | Done | [thin-slice-benchmark.md](thin-slice-benchmark.md) |
| Full corpus and answer keys | Next | |
| All tools on the full corpus | Not started | |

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
python -m bench run reducto            # needs REDUCTO_API_KEY
python -m bench run azure-layout       # needs DOCUMENTINTELLIGENCE_ENDPOINT and _API_KEY
python -m bench run reducto --only 01_email_scheduling   # try one page first
python -m bench score                  # writes results/summary.md and pages.csv
pytest
```

Raw responses are saved in `results/raw/`. A saved page is never sent again, so changing a metric costs nothing. Failed pages are retried on the next run. If you change the corpus, delete `results/raw/` first, because the saved responses will no longer match.

## API keys

Put keys in a `.env` file, either in the repo folder or the folder above it. `python -m bench` reads it by itself, so there is no need to `source` it. `.env` is in `.gitignore`; never commit a key.

```
REDUCTO_API_KEY=...
DOCUMENTINTELLIGENCE_ENDPOINT=https://<your-resource>.cognitiveservices.azure.com/
DOCUMENTINTELLIGENCE_API_KEY=...
```

No spaces around `=`. Saved responses are scrubbed of signed download links (Reducto returns one with live credentials) and of AWS account IDs in error messages.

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
