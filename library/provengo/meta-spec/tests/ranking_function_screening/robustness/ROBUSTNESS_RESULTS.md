# Ranking Function Pilot - Robustness Validation

Follow-up to `../PILOT_RESULTS.md`, run 2026-11-15. Scope: test how sensitive the pilot's
findings and 7-function selection are to ensemble size and to which traces are in the pool,
then reevaluate the selection with that evidence. **Not a bug-detection study** - no mutant or
bug data is used anywhere below; the mutation-testing track is untouched.

## 1. Executive Summary

Reused the original pilot's 20 ranking functions (`../ranking_functions.js`, unmodified) and
40-trace dataset (`../dataset_pertrace.json`, unmodified) for every analysis below - no new
traces were generated. Two robustness checks were run: **ensemble-size sensitivity** (3, 4, 5
traces per ensemble, same 40-trace pool) and **dataset stability** (the 4 original, mutually
independent 10-trace pools analyzed separately, plus the full 40-trace union for reference).

Headline results: the pilot's central finding - CTD coverage has far lower variance than state
coverage, so simple weighted-linear/Pythagorean-mean functions collapse together - **holds at
every tested size and in every independent subset**, and if anything strengthens as ensemble
size grows. `NL2_harmonic`'s redundancy with `WS1_balanced` is now confirmed exactly (rho=1.000,
std=0.000) across all 4 independent subsets, not just the original full pool - **recommend
replacing it with `MINK3`**, which shows robust independence under both checks. More
surprisingly: `IW2_profileB`, previously the sole non-redundant Importance-Weighted candidate,
**collapses to near-total redundancy with the baseline (mean rho=0.991) within each single
independent 10-trace subset** - its apparent diversity in the original full-pool study appears
to come from mixing traces across subsets with different characteristics, not from a robust
per-subset property. It is kept (no better ImportanceWeighted alternative exists) but flagged as
the weakest, least-robust member of the final selection.

## 2. Dataset and Methodology

- **Reused unchanged**: `../dataset_pertrace.json` (40 traces' precomputed state-feature/CTD-unit
  sets, from the real production classification code), `../ranking_functions.js` (20 functions).
  No new `provengo sample` runs were needed for Sections 2-4 below.
- **Ensemble-size sensitivity** (Section 3): `build_ensembles_sized.js` (new, generalizes
  `../build_ensembles.js` to any ensemble size and optional trace subset) drew 150 distinct
  ensembles of size 3 and size 4 from the SAME 40-trace pool, seed=42 (identical seed to the
  original size-5 run, for comparability). The original `../ensembles.json`/`../scores.csv`
  (size 5, seed 42) were reused directly as the third size point - not regenerated.
- **Dataset stability** (Section 4): the original 40-trace pool is 4 independent
  `provengo sample` invocations of 10 traces each (confirmed from `dataset_pertrace.json`'s
  `poolId` field - global indices 0-9/10-19/20-29/30-39), each with its own SUT reset. These 4
  pools (subsets A-D) are genuine independent replicates; 150 distinct 5-trace ensembles were
  drawn from each (seed=42, `C(10,5)=252` possible subsets per pool). A 5th configuration
  (`full40`) reuses the original pilot's full-pool result for reference - **explicitly not an
  independent 5th replicate**, since it is the union of A-D, not a separate sample.
- **Non-independence caveat honored**: the 150 ensembles within one config overlap heavily
  (drawn from only 10-40 traces); every statistic in Section 4 that claims "stability" is computed
  across the 4 INDEPENDENT CONFIGS (n=4 data points: one summary number per config), never by
  pooling all 600 ensembles as if they were 600 independent observations.
- **Provengo integration check** (Section 8): a new adapter (`provengo_integration_check.js`)
  wraps a pilot function to accept a raw `Event[][]` ensemble (as Provengo's
  `--ranking-function=<name>` CLI hook would pass), reconstructing the same
  `{stateCoveragePct, ctdCoveragePct, perFeatureTraceCount}` record from raw events via the real,
  unmodified `ensemble-code.js` classification functions, then calling the pure pilot formula.
  Verified against 5 real raw traces from `../../../products/coverage-experiments/ranking_function_screening/pool1.json`
  and reused in `robustness_checks.test.js` with a synthetic fixture.

## 3. Results by Ensemble Size

