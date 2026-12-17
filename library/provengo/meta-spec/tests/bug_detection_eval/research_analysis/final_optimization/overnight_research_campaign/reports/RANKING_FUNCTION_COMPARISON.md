# Ranking Function Comparison (Part 5), on fresh B2/B3-opportunity-seeded pools

## Status: COMPLETE — all 12 pools, all 8 functions, real replay
The background replay driver (`scripts/run_ranking_comparison.py`) ran to completion across all 12
pools during this session (actively monitored throughout, not left unsupervised — see
`INTEGRITY_AND_REGRESSION_REPORT.md`). 96 (pool, function) records total; 35 distinct (pool,
ensemble) replays after deduplication. This supersedes an earlier interim version of this report
written while only 2-4 pools had resolved — that version contained a claim (see "Correction"
below) that complete data has since shown to be wrong.

## Method
8 ranking functions each performed real exhaustive size-5 selection (C(10,5)=252 combinations,
exact deterministic tie-break) on each pool, using the unmodified `ensemble-code.js` functions
directly (`select_all_functions.js`, vm-sandboxed). Identical selections were deduplicated by
sorted-index-tuple before spending replay budget — each distinct ensemble was evaluated exactly
once against the real 14-fault pipeline.

## Per-function mean detected faults across all 12 pools
| Function | Mean | Per-pool counts (pool 0-11) |
|---|---|---|
| `mink3RankingFunction` | 4.167 | 4,6,2,1,3,5,3,5,6,6,6,3 |
| `mink2RankingFunction` | 4.083 | 4,5,2,1,3,5,3,5,6,6,6,3 |
| `hy3ProfileALogRankingFunction` | 4.000 | 4,6,2,1,3,5,3,5,5,5,6,3 |
| `hy2ProfileBLinearRankingFunction` | 4.000 | 4,6,2,1,3,5,3,5,5,5,6,3 |
| `mink5RankingFunction` | 4.000 | 4,6,2,1,3,5,3,5,5,5,6,3 |
| `combinedCoverageFunctionV3` (Production) | 3.833 | 4,5,2,1,4,5,1,4,6,5,6,3 |
| `ws1BalancedRankingFunction` | 3.833 | (identical to Production — confirmed mathematically identical on every pool) |
| `iw2ProfileBRankingFunction` | 3.833 | (identical to Production on every pool tested here) |

`mink3`, `mink2`, `hy3ProfileALog`, `hy2ProfileBLinear`, and `mink5` all beat Production's mean
(3.833) by a small margin; `mink3` is numerically highest (4.167). None of this is claimed as
statistically significant — see `STATISTICAL_ANALYSIS.md`.

## `hy3ProfileALog` vs. Production, paired per pool (the frozen candidate vs. the historical default)
| Pool | hy3ProfileALog | Production | Outcome |
|---|---|---|---|
| 0 | 4 | 4 | Tie |
| 1 | 6 | 5 | **Win** |
| 2 | 2 | 2 | Tie |
| 3 | 1 | 1 | Tie |
| 4 | 3 | 4 | **Loss** |
| 5 | 5 | 5 | Tie |
| 6 | 3 | 1 | **Win** |
| 7 | 5 | 4 | **Win** |
| 8 | 5 | 6 | **Loss** |
| 9 | 5 | 5 | Tie |
| 10 | 6 | 6 | Tie |
| 11 | 3 | 3 | Tie |

**3W / 7T / 2L.** A real, complete-sample result — not statistically significant (a sign test on
3 wins vs. 2 losses, n=5 non-ties, is nowhere near significant), but a genuine, slight numerical
edge for `hy3ProfileALog` that is NOT explained only by rare-fault capture (see below — the wins
and losses are a mix of common and rare faults).

## Rare-fault (B2/B3) capture — corrected from an earlier overclaim
**Correction:** an interim version of this report, written while only partial data was in,
stated "`hy3ProfileALog` has not yet been the group that uniquely catches a seeded rare fault in
any pool." **With the complete 12-pool data, this is false and is retracted.** `hy3ProfileALog`'s
own group DID catch B2 in pools 2, 9, and 10. The complete, accurate picture:

- **B2** had a real detection opportunity (seeded trace present AND selected into at least one
  evaluated ensemble) in pools 1, 2, 8, 9, 10 (5 pools). `hy3ProfileALog` caught it in **3 of 5**
  (pools 2, 9, 10); missed it in 2 of 5 (pools 1, 8).
- **B3** had a real detection opportunity in pools 4 and 9 (2 pools). `hy3ProfileALog` caught it in
  **0 of 2** — missed both times, every time anyone else's group caught it too (pool_4: only the
  Production-cluster group caught B3; pool_9: only the Production/mink2/mink3-cluster group did).

**The accurate, narrower finding that survives this correction:** across all 8 functions tested,
`hy3ProfileALog` (along with `mink2`, `mink3`, `mink5`, `hy2ProfileBLinear`) never once caught B3 in
either of the 2 pools where it was caught by anyone — only the `combinedCoverageFunctionV3`/
`ws1Balanced`/`iw2ProfileB` cluster (known to be selection-identical to each other) caught B3, both
times. For B2, `hy3ProfileALog` is only moderately weaker than the Production cluster (3/5 vs. what
would need to be checked per-function, not claimed as a clean story). This is still real and still
worth a follow-up, but it is a much narrower, more precise claim than the discarded one — exactly
the kind of self-correction this campaign's own discipline is meant to produce once a complete
sample replaces a partial one.

## Honest limitations
- n=12 pools, 1 pool each — a real, complete, but still modest sample. The 3W/7T/2L hy3-vs-
  Production result and the B2/B3 capture-rate figures above are the actual data, not projections,
  but no significance test is attempted (see `STATISTICAL_ANALYSIS.md`).
- B2/B3 "opportunity" counts here measure realized opportunities (seeded trace present AND
  selected into an evaluated ensemble), not raw presence in the pool — a stricter, more meaningful
  bar than counting every pool with a seeded trace regardless of whether anything selected it.
