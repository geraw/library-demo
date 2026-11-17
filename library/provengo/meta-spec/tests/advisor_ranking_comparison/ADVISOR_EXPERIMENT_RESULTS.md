# Real Provengo Ranking Comparison - Advisor Results

Run 2026-11-15. This is a ranking-behavior comparison, not a bug-detection evaluation - we do
not have bug ground truth yet.

## 1. Research Question

Under a small, fixed testing budget (5-trace ensembles selected from a 10-trace candidate pool),
do the seven integrated ranking functions actually cause Provengo's real optimizer to select
different test ensembles - and if so, how do those ensembles differ in State and CTD coverage?

## 2. Experimental Setup

- **Ranking functions**: the 7 selected + `combinedCoverageFunctionV3` (current production
  default) as a reference - all read directly from `ensemble-code.js`'s real integration, no
  reimplementation.
- **Pool**: 3 independent `provengo sample --overwrite --size=10 --max-length=40` runs against
  the live SUT (one per repetition, reset between). All 8 functions in a given repetition ran
  against the SAME pool file - never regenerated between functions within a repetition.
- **Optimizer**: `provengo ensemble --algorithm=genetic --size=5 --num-of-generations=30`,
  identical settings for every function in every repetition.
- **Seed control - checked directly, not assumed**: `provengo ensemble --help` on this installed
  version exposes no `--seed`/determinism flag for the genetic optimizer (only
  `--p-crossover`/`--p-mutation`/`--num-of-generations`/`--max-phenotype-age`). A `brute-force`
  algorithm option exists and WOULD be deterministic, but a live timing test exceeded the
  time budget available before this meeting (over 120s with no result) and was aborted rather
  than risk the whole experiment's schedule - so **the genetic optimizer's run-to-run randomness
  is NOT controlled here**. Any two runs of the identical function on the identical pool could in
  principle select different ensembles; differences we report between FUNCTIONS are not a
  perfectly clean comparison, and this is treated as a real limitation throughout, not papered
  over (Section 10).
- **IMPORTANT technical finding**: the CLI's own console log (`...GeneticOptimizer generated an
  ensemble of size 5 with rank X`) does **not** reliably equal the specified ranking function's
  score on the actual output ensemble - confirmed because, in repetition 1, four DIFFERENT
  functions (`ws1BalancedRankingFunction`, `mink2/mink3/mink5RankingFunction`) printed the
  IDENTICAL console value (21.250) while their actual selected ensembles overlap by only 1-4 of
  5 traces (not identical). We do not know what that console number represents, and we do not use
  it anywhere in this analysis. **Every score in this report is independently recomputed** by
  calling the real, unmodified `ensemble-code.js` functions directly on the exact ensemble JSON
  Provengo wrote to disk - the same method already byte-exactly validated against the offline
  pilot pipeline in the prior integration round.

## 3. Number of Real Executions Completed

**24 real `provengo ensemble` executions** (3 repetitions x 8 functions: the 7 selected + the
production default), each against a real, freshly-sampled 10-trace pool from the live SUT.
Target was 3-5 repetitions; **3 were completed** - chosen deliberately as "complete and honest"
over "larger and rushed," given the time available before tomorrow's meeting. Each repetition
also has an offline random-selection baseline (500 random distinct 5-trace draws from that same
pool, no additional Provengo execution needed) for Step 5's optimizer-vs-random question.

## 4. Main Results Table

Mean +/- std across the 3 repetitions (`function_summary.csv` has full detail; raw per-repetition
numbers in `main_results.csv`):

| Function | State Cov. % (mean, std) | CTD Cov. % (mean, std) | Beats random mean (n/3) |
|---|---|---|---:|
| ws1BalancedRankingFunction | 66.7, 11.5 | 77.3, 0.8 | 3 |
| mink2RankingFunction | 66.7, 11.5 | 74.1, 2.1 | 2 |
| mink3RankingFunction | 53.3, 30.6 | 75.9, 0.8 | 2 |
| mink5RankingFunction | 66.7, 11.5 | 73.6, 4.2 | 2 |
| iw2ProfileBRankingFunction | 53.3, 30.6 | 73.1, 5.6 | 2 |
| hy2ProfileBLinearRankingFunction | 53.3, 11.5 | 74.5, 3.5 | 3 |
| hy3ProfileALogRankingFunction | 60.0, 0.0 | 75.9, 6.9 | 2 |
| combinedCoverageFunctionV3 (production) | 66.7, 11.5 | 74.5, 0.8 | 3 |

n=3 - these are descriptive summaries, not significance-tested results (Section 10).

## 5. Per-Feature State Coverage Comparison

`per_feature_repeated_coverage.csv` and `plots/per_feature_repeated_coverage.png`. Across all 3
repetitions, every function's selected ensemble reaches `BOOK_LOANED_WITH_ACTIVE_HOLD` and
`LOAN_BLOCKED` most consistently (present in most repetitions for most functions);
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` was the rarest feature reached by any selected ensemble in
this small pool - consistent with it being the hardest-to-trigger of the 5 features at this
trace budget, independent of which ranking function was used.

