# Ensemble Size 3 vs. Size 5 — Same Three Pools

Source: `scripts/compare_size3_vs_size5.js`, reading
`../ranking_eval_post_fuzzing/run_results.csv` **read-only** (via the proper CSV parser, never
modified) alongside this campaign's own `raw_results/`. Full numbers: `comparison_size3_vs_size5.csv`.

| Function | size5 state/ctd/own(mean±std) | size3 state/ctd/own(mean±std) | CTD drop | own-score std change |
|---|---|---|---|---|
| ws1BalancedRankingFunction | 100 / 100 / 100±0 | 100 / 100 / 100±0 | 0 | 0 |
| mink2RankingFunction | 100 / 100 / 100±0 | 100 / 100 / 100±0 | 0 | 0 |
| mink3RankingFunction | 100 / 100 / 98.89±1.57 | 100 / **97.4** / 95.38±1.81 | **2.56** | +0.24 |
| mink5RankingFunction | 100 / 100 / 90.67±2.49 | 100 / **97.4** / 76.72±1.81 | **2.56** | -0.68 |
| iw2ProfileBRankingFunction | 100 / 100 / 100±0 | 100 / 100 / 100±0 | 0 | 0 |
| hy2ProfileBLinearRankingFunction | 100 / 100 / 88.40±5.99 | 100 / **97.4** / 94.97±4.28 | **2.56** | -1.71 |
| hy3ProfileALogRankingFunction | 100 / 100 / 95.32±1.65 | 100 / 100 / 97.17±1.54 | 0 | -0.11 |
| combinedCoverageFunctionV3 | 100 / 100 / 100±0 | 100 / 100 / 100±0 | 0 | 0 |

## Does ensemble size 3 reveal differences hidden at size 5?

**Yes, but only for CTD Coverage, and only for 3 of the 8 functions.** State Coverage is
unaffected (100% either way - a 3-trace ensemble is still enough to hit all 5 state features on
these specific pools). CTD Coverage, which was 100% for literally every function at size 5, now
drops to 97.4% for `mink3`, `mink5`, and `hy2ProfileBLinear` at size 3 - these are exactly the
three functions whose *own-score* already showed the most spread at size 5
(`EXPERIMENT_RESULTS.md` in the size-5 campaign), so this is a consistent, not a contradictory,
signal: the functions that were already less "coverage-maximalist" at size 5 are the ones whose
selections now visibly sacrifice some CTD coverage at size 3 in exchange for whatever else they
reward (balance/repetition - see `CROSS_EVALUATION.md`).

`ws1Balanced`/`iw2ProfileB`/`hy3ProfileALog`/`combinedCoverageFunctionV3` still reach full CTD
coverage at size 3 - for these 4, the true exhaustive optimum on all 3 pools is still 100
(confirmed in `exhaustive/pool*_exhaustive_k3_summary.json`), so a 100%-covering 3-trace ensemble
simply still exists in these pools; size 3 was not yet hard enough to force even this specific
*subset* of functions below full coverage. This mirrors the harder-experiment-design pilot's
finding that saturation at k=3 drops to roughly half of all possible ensembles (43-76%), not to
zero - some functions' optima land inside that remaining majority, some (now) land outside it.

Own-score standard deviation **increased slightly for mink3** (+0.24) but **decreased for
mink5/hy2/hy3** at size 3 - "harder" does not mean "more variable" uniformly; it means the
achievable ceiling itself moved, which can tighten or loosen the spread depending on the formula's
own shape.

## What this does and doesn't establish

This establishes that ensemble size 3 **can** surface real differences invisible at size 5 (CTD
coverage for 3 of 8 functions), which is exactly what `HARDER_EXPERIMENT_DESIGN.md` predicted
from the offline exhaustive analysis alone. It does **not** establish that size 3 is "hard enough"
in any absolute sense - 5 of 8 functions still reach full coverage even here, and the
`CROSS_EVALUATION.md` regret analysis is a richer, more sensitive signal than coverage percentages
alone for telling the functions apart at this scale.