| Size | n ensembles | State mean/std (%) | CTD mean/std (%) | Near-duplicate pairs (rho>0.98) |
|---:|---:|---|---|---:|
| 3 | 150 | 65.20 / 22.52 | 79.85 / 4.41 | 51 |
| 4 | 150 | 74.53 / 19.09 | 85.11 / 3.29 | 33 |
| 5 | 150 | 79.47 / 17.33 | 88.30 / 2.77 | 33 |

CTD coverage is somewhat less saturated at smaller ensemble sizes (mean drops from 88.3% to
79.9%, std rises from 2.77 to 4.41 as size drops from 5 to 3) - expected, since fewer traces are
unioned together. State coverage's std stays 3.5-7.7x larger than CTD's std at every size
(5.1x at size 3, widening to 6.3x at size 5) - **the core imbalance driving the pilot's findings
holds, and strengthens, at every tested size**, not just at size 5.

Near-duplicate pair count is actually HIGHER at size 3 (51) than at sizes 4-5 (33 each) - smaller
ensembles produce MORE score agreement among functions, not less. Root cause, confirmed by
inspecting `MINK5` specifically: `MINK5`'s k=5 redundancy threshold can never be met when the
ensemble itself only has 3 traces (`min(c_i,5)` is capped at 3, not 5), so at size 3 it behaves
as a purely linear function of `c_i` - mechanically closer to the presence-weighted baseline than
it is at size 5 where saturation can actually occur. `MINK5` vs `WS1_balanced`: rho=0.818 at
size 3 vs rho=0.558 at size 5 - **MIN-k functions whose k approaches or exceeds the ensemble size
lose their distinguishing mechanism**. Full detail: `score_distributions_by_size.csv`,
`near_duplicates_by_size.csv`, `coverage_by_size.csv`.

Full per-function rho-vs-`WS1_balanced` across sizes (`selected_vs_baseline_by_size.csv`):

| Function | Size 3 | Size 4 | Size 5 | Trend |
|---|---:|---:|---:|---|
| HY2_profileB_linear | 0.810 | 0.696 | 0.583 | More independent as size grows |
| MINK5 | 0.818 | 0.697 | 0.558 | More independent as size grows (ceiling effect at small sizes, above) |
| MINK3 | 0.819 | 0.685 | 0.598 | More independent as size grows |
| MINK2 | 0.878 | 0.732 | 0.711 | More independent as size grows, smaller effect |
| HY3_profileA_log | 0.885 | 0.736 | 0.619 | More independent as size grows |
| IW2_profileB | 0.843 | 0.880 | 0.907 | **Less independent as size grows** - opposite trend |
| NL2_harmonic | 1.000 | 1.000 | 1.000 | Fully redundant at every size |

`IW2_profileB` is the only selected function whose independence from the baseline SHRINKS as
ensemble size grows - a trend that, combined with Section 4's subset finding, is the strongest
signal in this whole study that `IW2_profileB`'s contribution is the least robust of the seven.

## 4. Stability Across Trace Subsets

| Config | Independent? | n ensembles | State mean/std (%) | CTD mean/std (%) | Near-dup pairs |
|---|---|---:|---|---|---:|
| subsetA (pool1, traces 0-9) | yes | 150 | 79.07 / 4.23 | 87.86 / 2.43 | 70 |
| subsetB (pool2, traces 10-19) | yes | 150 | 78.27 / 7.30 | 88.00 / 1.92 | 78 |
| subsetC (pool3, traces 20-29) | yes | 150 | 54.67 / 10.28 | 89.56 / 2.05 | 76 |
| subsetD (pool4, traces 30-39) | yes | 150 | 93.33 / 9.46 | 88.31 / 3.17 | 56 |
| full40 (union of A-D) | **no - not independent** | 150 | 79.47 / 17.33 | 88.30 / 2.77 | 33 |

CTD mean is remarkably stable across all 4 independent pools (87.9-89.6%, a 1.7-point spread) -
CTD saturation is a robust property of this SUT's fuzzing behavior, not an artifact of one
sample. **State coverage is NOT stable across pools**: subsetC's mean state coverage (54.7%) is
dramatically lower than subsetA/B/D (78-93%) - pool3's 10 traces are intrinsically less
state-rich than the other three pools. The original pilot's 40-trace pool averages this
heterogeneity away; any single 10-trace sample would have given a visibly different picture of
"typical" state coverage. This is a genuine, honest limitation of using only 4 pools (Section 9).

