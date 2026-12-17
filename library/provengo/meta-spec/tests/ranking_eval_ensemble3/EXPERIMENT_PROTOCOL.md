# Ensemble-Size-3 Follow-Up Evaluation — Experiment Protocol

Branch `parameter-coverage-redesign` @ `5e637c6` (verified unchanged before and after this
campaign). Builds directly on
`../ranking_eval_post_fuzzing/HARDER_EXPERIMENT_DESIGN.md`'s recommendation and feasibility pilot
(`../ranking_eval_harder_pilot/`). Approved by the user after reviewing that design and pilot.

## Research question

Does reducing ensemble size from 5 to 3, on the *same* three trace pools, reveal differences
between the eight ranking functions that were hidden by coverage saturation at ensemble size 5?

**Explicitly retracted going in**: the original "HY2 underperforms the optimizer" finding from the
ensemble-size-5 campaign was a CSV-parsing bug in that campaign's own analysis script, not real
behavior - see `../ranking_eval_post_fuzzing/CORRECTION_hy2_optimizer_finding.md`. This campaign
does not re-investigate or treat that finding as real, and does not modify
`hy2ProfileBLinearRankingFunction` or any other formula.

## Design

- **Reuses the three existing, already-verified 10-trace pools** from
  `../ranking_eval_post_fuzzing/pools/pool{1,2,3}.json`, read-only - no new pool generation, no
  risk of approaching the ~512MB Node/V8 string-read ceiling found in the harder-experiment pilot
  (these pools are ~370MB each, safely under it; this was true throughout the original campaign).
- **Ensemble size 3** (down from 5), via `provengo ensemble --size=3`.
- All 8 functions (7 research + `combinedCoverageFunctionV3` production default).
- 3 repetitions per function per pool = 72 real CLI executions target.
- Same reference SUT (`sut.py`, localhost:23242), reset before the campaign.

## CSV handling - fixed, not just avoided

Every CSV this campaign reads or writes goes through `scripts/csv.js`, a real RFC4180-aware
parser/writer (quote-escaping on write, a proper quote-tracking state machine on read) - never a
hand-rolled `split(",")` or string concatenation. This directly addresses the exact bug class
found in the ensemble-size-5 campaign's `optimizer_vs_exhaustive.js` (a quoted,
comma-containing field silently misaligned every later column). Verified against that exact
pathological case before use (a quoted multi-value field followed by numeric columns) - see the
inline test in this campaign's working notes.

## Mandatory analyses (per the approved task spec)

1. Every CLI rank is independently recomputed in Node against the real, unmodified
   `ensemble-code.js` (reusing `../ranking_eval_post_fuzzing/scripts/recompute_lib.js`'s already
   callback-stripped trace-hashing, read-only) and compared; any disagreement beyond 0.01 halts
   that run's acceptance (not the whole campaign) and is logged, never silently accepted.
2. All C(10,3)=120 possible ensembles per pool are exhaustively enumerated and scored by all 8
   functions, giving an exact per-function, per-pool global optimum - computed independently of,
   and before, any real CLI run is evaluated against it.
3. **Cross-evaluation**: every real selected ensemble is scored under all 8 functions (not just
   the one that selected it), producing an 8x8 (selector x evaluator) matrix per pool. Raw score
   differences and *regret* (gap to that evaluator's own exact exhaustive optimum, normalized by
   that optimum) are reported as two distinct views, never conflated - see `CROSS_EVALUATION.md`.
   Ties at the exact optimum (multiple ensembles reaching the same max) are reported explicitly.
4. State Coverage, CTD Coverage, per-feature *multiplicity* (how many distinct selected traces hit
   each state feature at least once - not just whether the ensemble as a whole did), per-CTD-unit
   hit detail, ensemble diversity (unique selections per pool), pairwise functional overlap
   (Jaccard on selected trace indices), and selection stability across the 3 repetitions (same
   ensemble every time, or same score but different ensemble, as found at ensemble size 5) are all
   recorded per run.
5. Ensemble size 3 is compared against ensemble size 5 **on the same three pools**, read-only
   against the completed campaign's own `run_results.csv` (parsed with the proper CSV reader, not
   re-derived or modified) - `COMPARISON_SIZE3_VS_SIZE5.md`.
6. Whether functions with similar *optimal* scores nevertheless select *different* ensembles is
   checked directly via the overlap/cross-evaluation data, not assumed either way.
7. No bug-detection claim is made or implied anywhere in this campaign - ranking *preference* and
   *diversity* are the only things measured.

## Validation discipline

- Large-file I/O: the exact same validate-with-`JSON.parse`-then-retry-once safeguard from the
  ensemble-size-5 campaign's `INCIDENT_large_file_io_corruption.md` is applied to every run here
  too, even though ensemble-size-3 outputs are expected to be smaller (~109-111MB observed in the
  pilot, vs. ~170-190MB at size 5) and therefore less exposed to that specific failure mode.
- No record is silently repaired or excluded: every retry and every exclusion is logged to
  `FAILED_RUNS.txt`/`SCORE_MISMATCH.txt` (created only if they occur) and reported by count.
- All 72 records are checked, not sampled.

## Reproducibility

- Git commit: `5e637c6dab9417b01cc5810e8d5ee44b134187c8`.
- Exact commands: `scripts/run_all.sh` (unmodified from what was actually run).
- Pools reused by path, not copied: `../ranking_eval_post_fuzzing/pools/pool{1,2,3}.json` -
  per-trace sha256 hashes for these pools already exist at
  `../ranking_eval_post_fuzzing/pools/pool{1,2,3}_trace_hashes.json` (unchanged, read-only
  reference).
- Runtime: Node.js v22.17.0; Provengo CLI 0.9.5 / `Provengo.uber.jar` (2026-01-10); OpenJDK
  17.0.18 - same as the ensemble-size-5 campaign.

## Deliverables

`EXPERIMENT_PROTOCOL.md` (this file), `RESULTS.md`, `CROSS_EVALUATION.md`,
`COMPARISON_SIZE3_VS_SIZE5.md`, `VALIDATION_REPORT.md`, plus `run_results.csv`,
`function_summary.csv`, `ensemble_overlap.csv`, `coverage_breakdown.csv`,
`cross_evaluation.csv`, `selection_stability.csv`, `comparison_size3_vs_size5.csv`,
`score_correlation.csv`, and per-pool exhaustive CSVs/summaries under `exhaustive/`.
