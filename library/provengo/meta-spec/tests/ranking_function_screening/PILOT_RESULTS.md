# Ranking Function Screening Pilot - Results

Branch `parameter-coverage-redesign`, run 2026-11-13/14. Scope: screen 20 candidate ranking
functions (State Coverage + CTD Parameter Coverage) and narrow to 6-7 for a later, separate
bug-detection evaluation. **This is not a bug-detection study** - no mutant, bug, or SUT-fault
data is used anywhere below.

## 1. Executive Summary

Generated 40 fresh traces (4 independent pools of 10, `--max-length=80`, live production SUT),
extracted each trace's real state-feature and CTD-unit coverage using the actual production
classification code (`ensemble-code.js`'s `distinctStateFeaturesHit`/`ctdParameterCoverageDetails`,
loaded unmodified via Node's `vm` module - not reimplemented), then synthesized 150 distinct
5-trace ensembles (seeded PRNG, documented below) and scored every one with all 20 candidate
functions (3,000 scores total, all finite and in [0,100]).

Main finding: **CTD Parameter Coverage is nearly saturated at this ensemble size** (80.6-94.4%
across all 150 ensembles, mean 88.3%, std 2.8) while **State Coverage varies widely** (20-100%,
mean 79.5%, std 17.3 - 37/150 ensembles reach all 5 features, 9/150 reach 2 or fewer). As a
direct consequence, every function that combines S and P through a *simple* weighted-linear or
Pythagorean-mean formula (the entire Weighted-State+CTD and Nonlinear families, plus 3 of 4
Importance-Weighted profiles) collapses onto essentially the same ranking (Spearman rho >= 0.996,
Top-10 overlap 10/10 in every pair) - state coverage alone is driving almost all of their
variance. The functions that look at **per-feature trace *frequency*** rather than presence/union
(MIN-k, Hybrid Frequency+Importance) and the one importance profile that weights a *different*
feature most heavily (Profile B) are the only candidates that rank ensembles meaningfully
differently from that large cluster.

## 2. Dataset Description

- 40 traces: 4 independent `provengo sample --overwrite --size=10 --max-length=80` runs against
  the live production SUT (`python library/sut/sut.py`, port 23242), SUT reset (`POST /reset`)
  before each pool. No `--seed` flag exists in this Provengo version, so pool-to-pool trace
  content is not bit-for-bit reproducible (documented limitation, consistent with every other
  phase in this repo's broader research track).
- Per-trace coverage extracted via the real production code (`ensemble-code.js`), not
  reimplemented: 0 CTD classifications fell outside the declared 72-unit universe in any of the
  40 traces (diagnostic check - confirms the universe enumeration is exhaustive for what these
  traces actually produced).
- Per-trace state-feature count ranged 0-4 out of 5; per-trace CTD-unit count ranged 19-49 out of
  72. Union across all 40 traces reaches 5/5 state features and 72/72 CTD units - the pool has
  real headroom for ensembles to differ on both axes, not an artifact of too little data.
- 150 five-trace ensembles, sampled by a seeded `mulberry32(42)` PRNG drawing distinct 5-element
  subsets of the 40-trace pool (`build_ensembles.js`); all 150 draws were distinct 5-subsets on
  the first attempt (no collisions), out of C(40,5) = 658,008 possible subsets - the requested
  ensemble count (100-200) was reached without needing to tolerate duplicates.
- Ensemble coverage: State Coverage min=20.00 max=100.00 mean=79.47 std=17.33 (%); CTD Parameter
  Coverage min=80.56 max=94.44 mean=88.30 std=2.77 (%). Full detail in `ensemble_coverage.csv`.
- **Limitation:** 40 traces is a small pool relative to the model's real state space; a larger
  pool would likely reduce CTD's saturation (more varied per-trace combinations could push the
  per-ensemble union lower on average) and might change which functions cluster together. This
  pilot's redundancy findings (Section 5) should be read as "redundant **at this scale**," not as
  a universal property of these formulas.

## 3. Candidate Ranking Functions

All 20 operate on each ensemble's precomputed `{stateCoveragePct, ctdCoveragePct,
perFeatureTraceCount}` record (never re-reads raw trace events), use **both** dimensions, return
a value in [0,100], are deterministic, and are monotonic non-decreasing in state coverage, CTD
coverage, and every per-feature trace count (holding the others fixed) - verified for all 20 by
`ranking_functions.test.js` (521/521 assertions, including explicit zero/full-coverage boundary
checks and a per-feature-count monotonicity sweep 0..5). `S` = state fraction in [0,1], `P` = CTD
fraction in [0,1], `c_i` = number of the ensemble's 5 traces (0-5) whose independently-reconstructed
coverage set contains state feature `i`.

| ID | Function | Formula | Hypothesis | Parameters |
|---|---|---|---|---|
| WS1_balanced | Balanced 50/50 | `100*(0.5*S + 0.5*P)` | State and CTD equally informative; mirrors production `combinedCoverageFunctionV3` weights. | wState=0.5, wCtd=0.5 |
| WS2_state60 | State-leaning 60/40 | `100*(0.6*S + 0.4*P)` | A mild state tilt better reflects that suspicious states, not parameter variety, are the primary bug-proxy. | wState=0.6, wCtd=0.4 |
| WS3_state70 | State-priority 70/30 | `100*(0.7*S + 0.3*P)` | Task's own "state-priority" example weighting. | wState=0.7, wCtd=0.3 |
| WS4_state80 | Strong state-priority 80/20 | `100*(0.8*S + 0.2*P)` | Near-dominant state weight, testing the advisor's stated preference at its strongest plausible setting. | wState=0.8, wCtd=0.2 |
| WS5_ctd70 | CTD-priority 30/70 (contrast) | `100*(0.3*S + 0.7*P)` | Deliberate contrast: would parameter-diversity-dominant weighting rank differently from state-leaning candidates? | wState=0.3, wCtd=0.7 |
| MINK2 | MIN-2 state redundancy | `100*(0.5*(1/5)*sum_i min(c_i,2)/2 + 0.5*P)` | A feature hit by only 1/5 traces is weaker evidence than hit by 2+; require mild redundancy for full credit. | k=2, wState=0.5, wCtd=0.5 |
| MINK3 | MIN-3 state redundancy | `100*(0.5*(1/5)*sum_i min(c_i,3)/3 + 0.5*P)` | Raises the redundancy bar to a majority of the ensemble's traces. | k=3, wState=0.5, wCtd=0.5 |
| MINK4 | MIN-4 state redundancy | `100*(0.5*(1/5)*sum_i min(c_i,4)/4 + 0.5*P)` | Near-unanimous requirement; tests whether this starves most ensembles' scores. | k=4, wState=0.5, wCtd=0.5 |
| MINK5 | MIN-5 state redundancy (unanimous) | `100*(0.5*(1/5)*sum_i min(c_i,5)/5 + 0.5*P)` | Strictest variant: full credit only if all 5 traces independently reach the feature. | k=5, wState=0.5, wCtd=0.5 |
| IW1_profileA | Hold-interaction emphasis, 70/30 | `100*(0.7*IWP(ProfileA) + 0.3*P)` | Hold/loan co-occurrence anomalies judged most suspicious. | profile=A (subjective), wState=0.7, wCtd=0.3 |
| IW2_profileB | Cross-entity emphasis, 70/30 | `100*(0.7*IWP(ProfileB) + 0.3*P)` | Alternative subjective judgment: cross-book/user relations matter more than hold timing. | profile=B (subjective), wState=0.7, wCtd=0.3 |
| IW3_profileC_moderate | Moderate skew (softened A), 70/30 | `100*(0.7*IWP(ProfileC) + 0.3*P)` | Does a milder version of Profile A's skew still reorder ensembles, or only strong skews matter? | profile=C (subjective), wState=0.7, wCtd=0.3 |
| IW4_profileD_strong | Strong skew, state-dominant 80/20 | `100*(0.8*IWP(ProfileD) + 0.2*P)` | Near-exclusive focus on two anomaly features at high state weight - most aggressive single-purpose candidate. | profile=D (subjective), wState=0.8, wCtd=0.2 |
| HY1_profileA_linear | Profile A + linear frequency, 60/40 | `100*(0.6*HY(ProfileA, linear) + 0.4*P)` | Does rewarding redundancy ON TOP of importance surface ensembles plain presence-weighting misses? | profile=A, freq=linear, wState=0.6, wCtd=0.4 |
| HY2_profileB_linear | Profile B + linear frequency, 60/40 | `100*(0.6*HY(ProfileB, linear) + 0.4*P)` | Isolates how much the importance *profile* (vs. the frequency mechanism) drives ranking differences. | profile=B, freq=linear, wState=0.6, wCtd=0.4 |
| HY3_profileA_log | Profile A + log-dampened frequency, 50/50 | `100*(0.5*HY(ProfileA, log) + 0.5*P)` | Diminishing returns per extra trace reaching a feature - does damping redundancy credit change the ranking vs. linear credit? | profile=A, freq=log, wState=0.5, wCtd=0.5 |
| HY4_profileC_linear_statepriority | Profile C + linear frequency, 70/30 | `100*(0.7*HY(ProfileC, linear) + 0.3*P)` | Moderate importance skew plus full frequency credit at the advisor-preferred 70/30 split. | profile=C, freq=linear, wState=0.7, wCtd=0.3 |
| NL1_geometric | Geometric mean of S, P | `100*sqrt(S*P)` | Penalizes lopsided ensembles (high on one dimension, near-zero on the other) harder than any linear weighting. | none |
| NL2_harmonic | Harmonic mean of S, P | `100*(2*S*P)/(S+P)`, 0 if S=P=0 | Dominated by the *smaller* dimension even more strongly than geometric mean - the strictest "weakest link" candidate. | none |
| NL3_quadratic | Quadratic (RMS) mean of S, P | `100*sqrt((S^2+P^2)/2)` | Convex counterpart to NL1/NL2: rewards the stronger dimension instead of punishing the weaker one. | none |

`IWP` = importance-weighted presence (binary hit/miss per feature, weighted). `HY` = hybrid
frequency+importance (full 0-5 count per feature, weighted, damped by the named `freq` function).
Importance profiles A-D are listed in `ranking_functions.js` with one-line rationale each - **all
four are subjective judgment calls illustrating plausible "suspiciousness" orderings, not
empirically validated against any bug data** (this pilot has none).

## 4. Experimental Results

| Function | Mean | Std | Distinct Scores / Ties | Notes |
|---|---:|---:|---:|---|
| WS1_balanced | 83.88 | 8.53 | 34 / 116 | Part of the large saturated cluster (see Section 5). |
| WS2_state60 | 83.00 | 10.26 | 34 / 116 | " |
| WS3_state70 | 82.12 | 12.02 | 34 / 116 | " |
| WS4_state80 | 81.23 | 13.78 | 34 / 116 | " |
| WS5_ctd70 | 85.65 | 5.22 | 34 / 116 | Lowest std of the WS family - CTD-dominant weighting compresses the range, as expected given CTD's own low variance (std 2.77%). |
| MINK2 | 77.68 | 8.13 | 51 / 99 | More distinct scores than any WS/NL/IW1,3,4 function - frequency information adds real resolution. |
| MINK3 | 72.50 | 7.66 | 64 / 86 | " |
| MINK4 | 67.93 | 6.86 | 70 / 80 | " |
| MINK5 | 63.77 | 5.98 | 73 / 77 | Most distinct scores of the whole MIN-k family; mean drops steadily k=2->5 as the redundancy bar rises, exactly as hypothesized. |
| IW1_profileA | 83.08 | 13.57 | 41 / 109 | Degenerate with IW3/IW4 (Section 5). |
| IW2_profileB | 78.29 | 15.98 | 45 / 109 | The one IW profile that is NOT degenerate with the others. |
| IW3_profileC_moderate | 82.78 | 12.88 | 41 / 109 | Degenerate with IW1/IW4. |
| IW4_profileD_strong | 78.71 | 19.36 | 41 / 109 | Highest std of any function (19.36) - the most extreme profile produces the widest score spread, but still rank-identical to IW1/IW3 (rho=1.0). |
| HY1_profileA_linear | 57.18 | 8.24 | 107 / 43 | Near-duplicate of HY4 (rho=0.995). |
| HY2_profileB_linear | 56.55 | 7.02 | 102 / 48 | Most independent function in the whole study relative to WS1_balanced (rho=0.583). |
| HY3_profileA_log | 69.34 | 7.56 | 138 / 12 | Most distinct scores (fewest ties) of any of the 20 functions. |
| HY4_profileC_linear_statepriority | 52.61 | 9.22 | 93 / 57 | Near-duplicate of HY1 (rho=0.995). |
| NL1_geometric | 83.09 | 10.26 | 34 / 116 | Degenerate with WS1/NL2/NL3 (rho=1.0). |
| NL2_harmonic | 82.39 | 11.77 | 34 / 116 | " |
| NL3_quadratic | 84.60 | 7.24 | 34 / 116 | " |

Full table: `score_distributions.csv`. Per the task's instruction, raw score magnitudes are **not**
compared across different formulas as evidence of quality anywhere in this report - only
within-formula distributional facts (used above) and cross-formula **rank** agreement (below).

### Correlation and Top-10 overlap (selected sub-matrices; full matrices in
`spearman_correlation.csv` / `top10_overlap.csv`, visualized in `spearman_correlation.png`)

**The large degenerate cluster** - WS1-4, IW1/IW3/IW4, NL1-3 (8 functions): pairwise Spearman
rho in [0.996, 1.000], Top-10 overlap 10/10 for every pair. WS5_ctd70 sits at the edge of this
cluster (rho=0.996 with every member) rather than fully inside it.

**MIN-k family internal spread** (not degenerate with itself):

| | MINK2 | MINK3 | MINK4 | MINK5 |
|---|---:|---:|---:|---:|
| MINK2 | 1.000 | 0.907 | 0.849 | 0.826 |
| MINK3 | | 1.000 | 0.967 | 0.944 |
| MINK4 | | | 1.000 | 0.988 |
| MINK5 | | | | 1.000 |

Top-10 overlap MINK2/MINK5 = 3/10, MINK2/MINK3 = 6/10, MINK4/MINK5 = 8/10 - the family forms a
genuine spectrum, not a single cluster; MINK4/MINK5 are themselves close to redundant (rho=0.988).

**Hybrid family internal spread**:

| | HY1 | HY2 | HY3 | HY4 |
|---|---:|---:|---:|---:|
| HY1 | 1.000 | 0.840 | 0.973 | 0.995 |
| HY2 | | 1.000 | 0.780 | 0.869 |
| HY3 | | | 1.000 | 0.961 |
| HY4 | | | | 1.000 |

HY1/HY4 are near-duplicates (rho=0.995, overlap 10/10); HY2 is the outlier of its own family
(rho 0.780-0.869 with the other three).

**Distance from the WS1_balanced baseline** for the eventually-selected non-WS candidates:
MINK2 rho=0.711 (overlap 4/10), MINK5 rho=0.558 (overlap 2/10), IW2 rho=0.907 (overlap 10/10 -
see caveat below), HY2 rho=0.583 (overlap 1/10), HY3 rho=0.619 (overlap 3/10), NL2 rho=1.000
(overlap 10/10 - fully degenerate with the baseline at this scale).

**Caveat on Top-10 overlap as a metric**: IW2_profileB has only moderate rank correlation with
IW1/IW3/IW4 (rho=0.724) yet *identical* Top-10 sets (10/10) - the ensembles with full or
near-full state coverage dominate the top of every state-weighted ranking regardless of exact
weighting, so Top-10 overlap is a coarse, saturation-prone metric here; Spearman rho over the
full 150-ensemble ranking is the more sensitive signal for distinguishing these functions, and is
weighted more heavily in Section 6's selection.

### Correctness (`correctness_checks.csv`)

All 20 functions: 150/150 scores in [0,100], 0 NaN/non-finite values, deterministic (verified by
`ranking_functions.test.js`'s T1a across repeated calls), zero-coverage ensembles score exactly 0
and full-coverage ensembles score exactly 100 for every function (T2/T3), monotonic in CTD alone,
state alone, and per-feature trace count alone (T4/T5/T6, 0..5 sweep).

## 5. Redundancy Analysis

At this dataset's scale, CTD coverage (std=2.77% across all 150 ensembles) contributes far less
variance than state coverage (std=17.33%) to any formula that combines them close to linearly, so
**8 of the 20 functions collapse onto one ranking** (WS1-4, NL1-3, plus IW1/IW3/IW4 forming a
second, slightly-offset but still rho=1.0-with-each-other cluster that is itself rho>=0.906 with
the first cluster - see `near_duplicate_pairs.csv`, 33 pairs exceed rho=0.98). This is a property
of *this* dataset's CTD saturation, not a proof that these formulas are mathematically equivalent
in general - a pool with more per-trace CTD variance would likely separate them. The functions
that escape this collapse all share one trait: they read **per-feature trace frequency (c_i)**
rather than only the ensemble-level union (MIN-k, Hybrid) or use an importance profile that
weights a feature outside the hold-centric cluster most heavily (IW2_profileB).

## 6. Selected Functions

| Function | Why Selected | What Hypothesis It Tests |
|---|---|---|
| WS1_balanced | Required simple balanced baseline; representative of the 8-function degenerate cluster (rho>=0.996 with WS2-4, NL1-3, overlap 10/10) - no need to carry more than one of them forward. | State and CTD are equally informative. |
| MINK2 | Least redundant MIN-k variant vs. MINK5 within its own family (rho=0.826) and vs. the baseline (rho=0.711, overlap 4/10). | Mild redundancy requirement (>=2/5 traces) changes which ensembles rank highest. |
| MINK5 | Opposite end of the MIN-k spectrum from MINK2; the single most different candidate from WS1_balanced among all weighted/MIN-k/nonlinear functions (rho=0.558, overlap 2/10). | Strict/unanimous (5/5 traces) redundancy requirement is a materially different notion of "coverage" than presence. |
| IW2_profileB | Only non-degenerate Importance-Weighted profile (rho=0.724 vs. its own siblings, which are rho=1.0 with each other). | A different, equally plausible subjective "suspiciousness" judgment produces a meaningfully different ranking. |
| HY2_profileB_linear | Single most independent function in the entire study relative to the baseline (rho=0.583, overlap 1/10). | Frequency credit + a cross-entity-weighted importance profile surfaces ensembles no other function favors as strongly. |
| HY3_profileA_log | Second most independent function relative to the baseline (rho=0.619, overlap 3/10); not redundant with HY2 either (rho=0.780, overlap 5/10) - a different damping mechanism. | Diminishing-returns frequency credit still diverges sharply from presence-only scoring. |
| NL2_harmonic | Representative of the Nonlinear family for methodological completeness, despite being numerically redundant with WS1_balanced in this dataset (rho=1.0) - see Section 8 caveat. | The "weakest-link" property may matter once CTD coverage is not already near-saturated. |

Selection criteria applied: correctness (all 7 passed every check in Section 4); meaningfully
different ranking behavior (6 of 7 have rho<=0.91 vs. the baseline; the 7th, NL2, is kept despite
current redundancy for family completeness, flagged explicitly); representation of all 5
methodological families (one function each from WeightedStateCtd and NonlinearStateCtd, two each
from MinKStateCtd and HybridFrequencyImportance, one from ImportanceWeighted); interpretability
(every selected formula has a one-line plain-language story); alignment with prioritizing
suspicious states (5 of 7 - MINK2/5, IW2, HY2/3 - are mechanisms that specifically reward *how*
state coverage was reached, not just raw presence); avoidance of redundancy (explicitly justified
per candidate above, using the >0.98-rho threshold established in Section 5 as "near-duplicate");
simple balanced baseline included (WS1_balanced).

## 7. Excluded Functions

- **WS2_state60, WS3_state70, WS4_state80**: rho=1.0 and Top-10 overlap 10/10 with WS1_balanced
  in this dataset - the different weights make no observable ranking difference here because CTD
  variance is too small to matter at any of these weightings. One representative (WS1) suffices.
- **WS5_ctd70**: rho=0.996 with WS1_balanced - technically outside the strict degenerate cluster
  but still functionally indistinguishable at this scale; not selected since it adds negligible
  information beyond WS1 and was included mainly as a contrast candidate, not a serious proposal.
- **IW1_profileA, IW3_profileC_moderate, IW4_profileD_strong**: rho=1.0 with each other
  (Top-10 overlap 10/10) - any one of the three hold-centric importance profiles is
  interchangeable with the other two in this dataset; IW2_profileB was kept instead because it is
  the only profile that actually diverges.
- **MINK3, MINK4**: the MIN-k family's two interior points. MINK3 overlaps substantially with
  MINK2 (rho=0.907) and with MINK4 (rho=0.967); MINK4 is itself a near-duplicate of MINK5
  (rho=0.988). Keeping both endpoints (MINK2, MINK5) already spans the family's observed range;
  the two interior points would add redundancy without a correspondingly new hypothesis.
- **HY1_profileA_linear, HY4_profileC_linear_statepriority**: near-duplicates of each other
  (rho=0.995, overlap 10/10) and strongly correlated with HY3 as well (rho=0.973, 0.961) - less
  independent than HY2/HY3, which were kept instead as the family's two most information-adding
  members.
- **NL1_geometric, NL3_quadratic**: both rho=1.0 with WS1_balanced and with NL2_harmonic in this
  dataset - mathematically distinct means, but numerically indistinguishable here because of CTD
  saturation (Section 5). NL2 was kept as the single family representative since its
  "weakest-link" property is the most conceptually distinct of the three means.

## 8. Limitations

- **No bug-detection ground truth was used anywhere in this pilot.** All "meaningfully different"
  / "redundant" claims above are about **rank agreement on this coverage dataset**, not about
  which function would catch more real or seeded bugs - that evaluation is explicitly the next,
  separate step (Section 9), owned by the PhD researcher's existing mutation-testing track.
- **Small ensemble/trace budget.** 40 traces, 150 ensembles of size 5. The task's own suggested
  scale (100-200 ensembles) was met, but the underlying trace pool is modest; a larger pool would
  likely reduce CTD's observed saturation and could change which functions are found redundant.
- **Dataset representativeness.** 4 independent `provengo sample` runs is a reasonable but not
  exhaustive sample of this model's behavior space; `provengo sample` has no seed control in this
  Provengo version, so this exact 40-trace pool cannot be regenerated bit-for-bit (documented in
  `REPRODUCIBILITY.md`), though the downstream ensemble sampling and scoring are exactly
  reproducible given the saved `dataset_pertrace.json`.
- **Subjective state-importance weights.** All four importance profiles (A-D) and every family's
  weight choices (0.5/0.5, 0.6/0.4, 0.7/0.3, 0.8/0.2, 0.3/0.7) are judgment calls documented as
  such in Section 3 - none were tuned against, or validated by, any bug-detection evidence.
- **Repeated State occurrences and "genuinely different scenarios."** `c_i(E)` counts how many of
  an ensemble's 5 *traces* independently reach feature `i` (deduplicated per trace by the
  production marker mechanism's `Ctrl.doMark`/`markStateFeatureOnce` design) - it does NOT know
  whether those traces reached the feature via genuinely different event sequences or via similar
  near-duplicate paths through the model. A high `c_i` could in principle reflect 5 traces that
  are superficially different (different random ids) but structurally very similar. This pilot
  does not attempt to measure structural trace diversity - only state/CTD coverage - so MIN-k and
  Hybrid-family scores should be read as "how many traces independently confirmed this feature,"
  not as "how many *distinct ways* this feature was reached."
- **CTD saturation specifically** (Section 5) is this pilot's single biggest driver of which
  functions turned out redundant; it is a property of the chosen dataset scale, not a general
  finding about CTD Parameter Coverage as a dimension.

## 9. Next Research Step

The 7 selected functions (Section 6) - `WS1_balanced`, `MINK2`, `MINK5`, `IW2_profileB`,
`HY2_profileB_linear`, `HY3_profileA_log`, `NL2_harmonic` - are candidates for the PhD
researcher's existing mutation-testing track (`mutation_pilot/`, `ranking_eval/`,
`phase12_diagnostics/` through `phase22_final_experiment/`) to evaluate against real mutants:
for each selected function, rank a candidate pool with it, select the top ensemble(s), and measure
mutant/defect-family detection the same way that track's existing `replay_driver.py`/oracle
machinery already does for its own frozen ranking methods. This pilot deliberately did not touch
that track's frozen feature set, trace pools, or mutants, so the selected functions can be dropped
into its existing evaluation harness as additional candidates without disturbing its prior,
already-reported results.

## 10. Reproducibility

See `REPRODUCIBILITY.md` for exact commands, the seed used (`mulberry32(42)` in
`build_ensembles.js`), and output paths. Summary: `node ranking_functions.test.js` -> 521/521
passed; `node ../ensemble-code.test.js` -> 9/9 passed (unmodified production regression);
`node ../ctd-parameter-coverage.test.js` -> 51/51 passed (unmodified production regression).
`git status`/`git diff` show no changes to `ensemble-code.js`, `lib_stories.js`, or any file
under the mutation-testing track from this work - every new file lives under
`library/provengo/meta-spec/tests/ranking_function_screening/` (code, CSVs, this report) plus the
gitignored `library/provengo/products/coverage-experiments/ranking_function_screening/` (raw
trace JSON). Nothing was staged, committed, or pushed.
