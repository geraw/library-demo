# Feature Interaction Analysis

Per the brief's section 8: for each pair of features, individual marginal contribution, joint
contribution, redundancy/complementarity, correlation, and effect on score discrimination vs.
selected ensembles. Shapley-style contribution estimates across the 32 subsets, computed per the
brief's own explicit requirement to distinguish mathematical score contribution from fault-detection
contribution.

## Shapley values over the SCORE characteristic function (mean score across 11 pools)

Standard Shapley formula, `v(S)` = mean `hy3ProfileALogRankingFunction` score (frozen 0.5/0.5
weighting) across the 11 development pools for the state-feature subset `S`, computed exactly from
all 32 subset means (`data/subset32_summary.json`) -- not sampled/approximated, since n=5 features
makes the full 2^5 enumeration cheap.

| Feature | Shapley value (score contribution) |
|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | **11.51** (highest) |
| `LOAN_AND_HOLD_SAME_PAIR` | 11.23 |
| `LOAN_BLOCKED` | 10.58 |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 8.73 |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | **3.96** (lowest) |

Efficiency property verified: sum of Shapley values = 46.013 = `v(full) - v(empty)` exactly
(`data/shapley_score_level.json`).

## The central finding: score-level Shapley is (almost) inverted relative to selection-level impact

| Feature | Shapley (score) rank | Selection-impact rank (from `FEATURE_REDUNDANCY_ANALYSIS.md`) |
|---|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 1st (highest score contribution) | **5th (0/11, never changes selection)** |
| `LOAN_AND_HOLD_SAME_PAIR` | 2nd | 4th (2/11) |
| `LOAN_BLOCKED` | 3rd | 4th-tied (1/11) |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 4th | 2nd (6/11) |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | **5th (lowest score contribution)** | **1st (7/11, most selection-impactful)** |

This is not a contradiction -- it is exactly what the brief's section 8 asks this analysis to
surface: **a feature's Shapley contribution to the raw score and its contribution to which
ensemble actually gets selected are different, sometimes opposite, quantities.**
`BOOK_LOANED_WITH_ACTIVE_HOLD` contributes a large, nearly-constant amount to every candidate
ensemble's score (because it is almost always fully satisfiable), which Shapley correctly credits
as a large *average marginal addition to the score value* -- but because that addition is close to
constant across competing candidates, it does not help the optimizer tell a better ensemble from a
worse one. `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` contributes a small amount to the score on average
(because it often *isn't* fully satisfiable) -- but that variability is precisely what makes it
useful for discriminating between candidates. A feature can be large-and-useless or
small-and-essential; raw-score Shapley alone would mislead in either direction if used as the sole
evidence for retention. (RQ3 in the brief asks exactly this question -- "does removing a feature
improve discrimination" -- and the answer here is nuanced: removing the *saturated* features does
not meaningfully change discrimination because they were never contributing to it; removing the
*live* features would reduce discrimination substantially, consistent with their high
selection-impact.)

## Pairwise joint vs. individual contribution (from the 32-subset score table)

| Pair | v({i}) | v({j}) | v({i,j}) | v({i})+v({j}) | super/sub-additive? |
|---|---|---|---|---|---|
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (M) + `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (U) | 88.48 | 95.36 | 89.93 | 183.85 | strongly **sub-additive** (joint << sum) |
| `LOAN_BLOCKED` (L) + `BOOK_LOANED_WITH_ACTIVE_HOLD` (B) | 100.0 | 100.0 | 100.0 | 200.0 | sub-additive (both already saturate alone) |

The M+U pair's strong sub-additivity (joint score 89.93 vs. a naive sum of 183.85) simply reflects
that scores are normalized/averaged, not summed, in the real formula -- it is not evidence of
redundancy between M and U specifically, it is a property of every pair here given the formula's
bounded [0,100] range. The Shapley computation above already correctly accounts for this
(Shapley values are *marginal contributions*, not raw pairwise sums), which is why Shapley rather
than a naive pairwise-sum comparison is the right tool here, per the brief's own request for
"Shapley-style contribution estimates."

## Fault-detection-level interaction: not independently computable from this experiment alone

The brief distinguishes "mathematical contribution to the Ranking score from contribution to actual
fault detection" and asks for Shapley-style estimates "where evaluated." A full fault-detection-level
Shapley decomposition would require replaying all 32 subsets against the real SUTs (32 x 11 = 352
real replays) -- explicitly out of scope for this ablation's budget (the brief's section 7 instructs
spending replay budget only on the baseline, the 5 LOO configs, and a small number of "strongest
distinct subsets," not an exhaustive fault-level sweep). The actual fault-detection comparison for
the baseline, the 5 LOO configs, and the two selected distinct subsets (`M+U` alone and the
3-saturated-feature complement) is in `PER_FAULT_ABLATION_RESULTS.md`; a true fault-level Shapley
decomposition is listed as unresolved/future work in `FINAL_STATE_FEATURE_RECOMMENDATION.md`.