Selected functions' rho vs. `WS1_balanced`, mean +/- std across the 4 INDEPENDENT configs only
(`selected_stability_summary.csv`):

| Function | Mean rho | Std rho | Min | Max | n |
|---|---:|---:|---:|---:|---:|
| NL2_harmonic | 1.000 | 0.000 | 1.000 | 1.000 | 4 |
| IW2_profileB | 0.991 | 0.019 | 0.962 | 1.000 | 4 |
| MINK2 | 0.547 | 0.145 | 0.343 | 0.688 | 4 |
| MINK5 | 0.416 | 0.204 | 0.190 | 0.678 | 4 |
| HY3_profileA_log | 0.404 | 0.212 | 0.173 | 0.665 | 4 |
| MINK3 | 0.385 | 0.213 | 0.148 | 0.626 | 4 |
| HY2_profileB_linear | 0.368 | 0.234 | 0.108 | 0.650 | 4 |

**This is the most important new finding of the robustness study.** `NL2_harmonic`'s redundancy
is not just confirmed but perfectly stable (std=0.000) - every one of the 4 independent pools
shows it tracking `WS1_balanced` exactly. `IW2_profileB`, which looked like a genuinely different
function in the original full-pool analysis (rho=0.907), is revealed to be ALMOST as redundant as
`NL2_harmonic` once each pool is tested on its own (mean rho=0.991, min=0.962) - its apparent
independence in the original study was likely an artifact of mixing pool3's unusually low state
coverage with the other three pools' higher coverage, not a property that holds within one
coherent sample. `MINK2/MINK3/MINK5/HY2/HY3` all show LOWER (more independent) rho within
individual pools than the original full-pool numbers suggested - their independence is not just
confirmed but conservative; the full-pool study, if anything, understated how different these
functions are from the baseline.

## 5. Correlation and Top-10 Overlap Analysis

Full matrices: `data/size{3,4,5}_spearman.csv`, `data/size{3,4,5}_top10overlap.csv`,
`data/{subsetA,subsetB,subsetC,subsetD,full40}_spearman.csv`. Key summary figures are the two
tables in Sections 3 and 4 above (per-function rho vs. the baseline, which is the question this
robustness study actually needs answered - the original pilot's `PILOT_RESULTS.md` already has
the complete pairwise matrices for the single size-5/full-pool case and is not repeated here).

## 6. Evaluation of the Original Seven Functions

- **WS1_balanced**: stable baseline at every size and in every subset. No change.
- **MINK2**: independence confirmed, strengthened within subsets. No change.
- **MINK5**: independence confirmed at size 5 (the production default and the size this function
  was selected for); documented ceiling-effect caveat below size 5 (Section 3). No change -
  the caveat is informational, not disqualifying, since size 5 remains the primary target scale.
- **IW2_profileB**: independence does NOT replicate within single independent subsets (Section 4)
  and is trending toward the baseline as ensemble size grows (Section 3) - the weakest-supported
  member of the original seven. Kept anyway (Section 7) because no sibling Importance-Weighted
  profile is any better and dropping the whole family loses a methodologically distinct
  mechanism entirely - but flagged prominently as the first candidate to cut if the set must
  shrink further, or if a future study finds a better importance-weighting approach.
- **HY2_profileB_linear, HY3_profileA_log**: both independence findings confirmed and
  strengthened by both robustness checks. No change.
- **NL2_harmonic**: redundancy with `WS1_balanced` confirmed and strengthened to rho=1.000,
  std=0.000 across 4 independent subsets, and >=0.9999 at every tested size. This is now a
  structural finding (shared by the entire Nonlinear(S,P)-only family - `NL1_geometric` and
  `NL3_quadratic` show the identical pattern, as do `WS2-4`), not a size-5-specific
  coincidence. **Recommended for replacement** (Section 7).

## 7. Recommended Final Selection and Justification

