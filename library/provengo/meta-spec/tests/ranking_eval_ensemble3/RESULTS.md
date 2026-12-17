# Results — Ensemble-Size-3 Follow-Up Evaluation

72/72 real executions completed, 0 failures, 0 retries, 0 score mismatches (`VALIDATION_REPORT.md`).

## 1. Coverage: no longer uniformly saturated

| Function | state_mean | ctd_mean | ownScore_mean | ownScore_std |
|---|---|---|---|---|
| ws1BalancedRankingFunction | 100 | 100 | 100 | 0 |
| mink2RankingFunction | 100 | 100 | 100 | 0 |
| mink3RankingFunction | 100 | **97.4** | 95.38 | 1.81 |
| mink5RankingFunction | 100 | **97.4** | 76.72 | 1.81 |
| iw2ProfileBRankingFunction | 100 | 100 | 100 | 0 |
| hy2ProfileBLinearRankingFunction | 100 | **97.4** | 94.97 | 4.28 |
| hy3ProfileALogRankingFunction | 100 | 100 | 97.17 | 1.54 |
| combinedCoverageFunctionV3 | 100 | 100 | 100 | 0 |

State Coverage still always reaches 100% for every function (a 3-trace ensemble is still enough
to hit all 5 state features in these pools). **CTD Coverage no longer always reaches 100%** for
three functions (`mink3`, `mink5`, `hy2ProfileBLinear`) - this is new at ensemble size 3; it never
happened at size 5 (`COMPARISON_SIZE3_VS_SIZE5.md`). `ws1Balanced`/`iw2ProfileB`/
`combinedCoverageFunctionV3` still always reach the full 26/26 CTD units - their true exhaustive
optimum on every pool is still 100 (confirmed: `exhaustive/pool*_exhaustive_k3_summary.json`), so
the optimizer finding it isn't surprising, it's just that a 100%-covering 3-trace ensemble still
exists in these specific pools.

## 2. Score correlation

`score_correlation.csv`. The clean three-way split seen at ensemble size 5
(`ws1`/`iw2`/production as one "always 100" block) still shows up, but is no longer a trivial
"undefined/constant" relationship - at size 3 these three functions occasionally score *slightly*
below 100 when evaluated on ensembles *other* functions selected, giving enough real variance to
compute a genuine correlation: **r ≈ 1.0 among ws1/iw2/production** (they are still, for all
practical purposes, the same signal), and **r ≈ 0 to slightly negative (-0.05 to -0.10) between
that block and the MINK3/MINK5/HY2/HY3 block** - a real, newly-visible finding: these two groups
of functions are not just "different," they are **statistically unrelated to mildly opposed** in
what they reward. MINK2 sits firmly with the MINK3/5/HY2/3 block now (r=0.87-0.90), unlike at size
5 where it was the outlier with lower correlations to the others.

## 3. Cross-evaluation (8x8 regret matrix per pool)

`cross_evaluation.csv`, `cross_evaluation_matrices.json`. The single clearest finding of this
campaign, **consistent across all 3 independent pools**:

- When `mink3`, `mink5`, `hy2ProfileBLinear`, or `hy3ProfileALog` select their own optimal
  ensemble, that same ensemble imposes **~0% regret on every other function, including
  ws1/iw2/production** (pool 1 regret row for these 4 selectors: all zeros).
- When `ws1Balanced`, `iw2ProfileB`, or `combinedCoverageFunctionV3` select their own optimal
  (full-coverage) ensemble, that ensemble imposes **real, substantial regret on
  mink3/mink5/hy2ProfileBLinear** (pool 1: up to 11.5%/8.5%/17.0% regret respectively; pool 3: up
  to 17.4%/11.0%/19.8%).

In other words: **the "balance-seeking" formulas' optimal picks are also good by the
"coverage-only" formulas' standard, but not the other way around.** This is a one-directional
asymmetry, not a symmetric difference - and it is the kind of evidence that distinguishes a
*richer* objective (one that happens to subsume plain coverage on this data) from merely a
*different* one.

## 4. Measured per the task's explicit list

- **Per-feature multiplicity** (`coverage_breakdown.csv`): now meaningfully varies by function and
  pool - unlike at ensemble size 5 where 5 traces routinely hit every feature multiple times
  regardless of function, at size 3 some functions' selections hit certain features only once.
- **Per-CTD-unit coverage**: see §1 - 3 functions now leave CTD units uncovered on some pools.
- **Selected ensemble diversity / pairwise overlap** (`ensemble_overlap.csv`): real, substantial.
  Even the three functions that always tie at score=100
  (`ws1Balanced`/`iw2ProfileB`/`combinedCoverageFunctionV3`) select the *same* specific 3-trace
  ensemble only sometimes (Jaccard 0 to 1 across the 9 pool x rep combinations checked - see §6
  below) - **identical optimal score does not imply identical ensemble.**
- **Selection stability across repetitions** (`selection_stability.csv`): scores are still
  perfectly stable across all 3 reps for every pool x function cell (as at size 5), but *which
  specific ensemble* achieves that score is now a genuine mix - some cells pick the identical
  3-trace ensemble all 3 times (`nUniqueEnsembles=1`), others pick up to 3 different ensembles
  that all tie at the same score. This is the same score-deterministic/ensemble-stochastic pattern
  found at size 5, just with more visible variation in which case applies.

## 5. Ensemble size 3 vs. 5 (same 3 pools)

See `COMPARISON_SIZE3_VS_SIZE5.md` for the full table. Headline: State Coverage is unaffected
(100% either way); **CTD Coverage drops for exactly the three functions that showed real score
variance at size 5 too** (`mink3`/`mink5`/`hy2ProfileBLinear`), confirming size 3 does reveal
something size 5 could not.

## 6. Do functions with the same optimal score select the same ensemble?

Checked directly for `ws1Balanced`/`iw2ProfileB`/`combinedCoverageFunctionV3` (all three always
score exactly 100 on every pool): across the 9 pool x repetition combinations where all three
were run, pairwise Jaccard overlap of their selected trace indices was **1.0 (identical) in 2 of
9 cases, 0 (completely disjoint) in 4 of 9 cases, and 0.2-0.5 (partial) in the remaining 3** - see
the raw figures in `ensemble_overlap.csv`. **No, identical optimal score does not imply identical
ensemble choice**, confirmed directly rather than assumed.

## Scientific limitations (carried forward)

No bug-detection claim is made or implied anywhere above - everything here is about ranking
*preference*, not effectiveness at finding real defects (task integrity rule #7). n=9 samples per
function (3 pools x 3 reps); no significance testing performed.
