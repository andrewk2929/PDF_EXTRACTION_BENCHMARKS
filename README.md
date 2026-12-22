# PDF extraction benchmark

Runs PDF text extraction tools over the same pages and scores them against a known answer key. This is the first thin slice: 10 pages, all metrics, end to end.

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
| `corpus/scanned/` | The same pages as images only, with skew and light, photocopy or fax damage |

Each PDF has a `.json` answer key with the text, blocks in reading order, tables, planted PII and word boxes. Templates in `bench/corpus.py` write the PDF and the key from the same strings. All people, companies and ID numbers are invented.

## Metrics

| Column | Meaning |
|---|---|
| `text_accuracy` | 1 minus normalised edit distance. Also drops when text is in the wrong order |
| `word_f1` | Right words, ignoring order. High `word_f1` with low `text_accuracy` means an order problem |
| `reading_order` | Share of neighbouring blocks that come out in the right order |
| `table_cells` | Share of cells with exact text in the right row and column |
| `words_located` | Share of words returned with the right text at the right place |
| `pii_exact` | Share of planted names, emails, phones, IDs and addresses reproduced exactly |
| `seconds_per_page`, `usd_per_1000`, `failure_rate` | Operations. Cost is list price and leaves out our own compute |

`n/a` means the tool does not return that output, or the pages have none. A failed page scores 0.

## Add a tool

Copy `bench/tools/tesseract.py`, write `call` (returns the raw response) and `parse` (turns it into text, words and tables), and add it to `bench/tools/registry.py`.
