# Independent Validation Results

Frozen protocol: `FROZEN_INDEPENDENT_VALIDATION_PROTOCOL.md` / `data/frozen_config_p6.json`.
15 genuinely fresh pools (`data/pools_p6/`), independence verified against all 21 prior pools
(`data/independence_verification_p6.json`, 0 overlap). 30 new real SUT replays were required (of
30 total selections across 15 pools x 2 configs; 6 pools had the challenger select the identical
ensemble to A, meaning those still required 2 replays each here since master cache held nothing
for any `p6_pool_*` key -- these are genuinely fresh pools with zero pre-existing cache coverage).
No REPLAY_ERROR or ORACLE_ERROR occurred in this batch (all 30 replays completed cleanly).

## Headline result: challenger is non-inferior to A, and nominally slightly ahead

| | A (original five) | Challenger (M+U) |
|---|---|---|
| Mean distinct detected faults (n=15) | 3.667 | 3.733 |
| Wins (challenger > A) | -- | 3 |
| Ties | -- | 10 |
| Losses (challenger < A) | -- | 2 |
| Mean difference (challenger − A) | -- | **+0.067** |

**Non-inferiority margin**: 0.5 (pre-registered, see `FROZEN_INDEPENDENT_VALIDATION_PROTOCOL.md`).
One-sided 95% lower bound on the mean difference: **−0.185**, which is above −0.5.
**Non-inferiority is established** under this pre-registered criterion.

This is a materially different, and more informative, result than Phase 5's or this phase's own
development-pool finding (an exact 0W/11T/0L tie). On genuinely independent data, the challenger
is not a perfect pool-by-pool match to A -- it wins on 3 pools, loses on 2, ties on 10 -- but the
losses and wins balance out to a small net *positive* difference, not a negative one, and the
non-inferiority bound holds comfortably.

## The 5 pools where selection diverged into a real detection difference

| Pool | A detects | Challenger detects | Diff |
|---|---|---|---|
| `p6_pool_0` | C3,F1,F2,F5,F6 (5) | C3,F1,F2,**F4**,F5,F6 (6) | **+1 (challenger wins, gains F4)** |
| `p6_pool_5` | *(none, 0)* | **C3** (1) | **+1 (challenger wins, gains C3 from nothing)** |
| `p6_pool_7` | F1,F2,F5,**F6** (4) | F1,F2,F5 (3) | **−1 (challenger loses, drops F6)** |
| `p6_pool_11` | C3,F1,F5,F6 (4) | C3,F1,**F4**,F5,F6 (5) | **+1 (challenger wins, gains F4)** |
| `p6_pool_13` | C3,F1,**F4**,F5,F6 (5) | C3,F1,F5,F6 (4) | **−1 (challenger loses, drops F4)** |

10 pools tied exactly (including `p6_pool_1` where both detect only `F5`, and `p6_pool_5`'s
opposite number `p6_pool_6` where both detect only `C3`), and 4 more tied with the SAME detected
set via different ensembles (`p6_pool_2`, `p6_pool_9`, `p6_pool_10`, `p6_pool_12`).

**F4's applicability moves in both directions** (challenger gains it on `p6_pool_0`/`p6_pool_11`,
loses it on `p6_pool_13`) and **F6 is lost once** (`p6_pool_7`) while never gained -- there is no
single fault driving a one-directional pattern; this looks like genuine, roughly-balanced sampling
noise from the two configurations occasionally selecting different 5th/4th traces, not a
systematic weakness newly exposed by independent data.

## Honest statistical read

Wilcoxon signed-rank on the 5 non-zero paired differences: **p = 1.0** (not remotely significant
-- as expected, since the differences are evenly split, 3 positive vs 2 negative, essentially the
textbook null pattern). **This is not evidence that the challenger is *better*** than A (p=1.0
gives no basis for that claim) -- it is evidence consistent with the two being practically
equivalent on this fault set, which is exactly what the pre-registered non-inferiority criterion
(not the significance test) was designed to assess, and which it confirms.

See `STATISTICAL_ANALYSIS.md` for the full statistical write-up and `PER_FAULT_COMPARISON.md` for
the per-fault breakdown across development + independent data combined.