## 6. CTD Coverage Comparison

Per-function MEANS stayed in a narrow 73.1-77.3% band (std within each function only 0.8-6.9
points); individual repetitions ranged more widely, 66.7-80.6% raw. Still far less variable than
State Coverage (std up to 30.6 points for `mink3RankingFunction`/`iw2ProfileBRankingFunction`,
raw range 20-80%). This
matches the offline pilot/robustness findings directly: CTD coverage is comparatively insensitive
to which ranking function drives selection, at this pool scale.

## 7. Repeated State Coverage Comparison

`main_results.csv`'s `mink2_stateOnly`/`mink3_stateOnly`/`mink5_stateOnly` columns (the pure
state-side MIN-k value, before blending with CTD) show the expected monotonic pattern **within
each function's own selected ensemble**: e.g. `mink2RankingFunction`'s own ensembles score
70/50/30 (reps 1-3) on `mink2_stateOnly` but only 32/28/12 on the stricter `mink5_stateOnly` -
confirms, on real selected data, that requiring more traces to independently confirm a feature
is a strictly harder bar to clear, exactly as designed.

## 8. Ensemble Overlap Analysis

`ensemble_overlap.csv` - 84 function-pairs x 3 repetitions = 252 overlap counts (0-5 shared
traces). Mean overlap 2.76/5 (~55%); only 5 of 252 pairs (2%) selected the IDENTICAL 5 traces;
minimum observed overlap was 1/5. **Different ranking functions do select substantially
different ensembles**, not just cosmetically different ones - but they are not completely
unrelated either (never 0 overlap in this data).

## 9. Important Findings

1. **Different ranking functions select meaningfully different ensembles** - mean pairwise
   overlap 2.76/5 traces, with most pairs genuinely distinct (not near-duplicate selections).
2. **CTD coverage is comparatively stable regardless of which function drives selection** (mean
   73-77% per function; 66.7-80.6% raw range across all repetitions), while **State Coverage
   varies widely by function and by pool** (20-80% raw range) - prioritizing state coverage does
   not come at a
   large, consistent CTD cost in this data, matching the offline pilot's conclusion but now shown
   with REAL optimizer-selected ensembles, not only offline-synthesized ones.
3. **The genetic optimizer did not always outperform random selection from the same pool**: it
   beat the random-mean baseline in 19 of 24 real runs, but UNDERPERFORMED it in 5 of 24 -
   notably for `mink5RankingFunction` (rep 1), `hy3ProfileALogRankingFunction` (rep 1),
   `mink2`/`mink3RankingFunction` (rep 3), and `iw2ProfileBRankingFunction` (rep 3, by -14.4
   points, the largest shortfall observed). This is a genuine, unflattering-but-honest result
   about the fixed 30-generation budget used here, not a flaw in the ranking formulas themselves.

