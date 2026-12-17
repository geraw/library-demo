# Winner vs Runner-up — Independent Validation

`hy3ProfileALogRankingFunction` (winner, 50/50 weight) vs `hy2ProfileBLinearRankingFunction` (runner-up, 60/40 weight). Both Approach A, size 5, identical tie-break, identical 10 fresh pools, identical fault inventory.

| Pool | Winner | Runner-up | Diff | Same ensemble? |
|---|---|---|---|---|
| p4_pool_0 | 5 | 5 | 0 | yes |
| p4_pool_1 | 3 | 3 | 0 | yes |
| p4_pool_2 | 6 | 6 | 0 | yes |
| p4_pool_3 | 4 | 4 | 0 | yes |
| p4_pool_4 | 4 | 2 | **+2** | no |
| p4_pool_5 | 4 | 4 | 0 | no (different ensembles, same count) |
| p4_pool_6 | 4 | 4 | 0 | yes |
| p4_pool_7 | 3 | 3 | 0 | yes |
| p4_pool_8 | 5 | 4 | **+1** | no |
| p4_pool_9 | 5 | 6 | **-1** | no |

**Win/tie/loss: 2 / 7 / 1.** Mean diff +0.2, SD 0.79. Wilcoxon signed-rank on the 3 non-zero pairs: p=0.75 — **not significant; inconclusive at this sample size**, consistent with the brief's own prohibition on forcing outcome A.

Both functions select the literally identical ensemble on 6 of 10 pools despite having different weight splits (50/50 vs 60/40) and different mathematical profiles — on this fresh data they are frequently but not always selection-identical, unlike the `combinedCoverageFunctionV3`/`ws1Balanced`/`iw2ProfileB` trio which is identical on every pool tested across the whole campaign.

Pool 9 is the one genuine loss for the winner (4 vs 6) — runner-up's ensemble there additionally caught F3 and C3 that the winner's selection missed. This single pool is the entire source of the winner's "loss" column; removing it would make the comparison 2W/7T/0L. Not treated as grounds to disqualify the winner (one pool out of ten is not a pattern), but recorded honestly rather than omitted.

**Leave-one-fault-out check (from `data/statistical_analysis.json`):** removing any single fault from the comparison still leaves the winner with a non-negative mean difference (range 0.1–0.3) and more wins than losses in 8 of 9 single-fault-removed scenarios (F4-removed is the only 1W/1L tie). The winner's modest edge is not an artifact of any one fault.

**Conclusion: practically equivalent at this sample size (outcome B).** Prefer the winner only as a tie-break preference (it has zero losses to production/random while runner-up does not — see other reports), not because this comparison itself shows a proven difference.
