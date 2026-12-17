# Winner vs Production — Independent Validation

`hy3ProfileALogRankingFunction` (winner) vs `combinedCoverageFunctionV3` (production, unmodified). Both size 5, same 10 fresh pools, same fault inventory, same tie-break.

| Pool | Winner | Production | Diff |
|---|---|---|---|
| p4_pool_0 | 5 | 5 | 0 |
| p4_pool_1 | 3 | 2 | +1 |
| p4_pool_2 | 6 | 6 | 0 |
| p4_pool_3 | 4 | 2 | +2 |
| p4_pool_4 | 4 | 4 | 0 |
| p4_pool_5 | 4 | 4 | 0 |
| p4_pool_6 | 4 | 4 | 0 |
| p4_pool_7 | 3 | 3 | 0 |
| p4_pool_8 | 5 | 4 | +1 |
| p4_pool_9 | 5 | 4 | +1 |

**Win/tie/loss: 4 / 6 / 0.** Mean diff +0.5, SD 0.71. Wilcoxon signed-rank on the 4 non-zero pairs: p=0.125 — **not significant at alpha=0.05, but directionally consistent: zero losses across all 10 independent pools.**

This mirrors the Phase 2 development-set finding (`hy3ProfileALog` mean 3.83 vs production 3.33 on 6 pools, 3W/3T/0L) and, importantly, the **zero-losses pattern replicated on completely independent data** — the direction did not reverse on fresh pools, which is itself informative even though the magnitude isn't large enough to be statistically confirmed at n=10.

**Size-3 cross-check (separate experiment, pools 0–4 only, not combined with the size-5 result above):** winner mean 4.2 vs production mean 2.8 across the 5-pool subset — same direction, larger apparent gap, but on a smaller, non-independent-of-size-5 subset; see `ENSEMBLE_SIZE_SENSITIVITY.md`. Treat as corroborating, not as additional independent evidence at a different n.

**Conclusion:** the winner has a real, replicated, favorable directional edge over production that survived independent validation without reversing — but it is not yet statistically proven at this sample size. Label: SUPPORTED BY INDEPENDENT TREND, not CONFIRMED SIGNIFICANT.
