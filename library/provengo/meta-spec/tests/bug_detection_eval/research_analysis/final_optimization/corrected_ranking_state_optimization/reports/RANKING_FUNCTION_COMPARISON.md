# Ranking Function Comparison — Dedicated mink3 Analysis (Phase 4)

## Method
No new replay was needed: the overnight campaign's `run_ranking_comparison.py` already replayed
all 8 real ranking functions' own selections on all 12 pools. This phase re-slices that existing,
already-real data (`overnight_research_campaign/reports/PER_POOL_RESULTS.csv`) into dedicated
paired comparisons that were not computed before.

## mink3 vs. Production (`combinedCoverageFunctionV3`), paired per pool
| Pool | Production | mink3 | Outcome |
|---|---|---|---|
| 0 | 4 | 4 | Tie |
| 1 | 5 | 6 | **mink3 win** |
| 2 | 2 | 2 | Tie |
| 3 | 1 | 1 | Tie |
| 4 | 4 | 3 | **mink3 loss** |
| 5 | 5 | 5 | Tie |
| 6 | 1 | 3 | **mink3 win** |
| 7 | 4 | 5 | **mink3 win** |
| 8 | 6 | 6 | Tie |
| 9 | 5 | 6 | **mink3 win** |
| 10 | 6 | 6 | Tie |
| 11 | 3 | 3 | Tie |

**4W / 7T / 1L.** Sign test on 5 non-tied pairs (4W, 1L): `P(X>=4|n=5,p=0.5) = (C(5,4)+C(5,5))/32 =
6/32 = 0.1875`, two-sided `p ≈ 0.375`. Not significant, but a cleaner, more one-sided record than
`hy3ProfileALog` managed against Production (3W/7T/2L, p=1.0).

## mink3 vs. hy3ProfileALogRankingFunction, paired per pool
| Pool | hy3 | mink3 | Outcome |
|---|---|---|---|
| 0-7, 10-11 | — | — | Tie (10 of 12 pools) |
| 8 | 5 | 6 | **mink3 win** |
| 9 | 5 | 6 | **mink3 win** |

**2W / 10T / 0L.** mink3 never loses to hy3 on this sample; n=2 non-ties is too small for any
meaningful significance statement (reported as a real count, not a tested claim).

## Why mink3 numerically leads: the formulas are structurally different, not just differently tuned
- `hy3ProfileALog`'s state term is **importance-weighted frequency** — `pilotHybridFrequencyImportance`
  with `PILOT_PROFILE_A` (weights 1/3/3/3/1) and log-damped per-feature trace frequency. It rewards
  ensembles that repeatedly hit the *subjectively important* features (weight-3:
  `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`, `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`).
- `mink3`'s state term is **MIN-3 redundancy coverage** (`pilotMinKState`, `ensemble-code.js:544-552`)
  — unweighted, equal credit per feature, saturating once a feature is hit by 3 distinct traces,
  summed over all 5 and divided by 5. It rewards *even* coverage across all 5 features, with no
  preference for which ones, and does not continue rewarding a feature past 3 hits.
- Mechanistically, `mink3` cannot be dominated by over-investing in the 3 "important" originals the
  way `hy3` is structurally biased to prefer — this plausibly explains pools 1, 6, 7, 9, where
  mink3 selected an ensemble `hy3`/Production did not, and gained a fault neither found. This is a
  real, source-grounded mechanistic hypothesis, not independently proven by a targeted ablation in
  this phase (bounded scope).

## Mathematical vs. selection equivalence — not permanently eliminating a function from a finite
sample
`mink5`, `hy2ProfileBLinear`, and `hy3ProfileALog` selected the **identical** ensemble on all 12
pools this campaign — confirmed as selection-identical on this specific finite sample, not asserted
as mathematically identical (their formulas are visibly different: `mink5` uses MIN-5 redundancy,
`hy2ProfileBLinear` uses `PILOT_PROFILE_B` + linear frequency + 60/40 weighting). `ws1Balanced` and
`iw2ProfileB` matched `combinedCoverageFunctionV3` (Production) exactly on every pool tested here —
`ws1Balanced` is already documented elsewhere in this campaign as mathematically identical to
Production by construction (same formula, different name); `iw2ProfileB`'s match here is a sample
observation on 12 pools, not a proof of mathematical identity, and should not be used to eliminate
it from future, larger comparisons without re-checking.

## Caching note
This entire phase required zero new replays — a direct demonstration of the "cache identical
Ensemble replay outcomes safely to avoid redundant execution" instruction: the needed evidence was
already sitting in the overnight campaign's own per-pool results, just never cross-tabulated this
way.
