# Results

## By tool

| tool | set | pages | text_accuracy | word_f1 | reading_order | table_cells | words_located | pii_exact | seconds_per_page | usd_per_1000 | failure_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| native | clean | 10 | 91.9% | 100.0% | 89.1% | 50.0% | 100.0% | 98.3% | 0.03 | $0.00 | 0.0% |
| native | scanned | 10 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| tesseract | clean | 10 | 97.8% | 98.4% | 93.8% | n/a | 98.6% | 86.7% | 1.39 | $0.00 | 0.0% |
| tesseract | scanned | 10 | 89.0% | 82.4% | 84.9% | n/a | 87.9% | 71.7% | 2.42 | $0.00 | 0.0% |
| textract-analyze | clean | 10 | 99.4% | 99.5% | 99.0% | 100.0% | 99.3% | 98.3% | 1.71 | $15.00 | 0.0% |
| textract-analyze | scanned | 10 | 98.3% | 98.1% | 96.0% | 100.0% | 97.3% | 98.3% | 2.38 | $15.00 | 0.0% |

## By document type

| tool | set | type | pages | text_accuracy | word_f1 | reading_order | table_cells | words_located | pii_exact | seconds_per_page | usd_per_1000 | failure_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| native | clean | email | 4 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.03 | $0.00 | 0.0% |
| native | clean | letter | 2 | 100.0% | 100.0% | 100.0% | n/a | 100.0% | 100.0% | 0.03 | $0.00 | 0.0% |
| native | clean | court_filing | 2 | 93.6% | 100.0% | 73.9% | n/a | 100.0% | 100.0% | 0.02 | $0.00 | 0.0% |
| native | clean | invoice | 1 | 100.0% | 100.0% | 100.0% | 0.0% | 100.0% | 100.0% | 0.02 | $0.00 | 0.0% |
| native | clean | report | 1 | 32.0% | 100.0% | 42.9% | n/a | 100.0% | 66.7% | 0.05 | $0.00 | 0.0% |
| native | scanned | email | 4 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| native | scanned | letter | 2 | 0.0% | 0.0% | 0.0% | n/a | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| native | scanned | court_filing | 2 | 0.0% | 0.0% | 0.0% | n/a | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| native | scanned | invoice | 1 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| native | scanned | report | 1 | 0.0% | 0.0% | 0.0% | n/a | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| tesseract | clean | email | 4 | 98.7% | 97.2% | 100.0% | n/a | 97.8% | 82.1% | 1.49 | $0.00 | 0.0% |
| tesseract | clean | letter | 2 | 99.9% | 99.1% | 100.0% | n/a | 99.1% | 100.0% | 1.34 | $0.00 | 0.0% |
| tesseract | clean | court_filing | 2 | 91.9% | 99.1% | 68.9% | n/a | 99.1% | 87.5% | 1.47 | $0.00 | 0.0% |
| tesseract | clean | invoice | 1 | 99.9% | 99.1% | 100.0% | n/a | 99.1% | 85.7% | 0.90 | $0.00 | 0.0% |
| tesseract | clean | report | 1 | 99.9% | 99.5% | 100.0% | n/a | 99.6% | 66.7% | 1.41 | $0.00 | 0.0% |
| tesseract | scanned | email | 4 | 91.8% | 84.9% | 96.4% | n/a | 91.9% | 75.0% | 2.47 | $0.00 | 0.0% |
| tesseract | scanned | letter | 2 | 89.5% | 79.0% | 90.9% | n/a | 84.0% | 64.3% | 1.99 | $0.00 | 0.0% |
| tesseract | scanned | court_filing | 2 | 79.2% | 82.1% | 48.9% | n/a | 87.5% | 87.5% | 3.25 | $0.00 | 0.0% |
| tesseract | scanned | invoice | 1 | 85.3% | 62.4% | 83.3% | n/a | 69.0% | 57.1% | 1.12 | $0.00 | 0.0% |
| tesseract | scanned | report | 1 | 99.9% | 99.5% | 100.0% | n/a | 99.6% | 66.7% | 2.75 | $0.00 | 0.0% |
| textract-analyze | clean | email | 4 | 99.6% | 99.4% | 100.0% | 100.0% | 99.4% | 100.0% | 1.82 | $15.00 | 0.0% |
| textract-analyze | clean | letter | 2 | 99.8% | 99.7% | 100.0% | n/a | 99.4% | 100.0% | 1.61 | $15.00 | 0.0% |
| textract-analyze | clean | court_filing | 2 | 97.9% | 99.0% | 95.0% | n/a | 98.2% | 87.5% | 1.60 | $15.00 | 0.0% |
| textract-analyze | clean | invoice | 1 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 1.59 | $15.00 | 0.0% |
| textract-analyze | clean | report | 1 | 100.0% | 100.0% | 100.0% | n/a | 100.0% | 100.0% | 1.84 | $15.00 | 0.0% |
| textract-analyze | scanned | email | 4 | 99.6% | 99.0% | 100.0% | 100.0% | 98.8% | 100.0% | 2.47 | $15.00 | 0.0% |
| textract-analyze | scanned | letter | 2 | 99.4% | 97.6% | 100.0% | n/a | 96.3% | 100.0% | 2.40 | $15.00 | 0.0% |
| textract-analyze | scanned | court_filing | 2 | 93.2% | 95.5% | 80.0% | n/a | 93.0% | 100.0% | 2.48 | $15.00 | 0.0% |
| textract-analyze | scanned | invoice | 1 | 99.9% | 99.1% | 100.0% | 100.0% | 99.1% | 85.7% | 1.69 | $15.00 | 0.0% |
| textract-analyze | scanned | report | 1 | 100.0% | 100.0% | 100.0% | n/a | 100.0% | 100.0% | 2.43 | $15.00 | 0.0% |

## By scan quality

| tool | scan | pages | text_accuracy | word_f1 | reading_order | table_cells | words_located | pii_exact | seconds_per_page | usd_per_1000 | failure_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| native | light | 4 | 0.0% | 0.0% | 0.0% | n/a | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| native | photocopy | 3 | 0.0% | 0.0% | 0.0% | n/a | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| native | fax | 3 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.00 | $0.00 | 0.0% |
| tesseract | light | 4 | 98.1% | 98.7% | 94.4% | n/a | 99.0% | 87.0% | 2.64 | $0.00 | 0.0% |
| tesseract | photocopy | 3 | 77.9% | 74.5% | 67.3% | n/a | 86.0% | 81.2% | 3.40 | $0.00 | 0.0% |
| tesseract | fax | 3 | 87.9% | 68.4% | 89.7% | n/a | 75.0% | 47.6% | 1.15 | $0.00 | 0.0% |
| textract-analyze | light | 4 | 99.9% | 99.6% | 100.0% | n/a | 99.6% | 100.0% | 2.58 | $15.00 | 0.0% |
| textract-analyze | photocopy | 3 | 94.7% | 95.3% | 86.7% | n/a | 92.7% | 100.0% | 2.61 | $15.00 | 0.0% |
| textract-analyze | fax | 3 | 99.8% | 98.9% | 100.0% | 100.0% | 98.9% | 95.2% | 1.87 | $15.00 | 0.0% |
