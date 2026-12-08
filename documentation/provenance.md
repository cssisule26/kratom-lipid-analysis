# Code provenance and public adaptations

Final snapshot: December 8, 2026.

| File | Provenance |
|---|---|
| `extraction/run_unified.py` | Exact scanner; SHA-256 `c4e7c074846285cfe339f388f9f8b584a50d0934c981457bd274693be1e9e963` |
| `extraction/lipid_dictionary.py` | Exact search dictionary; SHA-256 `3944bd9e9a1d3d3aa792d4f6e99020d1405678c997b39b1cd17b4a78401dc3d6` |
| `extraction/check_archive_inventory.py` | Historical inventory adapted to import the exact final scanner's filename rules |
| `screening/proximity_triage.py` | Original lexical matching and scoring expressions, wrapped in a portable CSV CLI |
| `screening/carry_forward_review.py` | Unmodified historical pre-rerun utility |
| `screening/selection_coding.py` | New public aggregate exporter; private original source-specific annotations omitted |
| `analysis/plot_kratom_frozen.m` | Adapted from final MATLAB script to load aggregate counts instead of record-level data |
| `analysis/render_previews.py` | Adapted from final Python renderer to use aggregate counts |

Aggregate tables were checked against the frozen private plotting input; the public figures are rendered from aggregate tables. Exact full-text source decisions were not independently re-adjudicated during packaging. MATLAB has not been executed here. The published code preserves the exact search implementation but separates non-reproducible case-specific review from publicly reproducible descriptive aggregation.
