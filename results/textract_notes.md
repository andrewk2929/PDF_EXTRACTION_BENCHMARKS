# Textract run notes (Dec 22, 2026)

`textract-analyze` = AnalyzeDocument with TABLES + LAYOUT, us-east-1. 20 pages: the 10 documents, clean and scanned. Every page succeeded on the first try. Raw responses are in `results/raw/textract-analyze/`, so these pages never need to be sent again. Scores are in `summary.md` and `pages.csv`.

**Cost:** $15 per 1,000 pages at list price. AWS's pricing page says "Layout is available for free when used with the Tables feature", so tables + layout costs the same as tables alone. That made this run $0.30 at list price, $0 inside the free trial (100 AnalyzeDocument pages a month). One extra page was sent with DetectDocumentText as an access test and wasn't saved.

## Headline (10 pages per set, too few to rank tools)

| tool | set | text_accuracy | reading_order | table_cells | words_located | pii_exact | sec/page |
|---|---|---|---|---|---|---|---|
| native | clean | 91.9% | 89.1% | 50.0% | 100.0% | 98.3% | 0.03 |
| tesseract | clean | 97.8% | 93.8% | n/a | 98.6% | 86.7% | 1.39 |
| textract-analyze | clean | 99.4% | 99.0% | 100.0% | 99.3% | 98.3% | 1.71 |
| native | scanned | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.00 |
| tesseract | scanned | 89.0% | 84.9% | n/a | 87.9% | 71.7% | 2.42 |
| textract-analyze | scanned | 98.3% | 96.0% | 100.0% | 97.3% | 98.3% | 2.38 |

Text accuracy 99% or higher on 15 of 20 pages, and 96% or higher on all but the scanned court declaration. Both table pages (email with table, invoice) got every cell exactly right in both sets. The two-column report came out in the right order. Native text got 32% on that page.

## Errors, checked by eye against the page images

1. **08 court declaration, clean: case number lost its middle.** `25-CI-07509` came out as `25 07509`. The page is clean and the text is plain, so this is a real Textract error. It's the only PII miss on a clean page. Case and ID numbers are worth watching in the full corpus.
2. **08 court declaration, scanned (photocopy): 86.7% text, 60% reading order.** Most of the text loss comes from the damage, not from Textract. Augraphy's dirty-drum streaks run straight through `CHRIS WARD` and one line of paragraph 2, and those words are unreadable to a person too. The garbage characters (`至.十整` for `1. I`) sit under a streak as well. The reading-order drop is real, though. Textract mixed the two halves of the caption box (`In re the Estate of / Index No. ... / LINDSAY WILLIAMS, / DECLARATION OF / Deceased.`), while the clean copy came out in order.
3. **09 invoice, scanned (fax): `lnorton@...` read as `Inorton@...`.** Lowercase l and capital I are confused at fax resolution. One wrong character means the email isn't matched exactly.

## For the full corpus

- **The damage sometimes erases text completely.** The answer key still expects that text, so every tool gets charged for words nobody could read. Either keep streaks off the text lines, or have a check flag pages whose damage covers text. Then the scanned scores measure OCR, not damage that makes the page impossible to read.
- **Textract finds tables the answer key doesn't have.** Email header blocks and the court caption come back as TABLE blocks. Only labelled tables are scored, and the text uses layout order, so this doesn't change any scores. It matters if Phaselaw uses Textract's tables output downstream.
- **One scanned page (02 email thread) returned only 1 layout block**, compared with 11 on the clean copy. The parser falls back to line order, and reading order still scored 100%. It's worth watching on longer threads.
