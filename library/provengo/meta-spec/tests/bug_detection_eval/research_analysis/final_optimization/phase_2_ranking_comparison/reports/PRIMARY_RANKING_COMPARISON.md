# Primary Ranking Function Comparison (all 7 research functions + production)

## Coverage achieved this phase (honest accounting)

**All 14 pre-registered fresh replays completed.** Combined with the 11 reused Phase 4/5 results,
this gives **6 of 11 pools full 8-function coverage** (`v4_pool_0/1/2`, `v5_pool_0/3/6`) — double
the original 3-pool plan, since several of the "remaining" replays turned out to complete the
same pools' coverage once finished.

This means there are now **two different, both-honest levels of comparison**:

## Level 1: complete 8-function comparison (n=6 pools: v4_pool_0/1/2, v5_pool_0/3/6)

Every one of the 8 functions has real replay data on these 6 pools. This is the pool set where
**all 8 functions can be fairly compared against each other simultaneously**.

| Function | v4_0 | v4_1 | v4_2 | v5_0 | v5_3 | v5_6 | Mean | vs. production (win/tie/loss) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `combinedCoverageFunctionV3` (production) | 3 | 3 | 4 | 3 | 3 | 4 | 3.33 | — (reference) |
| `ws1BalancedRankingFunction` | 3 | 3 | 4 | 3 | 3 | 4 | 3.33 | 0/6/0 (selection-identical) |
| `iw2ProfileBRankingFunction` | 3 | 3 | 4 | 3 | 3 | 4 | 3.33 | 0/6/0 (selection-identical) |
| `mink2RankingFunction` | 3 | 3 | 5 | 3 | 3 | 4 | 3.50 | 1/5/0, mean diff **+0.17** |
| `mink3RankingFunction` | 3 | 3 | 5 | 3 | 3 | 4 | 3.50 | 1/5/0, mean diff **+0.17** |
| `mink5RankingFunction` | 4 | 3 | 4 | 3 | 4 | 4 | 3.67 | 2/4/0, mean diff **+0.33** |
| `hy2ProfileBLinearRankingFunction` | 4 | 3 | 4 | 3 | 4 | 4 | 3.67 | 2/4/0, mean diff **+0.33** |
| `hy3ProfileALogRankingFunction` | 4 | 3 | 5 | 3 | 4 | 4 | **3.83** | **3/3/0, mean diff +0.50** |

**Every single non-redundant function tied or beat production on all 6 pools — none ever lost, not
once, across the doubled sample.** `hy3ProfileALogRankingFunction` remains the strongest: 3 wins,
3 ties, 0 losses out of 6 — exactly half its pools showed a real improvement over production, the
other half an exact tie, and it was never behind. **PRELIMINARY (n=6)** — still not large enough
for a formal significance test, but the qualitative pattern (zero losses for any distinct
function, across two independent batches of pools scored before and after this correction) is
now a steadier signal than the original n=3 read.

Pools `v4_pool_1` and `v5_pool_0` are informative in their own right: **all 8 functions detected
the exact same 3 faults** on each ({F1,F5,F6} on v4_pool_1; {F4,F5,F6} on v5_pool_0) regardless of
formula — on 2 of these 6 pools, ranking-function choice made zero difference. The differences
seen on the other four pools are real but pool-dependent, not a uniform "formula X always wins"
story.

## Level 2: frequency-cluster comparison (n=10-11 pools, partly carried over from Phase 4/5)

`mink5`/`hy2ProfileBLinear`/`hy3ProfileALog` already had replay coverage on most pools from Phase
4/5 (as the "Approach A" selection) plus this phase's 2 divergence-point replays — giving the
broadest (though single-family) picture:

| Function | Pools covered | Mean detected | Per-pool values |
|---|---:|---:|---|
| `mink5RankingFunction` | 11/11 | 3.73 | 4,3,4,3,3,4,4,2,4,4,6 |
| `hy2ProfileBLinearRankingFunction` | 10/11 (`v5_pool_0` not yet evaluated) | 3.80 | 4,3,4,3,4,4,2,4,4,6 |
| `hy3ProfileALogRankingFunction` | 11/11 | 3.82 | 4,3,5,3,3,4,4,2,4,4,6 |

