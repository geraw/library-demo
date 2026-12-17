# Final Winner Validation — Phase 4

Frozen config: `data/frozen_config.json`, sha256 `e77ad5d47f002dd19ac624c1230d30d7f34cada9bbda3d51aae0b6c006261b0b` (label `revised_v2`, confirmed matching the file on disk at write-up time).

**Recovery note:** this phase's execution was interrupted once by an API connectivity error (ENOTFOUND), after the entire primary 10-pool × 4-method replay batch had already completed and been persisted to `data/primary_results.json` (`DONE: 34 unique replays, 6 reused, 2747.0s total` in `logs/orchestrate_primary.log`). Recovery confirmed all 10 pools' selection + replay data were genuinely on disk (not just reported in chat) before resuming; nothing from the primary comparison was re-run. Only the two secondary tracks (CTD-weight sensitivity, ensemble-size-3 sensitivity), the statistical analysis, and reports 3–12 were produced after recovery.

## Did the winning configuration generalize?

Yes, in direction — the winner (`hy3ProfileALogRankingFunction`, Approach A, 50/50 state/CTD, deterministic tie-break, size 5) never lost to production or random on any of the 10 fresh independent pools, and detected the most distinct faults on average (mean 4.3 vs runner-up 4.1, production 3.8, random 3.5). It is statistically indistinguishable from the runner-up (2 wins / 7 ties / 1 loss, p=0.75) and its edge over production/random, while directionally consistent (0 losses in both cases), does **not** reach significance at n=10 (winner vs production p=0.125; winner vs random p=0.0625).

**Outcome per the brief's own taxonomy (section 12): closest to B (winner and runner-up practically equivalent), with a consistent-but-not-significant favorable trend over production and random.** This is not outcome A — do not claim the winner "consistently outperforms" anything with statistical backing at this sample size.

## Pools completed

All 10 pre-registered pools (`p4_pool_0` .. `p4_pool_9`), independent seeds, 10 traces each, none overlapping the 11 development pools from Phases 4/5 of the ranking-framework track (see `INDEPENDENT_POOL_GENERATION.md` for hashes/seeds).

## Summary table (primary metric: distinct faults detected, out of the 9-fault applicable set — C1 excluded, see `PER_FAULT_FINAL_RESULTS.md`)

| Pool | Winner | Runner-up | Production | Random |
|---|---|---|---|---|
| p4_pool_0 | 5 | 5 | 5 | 5 |
| p4_pool_1 | 3 | 3 | 2 | 3 |
| p4_pool_2 | 6 | 6 | 6 | 2 |
| p4_pool_3 | 4 | 4 | 2 | 4 |
| p4_pool_4 | 4 | 2 | 4 | 4 |
| p4_pool_5 | 4 | 4 | 4 | 4 |
| p4_pool_6 | 4 | 4 | 4 | 3 |
| p4_pool_7 | 3 | 3 | 3 | 2 |
| p4_pool_8 | 5 | 4 | 4 | 4 |
| p4_pool_9 | 5 | 6 | 4 | 4 |
| **mean** | **4.3** | **4.1** | **3.8** | **3.5** |

Full per-pool detected-fault sets, selection indices, and exact scores are in `data/primary_results.json`.

## Is the winner ready to be recommended as the final configuration?

Conditionally yes, as the default choice going forward, but not as a proven-superior result:
- It never underperformed either reference on independent data (0 losses vs production, 0 losses vs random).
- Its edge is small and not statistically significant at n=10 — a larger confirmatory sample would be needed to upgrade this from PRELIMINARY/SUPPORTED-BY-DEVELOPMENT-AND-INDEPENDENT-TREND to CONFIRMED.
- It is mathematically distinct from production (not the `ws1Balanced`/`iw2ProfileB` redundancy problem), so adopting it is a real, non-trivial change, not bookkeeping.
- Requires zero code change — already present, unmodified, in `ensemble-code.js`.

See `FINAL_RESEARCH_CONCLUSIONS.md` for the full recommendation and `STATISTICAL_VALIDATION.md` for the complete statistical detail.
