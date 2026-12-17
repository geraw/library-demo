# Frozen Independent Validation Protocol

Machine-readable file: `data/frozen_config_p6.json` (sha256
`b400e4fad50740a07e9d1c92674ecf882fe432d64774c1b0066eb4e09fdfe8cd`). Frozen at
`2026-11-30T10:09:46Z`, model revision `b1bf56f`, branch `ranking-framework-improvements`.

**Procedural disclosure** (full account in `INTEGRITY_AND_REGRESSION_REPORT.md`): the 15 fresh
pools were, due to a `TaskStop` that killed the orchestrating script but not the already-spawned
native pool-generation process, already fully generated on disk before this file was written.
This is disclosed, not hidden, and does not constitute leakage -- the challenger below was decided
entirely from development-pool evidence (sections 4-7), never from any Phase-6 pool's content.

## Frozen before any Phase-6 pool was used for selection or replay

- **Baseline A**: original five `STATE_FEATURES` (mask 31).
- **Challenger**: `{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}`
  (mask 24) -- selected per `ORIGINAL_VS_REDUCED_COMPARISON.md`'s development evidence: exact
  0W/11T/0L tie with A on all 11 development pools, more parsimonious, and confirmed (via
  `SINGLE_FEATURE_ANALYSIS.md`) that neither feature alone suffices, so the pair is the minimal
  configuration this evidence supports -- not chosen for a higher observed mean (it ties, not
  beats, A).
- **Ranking function**: `hy3ProfileALogRankingFunction`, unchanged.
- **CTD**: full original 26-unit CTD, unmodified.
- **State/CTD weight**: 50/50 (native).
- **Ensemble size**: 5 (Phase 4's frozen primary size, re-verified from
  `FROZEN_FINAL_CONFIGURATION.md`).
- **Tie-breaking**: deterministic, lowest lexicographic trace-index tuple among exact ties.
- **Fault inventory**: the same frozen 10 faults (B1,F1,F6,F2,F5,F3,F4,C1,C3,B2); primary metric
  uses the 9-fault applicable set (excludes C1).
- **Candidate generation**: identical CLI command as every prior phase, 15 fresh pools (within the
  brief's 10-20, preferably 15-20, range).

## Statistical plan (decided before any outcome was observed)

- Unit of analysis: the pool (paired, challenger vs. A within each pool).
- Test: Wilcoxon signed-rank on paired per-pool differences (sign-test fallback).
- Stopping rule: fixed at 15 pools; no early stopping, no extension regardless of how the result
  looks.

## Non-inferiority margin, with justification

**0.5** distinct detected faults (out of the 9-fault applicable set), chosen because Phase 4's
real paired SD of differences on this exact metric was 0.71-1.23
(`phase_4_final_validation/reports/STATISTICAL_VALIDATION.md`) -- a margin smaller than that noise
floor could not be resolved at a comparable sample size, so 0.5 is a materially meaningful (~13%
of the ~3.8 mean observed throughout this campaign) but not unreasonably strict threshold. Decided
here, before any Phase-6 outcome existed.

## Eligibility rule for replay errors (frozen before independent validation)

Full six-status vocabulary preserved uniformly; REPLAY_ERROR/NOT_APPLICABLE/NOT_EVALUATED never
recoded as misses. The known `UnmappedIdError` is handled exactly as Phase 4 froze it (explicit
REPLAY_ERROR retained, no pre-filter applied) -- this rule predates Phase 6 entirely.

## What would invalidate this protocol

Re-running `make_frozen_config.py` after observing any Phase-6 pool's selection or replay result
would invalidate it. This was not done -- the file above was written once, before
`run_independent_validation.py` was ever invoked, and is not modified by this report.
