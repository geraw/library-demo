# Ranking Function Shortlist for Next Optimization Stage

## Shortlist: 3 functions, not an artificial single winner

Per the brief's explicit instruction not to force a winner when functions are effectively tied,
and given the genuine behavioral clustering found this phase (`RANKING_FUNCTION_MATHEMATICAL_ANALYSIS.md`,
`PRIMARY_RANKING_COMPARISON.md`):

### 1. `hy3ProfileALogRankingFunction` — strongest current evidence

- Real fault detection: mean 3.83 on the final n=6 complete comparison (highest of all 8), 3
  wins/3 ties/0 losses vs. production, never worse on any of the 6 tested pools.
- Mathematically distinct mechanism (log-damped frequency, Profile-A weighted) from both the
  union family and from `mink5`.
- Robustness-pilot precedent: documented (independently, before this research program) as one of
  the two most robustly independent candidates across sizes 3-5 and 4 separate pools.
- **Recommend: primary candidate for Phase 3's feature-interaction test and any future
  formula refinement.**

### 2. `mink5RankingFunction` / `hy2ProfileBLinearRankingFunction` — close behind, broader coverage

- Mean 3.67 (n=6) / 3.73-3.80 (broader single-family n=10-11), 2 wins/4 ties/0 losses vs.
  production on the clean comparison.
- `mink5` has the most total pool coverage (11/11) of any function this program has evaluated.
- Retain both — they are not identical to `hy3` (9-10/11 selection agreement, not 11/11) and
  represent two different damping mechanisms (hard MIN-k cap vs. continuous log damping) worth
  keeping as alternatives rather than collapsing prematurely.

### 3. `mink2RankingFunction` / `mink3RankingFunction` — distinct behavior, least data

- Mean 3.50 (n=6), 1 win/5 ties/0 losses vs. production.
- Occupy a genuinely different position in the saturation spectrum (14.9%-45.0% tied vs. the
  union family's 81% or the frequency cluster's <1%) — worth more replay data before a stronger
  claim, not yet eliminable.

## Not shortlisted (not eliminated, just not advanced)

- **`combinedCoverageFunctionV3` (production) / `ws1BalancedRankingFunction`**: mathematically
  identical to each other; this phase's real data shows they never beat any other function and
  were beaten (tied-or-worse) by every other function tested. Recommend **keep production as the
  deployed baseline for compatibility reasons, but stop treating `ws1Balanced` as an independent
  second data point** — it is the same formula.
- **`iw2ProfileBRankingFunction`**: selection-identical to production on 11/11 pools tested (not
  merely similar). This phase's real replay data for it is therefore, by construction, identical
  to production's — it contributes no new fault-detection information. Consistent with the
  original robustness pilot's own finding that `iw2ProfileB`'s independence from the baseline "did
  NOT replicate within single independent subsets." **Recommend: deprioritize for further
  fault-detection experiments** (it will keep returning the same answer as production); it may
  still be worth keeping in the inventory as a documented example of why mathematical
  distinctness doesn't guarantee empirical distinctness.

## Mathematical properties worth preserving in future formula design

1. Redundancy-aware or continuous-frequency state terms (not pure binary presence) — this is the
   single property most responsible for breaking the saturation problem that makes
   production/`ws1Balanced`/`iw2ProfileB` empirically redundant with each other.
2. A log or capped-linear damping function over per-feature trace frequency, rather than an
   unbounded linear count — `hy3`'s log damping edged out `hy2`'s linear damping and `mink5`'s hard
   cap in this phase's n=3 data, though the margin is small and PRELIMINARY.
3. Whatever the importance-profile weighting contributes, it is secondary to the state-term
   mechanism — `iw2ProfileB` proves a subjective weighting on top of a saturating presence term
   doesn't rescue it from redundancy with the unweighted baseline.

## Confidence labels

All fault-detection rankings above: **PRELIMINARY** (n=3 complete comparison, n=10-11 for the
single-family broader comparison). Mathematical equivalence/distinctness claims: **CONFIRMED**
(source-derived). Selection-identity percentages: **CONFIRMED** (exhaustive enumeration, not
sampled).
