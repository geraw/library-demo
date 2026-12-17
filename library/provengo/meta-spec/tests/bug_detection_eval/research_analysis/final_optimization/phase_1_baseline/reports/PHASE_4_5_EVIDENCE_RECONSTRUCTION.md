# Phase 4 & 5 Evidence Reconstruction

## Was Phase 4 methodologically valid? CONFIRMED yes, with one disclosed caveat

Phase 5's own `PHASE_4_METHODOLOGICAL_VERIFICATION.md` independently re-verified, against source
(not Phase 4's prose), that:
- CTD is held identical across A/B/C by construction (no code path for feature-config to reach
  the CTD term) — re-verified *again*, a third time, by this phase directly against
  `ensemble-code.js`'s `ctdParameterCoverageDetails` signature. **CONFIRMED.**
- Ensemble size was genuinely 5 (a literal argument in `select_ensemble.py::main()`), distinct
  from the stability experiments' size-3 runs. **CONFIRMED** (re-checked `stability_analysis.json`
  directly this phase — every key is `_size3`-suffixed).
- The 0.5/0.5 state/CTD weighting is a formula constant, unaffected by feature-list length; only
  the state term's *averaging denominator* (5 vs 2 vs 7) varies with approach — a disclosed,
  documented normalization caveat, not a hidden confound. **CONFIRMED.**

**Caveat**: Phase 4's n=3 pools are its own *development* pools (used to pick the formula, debug
the pipeline, and freeze the feature definitions) — not independent validation data. Phase 4's
own report already disclosed this; this phase's `EXPERIMENT_COMPATIBILITY_MATRIX.md` makes the
distinction explicit for pooling purposes.

## Did Phase 5 actually run? YES — substantially — but its final write-up was cut off mid-stream

**Precise finding (this phase's own direct inspection, not assumption):** Phase 5 was terminated
mid-session by an API rate limit, not a logic failure. Checking `ranking_framework_v5/`
directly:

- **9 of 13 required reports exist** and contain complete, internally-consistent, real
  experimental content (read in full this phase): `FROZEN_EXPERIMENTAL_PROTOCOL.md`,
  `INDEPENDENT_POOL_GENERATION.md`, `PHASE_4_METHODOLOGICAL_VERIFICATION.md`,
  `PRIMARY_ABC_VALIDATION_RESULTS.md`, `SECOND_RANKING_FUNCTION_RESULTS.md`,
  `FEATURE_CARDINALITY_ANALYSIS.md`, `FEATURE_LEVEL_ANALYSIS.md`,
  `PER_FAULT_DETECTION_ANALYSIS.md`, `ENSEMBLE_SIZE_EXPERIMENT_PLAN.md`.
- **4 reports are missing**: `STATISTICAL_ANALYSIS.md`, `RESEARCH_CONCLUSIONS.md`,
  `HEBREW_PROGRESS_REPORT.md`, `INTEGRITY_AND_REGRESSION_REPORT.md` — final synthesis and the
  integrity sign-off were never written. (`INDEPENDENT_POOL_GENERATION.md` even contains a
  dangling cross-reference to `INTEGRITY_AND_REGRESSION_REPORT.md` for exact disk-usage figures —
  direct evidence the report was planned but not reached.)
- **The underlying raw data is real and complete for the main comparison**: `data/pools_v5/`
  contains per-pool `select_*`/`eval_*` JSON for all 8 pools × 3 approaches (primary function)
  plus 3 pools × 3 approaches (secondary function), `data/aggregate_results.json` (31KB),
  `data/frozen_config.json`. This phase independently re-extracted all 42 real records into
  `data/unified_experimental_dataset.csv` and recomputed the headline statistics from raw JSON,
  not from report prose (see below) — they match Phase 5's own prose exactly.
- **Not done**: no retry policy was applied to the 15 `REPLAY_ERROR` instances (Phase 5 disclosed
  this itself); no formal statistical write-up beyond the per-pool tables already in
  `PRIMARY_ABC_VALIDATION_RESULTS.md`; no final research-conclusions synthesis; no Hebrew summary
  for this specific phase.

**Verdict: Phase 5's experimental work is complete and usable. Its reporting layer is ~70% complete.
This phase does not write the 4 missing v5 reports (out of scope — that would be redoing part of
Phase 5, not consolidating it) — it treats the raw data as authoritative and performs the missing
synthesis here instead, for the baseline as a whole.**

## The central correction: Phase 4's preliminary signal for Combined features does NOT replicate

Independently recomputed this phase from the real per-pool JSON (see
`data/unified_experimental_dataset.csv` and the extraction script in `scripts/`), not merely
re-quoted:

| | Phase 4 (n=3, development pools) | Phase 5 (n=8, independent pools) |
|---|---|---|
| Mean distinct faults detected, A | 3.67 | 3.75 |
| Mean distinct faults detected, B | 3.67 | 3.625 |
| Mean distinct faults detected, C | 4.00 | 3.75 |
| C vs A, win/tie/loss | 1/2/0 ("never worse, strictly better once") | **0/8/0 — exact null, every single pool** |
| B vs A, win/tie/loss | 1/1/1 | 1/5/2 (mean −0.125, noise-level) |

**On 8 fresh independent pools — more than double Phase 4's sample — Combined (C) produced an
ensemble selection and fault-detection outcome IDENTICAL to Original (A) in every single pool.**
This is not "inconclusive" — the paired difference is exactly zero in all 8 pools, a clean null
result for H1 ("Combined Features improve distinct fault detection"), independently recomputed
and CONFIRMED by this phase from raw data.

A and C did select *different* ensembles once (pool_2: A picked trace 9, C picked trace 5 instead
— `[0,1,4,8,9]` vs `[0,1,4,5,8]`), but even there the detected-fault set was byte-identical
(`{F1,F2,F5,F6}`). Adding the new features changed the actual selection decision in only 1/8
pools (12.5%), and even that one change made no difference to what got detected.

**F3**, which Phase 4 flagged as detected on a natural trace for the first time ever (explicitly
PRELIMINARY, n=1, not attributed to a specific feature), **was never detected once across all 8
of Phase 5's pools and all 3 approaches** (0/24). This non-replication is exactly what the
"do not use historical discovery results as independent confirmation" rule anticipates — F3's one
Phase-4 detection stands as a genuine one-off, not a reproducible capability.

## Does the null result hold under a second ranking function?

**Only weak, exploratory evidence** — the secondary-function check used just 3 of the 8 pools
(predefined before any outcome, per the brief's own budget-constrained fallback), and
`hy3ProfileALogRankingFunction` happened to select the *same ensembles* as `mink5` on all 3 of
those pools, so the comparison is not independent confirmation, just a replication of the same 3
data points under a formula that produced identical choices. **INCONCLUSIVE** whether the null
generalizes to a formula that actually picks differently; not yet tested.

## Overall confidence on H1-H4 (consolidated)

- **H1** (Combined > Original): **CONFIRMED null** on independent data (0/8 pools), reversing
  Phase 4's preliminary lean.
- **H2** (New-only doesn't necessarily beat Original): **CONFIRMED** (B is noise-level different
  from A, slightly negative on point estimate).
- **H3** (effect depends on ranking formula): **INCONCLUSIVE** — only tested on 3 pools where both
  formulas happened to agree.
- **H4** (less score saturation ≠ better detection): **CONFIRMED**, independently in both Phase 4
  and Phase 5's data (B has by far the lowest score discrimination of the three yet is
  statistically indistinguishable from A in raw detection count).