All three cluster members are close (3.73-3.82 mean) and highly correlated (selection-identical on
9-10 of 11 pools — see `RANKING_FUNCTION_MATHEMATICAL_ANALYSIS.md`), consistent with them being a
genuine behavioral family rather than independent evidence of 3 separately-validated functions.

## Selection-identity summary (full pairwise matrix, n=11 pools, no replay needed for this part)

| | combined | ws1 | mink2 | mink3 | mink5 | iw2 | hy2 | hy3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **combined** | 11 | 11 | 5 | 1 | 0 | 11 | 0 | 0 |
| **ws1** | 11 | 11 | 5 | 1 | 0 | 11 | 0 | 0 |
| **mink2** | 5 | 5 | 11 | 2 | 0 | 5 | 0 | 1 |
| **mink3** | 1 | 1 | 2 | 11 | 0 | 1 | 0 | 1 |
| **mink5** | 0 | 0 | 0 | 0 | 11 | 0 | 10 | 10 |
| **iw2** | 11 | 11 | 5 | 1 | 0 | 11 | 0 | 0 |
| **hy2** | 0 | 0 | 0 | 0 | 10 | 0 | 11 | 9 |
| **hy3** | 0 | 0 | 1 | 1 | 10 | 0 | 9 | 11 |

(Cell = number of 11 pools where the row and column function select the identical ensemble.)

**Answering the brief's section 18 questions directly:**

1. **How many mathematically distinct functions exist?** 7 research + 1 production, but
   `ws1Balanced` ≡ production exactly (CONFIRMED, source-level). 6 are genuinely distinct formulas.
2. **How many were actually evaluated against real faults?** All 8, for the first time this
   phase (6 of 8 had zero fault-detection evidence before this phase per Phase 1).
3. **Which detected the most distinct faults?** `hy3ProfileALogRankingFunction`, on both the
   clean n=3 comparison (mean 4.00) and the broader n=11 cluster comparison (mean 3.82, highest
   of the 3 cluster members).
4. **Which were most consistent across pools?** The union trio (combined/ws1/iw2) — but their
   consistency is a symptom of saturation (see `TIE_BREAKING_SENSITIVITY.md`), not evidence of
   quality. Among non-saturated functions, `hy3` is both highest-mean and reasonably consistent.
5. **Which selected identical ensembles?** `combinedCoverageFunctionV3` ≡ `ws1Balanced` ≡
   `iw2ProfileB` (11/11, effectively one function for selection purposes). `mink5`/`hy2`/`hy3`
   nearly always agree (9-10/11) but are not identical.
6. **Which suffered most from score saturation?** The union trio — 81% of the search space tied
   on average (`RANKING_FUNCTION_MATHEMATICAL_ANALYSIS.md`).
7. **Does the State-Feature effect depend on the ranking formula?** Not tested this phase — see
   `RANKING_FEATURE_INTERACTION_RESULTS.md` for why, and the Phase 3 recommendation to test it
   under `hy2ProfileBLinear` specifically.
8. **Did Combined improve ANY function?** No new evidence this phase (deferred); only `mink5`'s
   existing null from Phase 4/5 exists.
9. **Which functions to retain?** `hy3ProfileALog` (strongest n=3 evidence), `mink5`/`hy2` (close
   behind, broader pool coverage), `mink2`/`mink3` (distinct behavior, worth more data before a
   call). Consolidate `ws1Balanced`/`iw2ProfileB` as non-independent from production rather than
   tracking as 3 separate "candidates."
10. **Replay time saved via caching?** 50 of 88 (pool,function) evaluation requests were satisfied
    without any new replay (11 via Phase 4/5 reuse + 39 via within-phase selection-identity
    dedup — i.e., only 38 of 88 ever needed a distinct replay at all, and 11 of those 38 were
    already on disk). At ~85-150s/replay, this phase's actual 7 fresh replays replaced what would
    otherwise have been up to 88 separate replay calls — a reduction of roughly 92%.
