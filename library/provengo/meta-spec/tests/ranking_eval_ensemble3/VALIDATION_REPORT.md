# Validation Report — Ensemble-Size-3 Campaign

## CLI vs. independent recomputation

All 72 real `provengo ensemble --size=3` executions were independently recomputed in Node against
the real, unmodified `ensemble-code.js` (via
`../ranking_eval_post_fuzzing/scripts/recompute_lib.js`, read-only reuse). **72/72 matched** within
the 0.01 tolerance (`run_results.csv`'s `scoreMatches` column is `true` for every row);
`SCORE_MISMATCH.txt` was never created, confirming zero genuine discrepancies.

## Completeness

| Pool | Target | Completed | Failed/excluded |
|---|---|---|---|
| 1 | 24 | 24 | 0 |
| 2 | 24 | 24 | 0 |
| 3 | 24 | 24 | 0 |
| **Total** | **72** | **72** | **0** |

`FAILED_RUNS.txt` was never created - **zero retries were needed** this time (unlike the
ensemble-size-5 campaign, which needed one retry each for 2/72 runs due to large-file I/O
truncation on ~170-190MB writes). This is consistent with, and expected from, the smaller
ensemble-size-3 output files (~108-111MB, confirmed in the feasibility pilot) being less exposed
to that failure mode - the same validate-then-retry safeguard was active throughout
(`scripts/run_all.sh`), it simply never had to fire.

## CSV correctness

Every CSV in this campaign (`run_results.csv`, `function_summary.csv`, `ensemble_overlap.csv`,
`coverage_breakdown.csv`, `cross_evaluation.csv`, `selection_stability.csv`,
`comparison_size3_vs_size5.csv`, `score_correlation.csv`, and all `exhaustive/*.csv`) is written
and read exclusively through `scripts/csv.js`, a real RFC4180-aware parser/writer with proper
quote escaping and a quote-tracking parse state machine - never a hand-rolled `split(",")`. Tested
directly against the exact pathological case that corrupted the ensemble-size-5 campaign's
`optimizer_vs_exhaustive.csv` (a quoted, comma-containing indices field followed by numeric
columns) before being trusted for this campaign - see `EXPERIMENT_PROTOCOL.md`.

## Exhaustive baseline validation

All C(10,3)=120 possible ensembles were enumerated per pool (360 total across 3 pools) and scored
by all 8 functions, independently of any real CLI run. Every one of the 72 real runs' own-score
was checked against its pool's exact exhaustive distribution (`cross_evaluation.js`,
`comparison_size3_vs_size5.js`) - no real run ever exceeded its pool's true exhaustive maximum
(which would indicate a scoring inconsistency); see `RESULTS.md` for how closely they matched it.

## Hashes and identity

Trace-identity hashing reuses the already-fixed, callback-stripped `sha256` from the
ensemble-size-5 campaign's `recompute_lib.js` (the serialized-Rhino-callback volatility that
broke naive full-event hashing was found and fixed there - see that campaign's
`EXPERIMENT_RESULTS.md`). Verified here too: zero `-1` (unmatched) entries in any of the 72
records' `selectedPoolIndices`.

## What was NOT silently repaired or excluded

Nothing. All 72 target cells produced a valid, verified record on the first attempt; there was
nothing to repair or exclude. Had any run failed both attempts, it would be logged to
`FAILED_RUNS.txt` and excluded from `run_results.csv`/`raw_results/`, never silently dropped or
estimated - this is a statement of the policy that happened not to be exercised this run, not a
claim that it was tested.

## Git/production safety

Branch `parameter-coverage-redesign`, HEAD `5e637c6` unchanged throughout (verified before launch
and after completion). `master` unchanged at `44adbe9`; research backup unchanged at `ece67d7`.
No production code, ranking formula, CTD/State definition, ESS, or mutation-testing file was
touched. The ensemble-size-5 campaign's own files
(`../ranking_eval_post_fuzzing/`) were only ever read (pools, `recompute_lib.js`,
`run_results.csv`), never written to. Nothing staged, committed, pushed, or merged.
