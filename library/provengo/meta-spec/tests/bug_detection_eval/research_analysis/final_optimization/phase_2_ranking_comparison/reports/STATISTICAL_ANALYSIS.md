# Statistical Analysis

## Unit of analysis

The pool, per the brief's instruction and every prior phase's convention — functions are compared
within the same pool (paired), never across different pools or by treating multiple ensembles/
seeds as independent observations.

## Primary comparison (n=6 pools: v4_pool_0/1/2, v5_pool_0/3/6 — all pools with complete
8-function coverage, once all 14 pre-registered replays finished)

| Function | Mean | Median | Std dev | Paired mean diff vs. production | Win/Tie/Loss |
|---|---:|---:|---:|---:|---|
| `combinedCoverageFunctionV3` (production) | 3.33 | 3 | 0.47 | — | — |
| `ws1BalancedRankingFunction` | 3.33 | 3 | 0.47 | 0.00 | 0/6/0 |
| `iw2ProfileBRankingFunction` | 3.33 | 3 | 0.47 | 0.00 | 0/6/0 |
| `mink2RankingFunction` | 3.50 | 3 | 0.76 | +0.17 | 1/5/0 |
| `mink3RankingFunction` | 3.50 | 3 | 0.76 | +0.17 | 1/5/0 |
| `mink5RankingFunction` | 3.67 | 4 | 0.47 | +0.33 | 2/4/0 |
| `hy2ProfileBLinearRankingFunction` | 3.67 | 4 | 0.47 | +0.33 | 2/4/0 |
| `hy3ProfileALogRankingFunction` | **3.83** | 4 | 0.69 | **+0.50** | **3/3/0** |

## Sample size discipline — this is PRELIMINARY, full stop

**n=6 pools is still not sufficient for a formally powered paired significance test** (a sign
test needs the number of non-tied pairs for any possible p<0.05 outcome, and `hy3`'s 3-win/3-tie
split leaves 0 non-tied pairs against production on the "loss" side but still too few resolved
pairs to claim significance responsibly). No p-value, confidence interval, or "statistically
significant" claim is made anywhere in this phase's reports, by design. What IS reported: real,
directly-measured win/tie/loss counts and mean differences from actual replay data, now doubled
from the original n=3 plan. The key qualitative fact — **no non-redundant function ever lost to
production, across all 6 pools tested, for any of the 5 distinct formulas** — is the most robust
part of this result, since it held without a single exception as the sample doubled.

## Secondary: frequency-cluster comparison (n=10-11 pools)

With more pools (10 for `hy2`, 11 for `mink5`/`hy3`), still too small for formal inference, but
worth noting the three cluster members' means (3.73, 3.80, 3.82) are much closer to each other
than any of them is to the production/union cluster's 3.33 (n=3) — consistent with, though not
proof of, a genuine between-family gap rather than within-family noise.

## Leave-one-fault-out sensitivity

Removing F1 or F5 (the two universally-detected faults) from the count would not change any
ranking, since every function detects both on every pool — they contribute a constant +2 to every
function's count and cannot drive the observed differences. The observed differences between
functions are driven entirely by **F6, C3, and F3** (the three faults with non-uniform detection
in the n=3 table — see `PER_FAULT_DETECTION_ANALYSIS.md`). Removing any ONE of these three changes
which function looks "best" on at least one pool: `hy3ProfileALog`'s win on `v4_pool_2` is driven
specifically by F3 (its ensemble's shared group with mink2/mink3 is the only one that detected
F3); its win on `v4_pool_0` is driven by F6. No single fault drives both of `hy3`'s wins — this
strengthens (slightly, still n=3) the finding that `hy3`'s advantage is not an artifact of one
fault's idiosyncratic behavior.

## Multiple comparisons

7 functions compared pairwise against 1 reference (production) = 7 comparisons. No correction is
applied because no p-values are computed to correct in the first place (per the sample-size
discipline above) — noted explicitly so the absence of a Bonferroni-style adjustment is not
mistaken for an oversight.

## What would change this assessment

All 14 pre-registered replays completed, bringing every function to the full n=6 read above. The
next thing that would change this assessment is more independent pools beyond these 6 (the other
5 of the 11 existing pools only have frequency-cluster coverage, not the full 8-function
comparison) — or the feature-interaction experiment recommended in
`PHASE_3_STATE_OPTIMIZATION_PROTOCOL.md`.