| Function | Original Selection | Robustness Finding | Keep/Replace | Reason |
|---|---|---|---|---|
| WS1_balanced | yes | Stable baseline at every size/subset. | Keep | Required baseline. |
| MINK2 | yes | Independence confirmed, strengthened within subsets. | Keep | Robust. |
| MINK5 | yes | Independence confirmed at size 5; ceiling-effect caveat below size 5. | Keep | Robust at the target scale. |
| IW2_profileB | yes | Independence does not replicate within single independent subsets (mean rho=0.991 vs. WS1); shrinks further as size grows. | Keep (flagged) | Only available ImportanceWeighted representative; weakest of the 7. |
| HY2_profileB_linear | yes | Independence confirmed, strengthened - most robust non-baseline function overall. | Keep | Strongest evidence of any candidate. |
| HY3_profileA_log | yes | Independence confirmed, strengthened. | Keep | Robust, distinct mechanism from HY2. |
| NL2_harmonic | yes | Redundancy with WS1 confirmed exactly (rho=1.000, std=0.000) across every independent subset and every size - structural, affects the whole Nonlinear(S,P) family. | **Replace -> MINK3** | No longer defensible as an independent signal. |

**Full table with reasons**: `final_comparison.csv` (includes `MINK3`'s own row). **Final
recommended 6-7**: `WS1_balanced`, `MINK2`, `MINK3`, `MINK5`, `IW2_profileB` (flagged),
`HY2_profileB_linear`, `HY3_profileA_log` - 7 functions, `final_selection.csv`.

This is not an automatic swap based on one correlation number: `MINK3` was re-examined
specifically because the original pilot excluded it as a MIN-k "interior point" redundant with
`MINK2`/`MINK5` using ONLY the size-5/full-pool data; this robustness study shows `MINK3`'s
independence from the baseline is itself robust across sizes and independent subsets (mean
rho=0.385, comparable to `HY2`/`HY3`, the two strongest non-baseline candidates) - stronger,
more broadly-tested evidence than the standard that excluded it originally. Interpretability is
preserved (`MINK2`/`MINK3`/`MINK5` now form a complete, easily-explained "mild/moderate/strict
redundancy threshold" spectrum). Methodological family coverage goes from 5/5 families to 4/5
(Nonlinear is dropped) - a deliberate trade-off, justified because the Nonlinear family's lack of
diversity is now shown to be structural (any smooth function of just two scalars, one
near-constant, collapses onto a linear combination) rather than a single-dataset artifact, so
"keeping a Nonlinear representative" would not actually buy real methodological diversity here.
`IW2_profileB` was NOT replaced despite weaker evidence than `NL2_harmonic`'s redundancy case,
specifically per the task's instruction not to swap on one metric alone: no alternative
Importance-Weighted profile is any better (`IW1`/`IW3`/`IW4` are all rho=1.0 with each other and
~0.906-0.981 with the baseline, worse than `IW2`), and dropping the family loses a distinct,
interpretable mechanism (subjective state-importance weighting) that may still prove useful once
tested against real bug-detection data, which this pilot does not have.

## 8. Provengo Integration Feasibility

Checked directly (`provengo_integration_check.js`, `robustness_checks.test.js`), not assumed:

- **Required input data is available**: all 20 functions (and so all 7 selected) can be computed
  from a raw `Event[][]` ensemble alone - no data beyond what a live `provengo ensemble` run
  already produces.
- **CTD classification remains consistent**: the adapter calls the real, unmodified
  `ensemble-code.js` `ctdParameterCoverageDetails` - proven to match the precomputed-dataset
  pipeline exactly (20/20 functions, byte-identical scores) on a real 5-trace raw ensemble sample
  from `pool1.json`.
- **Per-feature trace frequency can be calculated** directly from raw marker events (same
  `Ctrl.doMark`-based dedup the production code already relies on) - no new instrumentation
  needed.
- **Each function produces a deterministic score**: confirmed (`robustness_checks.test.js` T2/T3).
- **No changes to Library business logic required**: every one of the 20 functions (and so the 7
  selected) reads only `ensemble-code.js`'s existing exported classification functions; `dal.js`,
  `interfaces.library.js`, `sut.py`, and the CTD/state definitions themselves are untouched by
  this entire study.

**Technical limitations found**:
1. The 20 pilot functions take a precomputed `{stateCoveragePct, ctdCoveragePct,
   perFeatureTraceCount}` record, not a raw ensemble - wiring one into the real Provengo CLI
   needs the thin adapter demonstrated here (proven correct, not yet applied to any production
   file).
2. `provengo`'s `meta-spec/` auto-load is per top-level file, non-recursive (established in the
   original pilot work) - a real CLI wire-up requires physically placing the chosen adapter
   function in a file directly under `meta-spec/` (e.g. appended to `ensemble-code.js`, or a new
   sibling file), not left inside `meta-spec/tests/ranking_function_screening/`. Not done here,
   per the task's explicit instruction not to integrate yet.
3. `provengo ensemble --ranking-function=<name>` evaluates exactly one named function per CLI
   invocation - there is no way to compare several candidates in a single run; multi-candidate
   comparison (as this whole pilot does) requires either repeated CLI invocations (the existing
   mutation-testing track's approach) or this pilot's own offline, precomputed-dataset scoring
   (which deliberately bypasses the CLI for screening purposes).

## 9. Limitations

- **Still no bug-detection ground truth** anywhere in this robustness study, same as the original
  pilot - "robust"/"redundant" here means rank-agreement stability across sizes/subsets, not
  anything about real or seeded bug detection.
- **Only 4 independent subsets exist** in the current dataset (the 4 original `provengo sample`
  pools) - the task asked for "at least five... where feasible"; a true 5th independent replicate
  would require a NEW `provengo sample` run, which was judged unnecessary scope creep for this
  pass (the task said to reuse data wherever possible and regenerate traces only if something is
  genuinely missing - 4 independent configs plus the non-independent full-pool union were judged
  sufficient to answer the stability question honestly, with the single-pool-count limitation
  stated explicitly here rather than silently generating a 5th pool to hit a round number).
- **subsetC's low state coverage (mean 54.7% vs. 78-93% for the other 3 pools)** shows real,
  non-trivial pool-to-pool heterogeneity with only n=4 samples - not enough to characterize the
  underlying distribution precisely, only enough to show it is NOT uniform.
- **MIN-k ceiling effects at small ensemble sizes** (Section 3) mean `MINK4`/`MINK5` specifically
  should be read with their documented size dependency in mind if ever applied at ensemble sizes
  below 5.
- **IW2_profileB's flagged weakness** is itself based on only 4 independent data points; a
  larger-scale follow-up (more independent pools) could still vindicate or further undermine it.

## 10. Reproducibility

From `library/provengo/meta-spec/tests/ranking_function_screening/robustness/` (no SUT, no
`provengo` CLI needed - everything here reuses `../dataset_pertrace.json` and `../ranking_functions.js`):

```
node build_ensembles_sized.js 42 150 3 data/size3.json
node build_ensembles_sized.js 42 150 4 data/size4.json
node run_experiment_generic.js data/size3.json data/size3
node run_experiment_generic.js data/size4.json data/size4
cp ../scores.csv data/size5_scores.csv
cp ../ensemble_coverage.csv data/size5_coverage.csv
python analyze_size_sensitivity.py

node build_ensembles_sized.js 42 150 5 data/subsetA_pool1.json "0,1,2,3,4,5,6,7,8,9"
node build_ensembles_sized.js 42 150 5 data/subsetB_pool2.json "10,11,12,13,14,15,16,17,18,19"
node build_ensembles_sized.js 42 150 5 data/subsetC_pool3.json "20,21,22,23,24,25,26,27,28,29"
node build_ensembles_sized.js 42 150 5 data/subsetD_pool4.json "30,31,32,33,34,35,36,37,38,39"
node run_experiment_generic.js data/subsetA_pool1.json data/subsetA
node run_experiment_generic.js data/subsetB_pool2.json data/subsetB
node run_experiment_generic.js data/subsetC_pool3.json data/subsetC
node run_experiment_generic.js data/subsetD_pool4.json data/subsetD
python analyze_dataset_stability.py

node robustness_checks.test.js
node ../ranking_functions.test.js
node ../../ensemble-code.test.js
node ../../ctd-parameter-coverage.test.js

# Provengo-integration feasibility proof (needs one real raw pool file - large, gitignored):
node provengo_integration_check.js ../../../../products/coverage-experiments/ranking_function_screening/pool1.json "0,1,2,3,4"
```

Results of this run: `robustness_checks.test.js` 69/69 passed; `../ranking_functions.test.js`
521/521 passed (unchanged); `../../ensemble-code.test.js` 9/9 passed (unmodified production
regression); `../../ctd-parameter-coverage.test.js` 51/51 passed (unmodified production
regression); the integration-feasibility script matched on all 20 functions (adapter output ==
direct output) against a real 5-trace raw ensemble. `git status`/`git diff` show no changes to
`ensemble-code.js`, `lib_stories.js`, any Library business logic, or any CTD/state definition
from this work - every new file lives under this `robustness/` subdirectory (plus `data/` for
generated CSV/JSON). Nothing was staged, committed, or pushed.