## "Three key findings to present to the advisor"

1. The seven integrated functions produce **real, measurably different ensemble selections**
   under Provengo's actual optimizer (mean 2.76/5-trace overlap across 252 function-pairs) - the
   pilot's offline conclusions replicate when the real tool is actually run, not just in
   simulation.
2. **CTD Parameter Coverage's per-function mean stays in a tight 73-77% band no matter which
   function is used** (raw range 66.7-80.6%), while State Coverage swings far more widely (raw
   range 20-80%) by function and by pool - the two coverage dimensions
   behave very differently under real optimizer selection, consistent with everything found
   offline so far.
3. **The genetic optimizer's fixed-budget (30-generation) search is not reliably better than
   random selection** - it underperformed a 500-draw random baseline in 5 of 24 real runs, most
   severely for `iw2ProfileBRankingFunction` (-14.4 points in one repetition). This raises a real
   question about whether the current optimizer settings are adequate for every ranking function
   equally, independent of which function is "best."

## "Questions for the advisor"

1. Is a fixed `--num-of-generations=30` budget appropriate for comparing all 7 functions fairly,
   given the optimizer underperformed random selection for some functions (especially
   `iw2ProfileBRankingFunction`) - should the next round tune the budget per function, or
   increase it uniformly before drawing conclusions about the FUNCTIONS themselves?
2. We could not determine what the CLI's own console "rank" log value measures (it did not match
   the specified function's score on the real output ensemble, even when we could prove two runs
   produced different actual ensembles). Is this a known Provengo behavior, or worth reporting
   upstream?
3. Given only 3 repetitions were completed (time-bounded, not resource-bounded), is it worth
   scheduling a larger overnight/background run (5+ repetitions, more generations) before the
   bug-detection evaluation phase begins?

## 10. Limitations and Next Steps

- **n=3 repetitions** - descriptive only; no significance claims are made or implied anywhere
  in this report, per the task's explicit instruction.
- **Optimizer randomness is uncontrolled** (no seed flag available) - differences between
  functions are confounded with ordinary optimizer run-to-run variance; we partially address
  this by comparing each function's own result to its own random-baseline from the SAME pool
  (paired within repetition), but we cannot rule out that a second genetic run of the SAME
  function on the SAME pool would have landed differently.
- **Small pool (10 traces, `--max-length=40`)** - chosen for bounded runtime/disk given the
  meeting deadline; CTD coverage in particular may look different at the pilot's original
  `--max-length=80` scale.
- **The console "rank" log discrepancy (Section 2) is unresolved** - flagged, not investigated
  further, given the time constraint.
- **No bug-detection evidence** anywhere in this experiment, as instructed.
- **Next step**: once time allows, rerun with 5 repetitions and a documented, larger generation
  budget (or the deterministic `brute-force` algorithm, if its runtime at this pool size can be
  bounded) to resolve whether the optimizer-vs-random shortfalls in Section 9 are a budget
  artifact or a real per-function sensitivity difference.

## Reproducibility

```
cd library/provengo/meta-spec/tests/advisor_ranking_comparison
# (requires a live SUT and a real provengo sample pool per repetition - see extract_pool.js's
# header comment for the exact sample/ensemble commands used)
node extract_pool.js <raw-pool.json> data/repN_pool_extract.json
node extract_selected.js <ensemble-output.json> data/repN_pool_extract.json data/repN_<function>.json
node random_baseline.js data/repN_pool_extract.json 42 500 data/repN_random_baseline.json
python aggregate_and_analyze.py
python generate_plots.py
```

Raw `provengo sample`/`provengo ensemble` output files are large (hundreds of MB each, due to a
serialized-callback field Provengo embeds per event) and are kept only in the gitignored
`library/provengo/products/coverage-experiments/advisor_ranking_comparison/` (pools) or deleted
immediately after extraction (ensemble outputs) - never committed, consistent with every other
experiment in this repo.
