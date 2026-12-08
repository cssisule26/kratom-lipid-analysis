# Kratom and lipid metabolism — computational methods and aggregate analysis

Companion code for the planned Perspective, *Kratom and Lipid Metabolism: Reconciling Clinical Evidence with Self-Reported Consumer Experiences*.

**Snapshot:** December 8, 2026 · 4,400,292 screened records · 413 selected narrative records. This is an exploratory, AI-assisted selection, not a clinical cohort or a fully independently adjudicated systematic review. No population prevalence or causal effect is estimated.

## Repository contents

- `extraction/`: final, hash-matched two-pass scanner and search dictionary; read-only archive inventory.
- `screening/`: lexical proximity scoring, historical evidence reconciliation utility, and aggregation/validation of a privately coded selection.
- `analysis/`: MATLAB and Python figure generation using aggregate tables only.
- `results/`: frozen aggregate counts, source manifest and figure inputs.
- `figures/`: rendered PNG and PDF figures.
- `documentation/`: methodology, selection criteria, coding protocol, data availability, provenance and release checklist.

## Run the extraction locally

Python 3.9+; the extraction and screening utilities use the standard library. Download the appropriate Arctic Shift archives separately (see [data availability](documentation/data_availability.md)). Place the JSONL or JSONL.GZ files in a private directory outside this repository, with names such as `r_kratom_comments_2025.jsonl`. The archived input files are not distributed. Commands below are run from the repository root.

```sh
python extraction/run_unified.py --self-test
python extraction/check_archive_inventory.py --data-dir ../private_archives --scan --output ../private_inventory.csv
python -u extraction/run_unified.py --data-dir ../private_archives --output-dir ../private_screening
```

The original `run_unified.py` and `lipid_dictionary.py` are byte-for-byte the versions in `results/run_manifest.json`. The original baseline reconciliation expects an optional private `baseline_224_keys.csv` supplied via `--baseline`. Without it, baseline matching is skipped; historical baseline-only routing and candidate counts may differ. A rerun also requires the same input snapshot (including file order/names), not merely current downloads. The manifest stores file sizes and timestamps, not cryptographic hashes of source archives.

## Review locally

```sh
python screening/proximity_triage.py --input ../private_screening/all_candidates_REVIEW.csv --output ../private_ranked.csv
python screening/carry_forward_review.py --old-ledger ../private_old_ledger.csv --new-dir ../private_screening --output-dir ../private_reconciliation
```

The second command is a historical utility for compatible pre-rerun ledgers, not a complete implementation of the final December 8 reconciliation. Scoring is only a prioritization aid. The exact final selection was iterative, AI-assisted, and included source-specific decisions, which are not distributed. See [coding protocol](documentation/coding_protocol.md). Do not infer inclusion from a score.

To reproduce the descriptive aggregates from a privately coded master that uses the final coding fields:

```sh
python screening/selection_coding.py --coded-master ../private_selected_master.csv --output-dir ../private_aggregates
```

This validates and aggregates an existing selection; it cannot reconstruct the 413 source-level decisions independently.

## Reproduce figures (no private data needed)

MATLAB R2020b or later, no additional toolboxes expected:

```matlab
addpath('analysis');
plot_kratom_frozen
```

MATLAB exports to `analysis/MATLAB_figures/`. Alternatively, with Python:

```sh
python -m pip install -r requirements.txt
python analysis/render_previews.py
python tests/verify_aggregates.py
```

The Python renderer writes PNG (300 DPI) and vector PDF files to `figures/`. The MATLAB adaptation has not been executed in MATLAB in this environment. Figures use the same aggregate counts, not necessarily pixel-identical layouts.

## Interpretation and privacy

The 413 selected narratives include 11 with documented kava/combination exposure, analyzed separately. The remaining 402 include 112 longitudinal and 290 status/history records. No documented kava exposure does not establish monotherapy. Data coverage and review limitations are documented in `documentation/methodology.md`. No individual-level narratives, author hashes, source IDs, lab screenshots, URLs, or case-specific annotations are included here. Do not commit private screening files or masters. Independent author validation and institutional ethics determination remain necessary before submission.

## Before publishing

Complete `CITATION.cff` with the actual authors and repository URL, choose a license, review data-sharing/ethics requirements and check the staged files for sensitive content. See `documentation/release_checklist.md`. No license has been granted by this package.
