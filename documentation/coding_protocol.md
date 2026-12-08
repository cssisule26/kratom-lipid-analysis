# Outcome coding protocol

Selection and outcome assignments were based on AI-assisted source-text review and inherited decisions, not on a fully automatic classifier. The private case-specific annotations are withheld. `screening/selection_coding.py` is a newly factored public validator/aggregator of an existing coded master, not the original case-selection implementation.

Required private plotting fields: `record_id` (unique), `subreddit`, `include_non_kava_analysis` (`Yes`/`No`), `analysis_outcome_type` (`Change` or `Status/history` in the primary subset), `analysis_direction`, `analysis_phase`, `analysis_status`. These are the final coded field names. For separate exposure records the primary outcome labels are not used by the aggregate script.

**Longitudinal:** explicit comparison or stability over time, not a single elevated value. `analysis_direction`: Favorable, Unfavorable, Mixed, Stable, Other/atypical. Decreased TC/LDL/TG or increased HDL was generally classified as favorable direction; reverse changes generally unfavorable. These are descriptive directional labels, not individual clinical assessments. Mixed/atypical trajectories are not forced into a binary category. `analysis_phase`: During use, Taper/reduction, After cessation, Unclear, Multiple phases. Do not equate improvement after cessation with improvement during use.

**Status/history:** High/abnormal, Normal, Diagnosis/history, Low/atypical, Unclear, Mixed/atypical, Abnormal unspecified, Numerical only. No clinical cutoff or unit should be assumed when the source is insufficient. Preserve explicitly stated values and units privately; missing units remain unknown.

**Exposure:** documented kava or combination products are separated from the primary descriptive subset (11 of 413). Lack of such documentation does not mean pure leaf, no other exposures, or confirmed monotherapy. Retain other reported medications, formulations (including extracts/7-OH), dietary changes, weight changes, alcohol and other exposures as confounders in private notes.

**Demographics:** optional explicitly reported age and sex/gender descriptors only; missing information is not imputed, and is not an exclusion criterion. No demographic subgroup tests.

**Reconciliation:** link exact author-thread keys and evidence fingerprints across runs; changed evidence needs review before any earlier decision is carried forward. The historical carry-forward utility handles compatible ledgers. The final review used additional iterative source comparisons, so the utility is not a claim of fully automated final deduplication. Preserve all private source links and original records for verification. Review the selected narratives independently before publication.
