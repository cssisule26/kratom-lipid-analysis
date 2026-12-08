# Kratom and lipid metabolism analysis

## Repository contents

- `extraction/`: final, hash-matched two-pass scanner and search dictionary.
## Run the extraction locally

Python 3.9+; the extraction and screening utilities use the standard library. Download the appropriate Arctic Shift archives separately (see [data availability](documentation/data_availability.md)). Place the JSONL or JSONL.GZ files in a private directory outside this repository, with names such as `r_kratom_comments_2025.jsonl`. The archived input files are not distributed. Commands below are run from the repository root.

```sh
python extraction/run_unified.py --self-test
python extraction/check_archive_inventory.py --data-dir ../private_archives --scan --output ../private_inventory.csv
python -u extraction/run_unified.py --data-dir ../private_archives --output-dir ../private_screening
```

## Interpretation and privacy

The 413 selected narratives include 11 with documented kava/combination exposure, analyzed separately. The remaining 402 include 112 longitudinal and 290 status/history records. No documented kava exposure does not establish monotherapy. Data coverage and review limitations are documented in `documentation/methodology.md`. No individual-level narratives, author hashes, source IDs, lab screenshots, URLs, or case-specific annotations are included here. Do not commit private screening files or masters. Independent author validation and institutional ethics determination remain necessary before submission.

