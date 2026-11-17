# Reproducibility

## Contents

- `extract_trace_coverage.js` - loads production `../ensemble-code.js` via Node's `vm` module
  (same pattern as `../ensemble-code.test.js`), computes each trace's state-feature set and
  CTD-unit set using the real production classification logic.
- `merge_pools.js` - merges the 4 pools' per-trace extracts into `dataset_pertrace.json`.
- `build_ensembles.js` - samples 5-trace ensembles (seeded PRNG) and unions their precomputed sets.
- `ranking_functions.js` - the 20 candidate ranking functions (Phase 3).
- `ranking_functions.test.js` - unit tests for all 20 (range, determinism, zero-handling,
  monotonicity).
- `run_experiment.js` - scores all 150 ensembles with all 20 functions -> `scores.csv`,
  `ensemble_coverage.csv`.
- `analyze.py` - score distributions, Spearman correlation, Top-10 overlap, redundancy, plots.
- `selected_functions.csv`, `report.md` - Phase 6/7 deliverables.

Raw provengo sample output (`pool1.json`..`pool4.json`, ~385MB each) is NOT kept in this
directory - it lives in `../../../products/coverage-experiments/ranking_function_screening/`
(gitignored via `library/provengo/.gitignore`'s `products/` rule), consistent with every other
experiment in this repo. Only the compact per-trace extracts
(`pool/pool1_pertrace.json`..`pool4_pertrace.json`, ~16KB each) and the merged
`dataset_pertrace.json` (~64KB) are tracked.

## How to regenerate

From `library/provengo/` (needs `python library/sut/sut.py` running on port 23242 - the
production SUT, started with `python ../sut/sut.py` relative to that directory, or
`python library/sut/sut.py` from the repo root):

```
for i in 1 2 3 4; do
  curl -s -X POST http://127.0.0.1:23242/reset > /dev/null
  provengo.bat sample --overwrite --size=10 --max-length=80 \
    -o ../../products/coverage-experiments/ranking_function_screening/pool${i}.json .
done
```

(`provengo.bat` resolves via PATH on this machine - `Provengo.uber.jar`'s own launcher; run
`provengo` instead if your PATH exposes it without the extension.)

Then, from this directory:

```
node extract_trace_coverage.js ../../products/coverage-experiments/ranking_function_screening/pool1.json pool/pool1
node extract_trace_coverage.js ../../products/coverage-experiments/ranking_function_screening/pool2.json pool/pool2
node extract_trace_coverage.js ../../products/coverage-experiments/ranking_function_screening/pool3.json pool/pool3
node extract_trace_coverage.js ../../products/coverage-experiments/ranking_function_screening/pool4.json pool/pool4
node merge_pools.js
node build_ensembles.js 42 150 ensembles.json
node run_experiment.js
python analyze.py
node ranking_functions.test.js
```

`provengo sample` has no `--seed` flag in this Provengo version, so the 4 pools themselves are
not bit-for-bit reproducible run to run (same limitation documented in this repo's other
experiment phases) - only the ensemble-sampling step (`build_ensembles.js`, seed=42, mulberry32
PRNG) and everything downstream of `dataset_pertrace.json` are exactly reproducible given that
file.

## What was actually run (this execution)

- 4 pools x 10 traces, `--max-length=80`, SUT reset before each pool. 40 traces total.
- `node extract_trace_coverage.js` per pool: 0 outside-universe CTD classifications in all 4
  pools (confirms the 72-unit universe is exhaustive for everything these traces produced).
- `node merge_pools.js`: union across all 40 traces reaches 5/5 state features and 72/72 CTD
  units - the pool has genuine headroom for ensembles to differ on both dimensions.
- `node build_ensembles.js 42 150 ensembles.json`: 150/150 distinct 5-trace combinations drawn
  on the first attempt each (no collisions against the deterministic mulberry32(42) stream, out
  of C(40,5)=658008 possible 5-subsets).
- `node run_experiment.js`: 150 ensembles x 20 functions = 3000 scores, all finite and in [0,100]
  (`correctness_checks.csv`).
- `python analyze.py`: wrote `score_distributions.csv/png`, `spearman_correlation.csv/png`,
  `top10_overlap.csv`, `redundancy_summary.csv`, `near_duplicate_pairs.csv`.
- `node ranking_functions.test.js`: 521/521 assertions passed.
- Regression check on the untouched production files: `node ../ensemble-code.test.js` (9/9
  passed), `node ../ctd-parameter-coverage.test.js` (51/51 passed).

## What was explicitly NOT done

- No bug/mutant detection evaluation - this is a pure ranking-behavior screening study, per the
  task's explicit scope. Bug-detection evaluation of the 7 selected functions is a separate next
  step (see `report.md` Section 9).
- `ensemble-code.js`, `lib_stories.js`, and every file under `mutation_pilot/`, `ranking_eval/`,
  `phase12_diagnostics/` through `phase22_final_experiment/` were not read-modified (only read)
  by this work; `git status`/`git diff` on those paths shows no changes from this session.
- Nothing was staged, committed, or pushed.
