# Experiment B: Does CTD Add Fault-Detection Value Beyond State Features?

**Method**: for `hy2ProfileBLinearRankingFunction` and `hy3ProfileALogRankingFunction`, feature set
held fixed at Approach A (5 original features), varying only the state/CTD combination weight
across a 7-point grid: 100% (State-Only) / 75 / 60 / 50 / 40 / 25 / 0% (CTD-Only) state weight. 60%
is hy2's native weight, 50% is hy3's native weight (both carry the real `--ranking-function` CLI
formula at that one point; every other grid point is an honest ablation with no production
counterpart). `state_term`/`ctd_term` reused verbatim from `select_ensemble_hy2.py` /
`select_ensemble_hy3.py` (themselves validated against the real `ensemble-code.js` functions) --
only the combination weight changes, per `weight_grid_experiment.py`. All 11 pools, exhaustive
enumeration. 4 of the 154 (function, pool, weight) selections required genuinely new real SUT
replay (the other 150 were satisfied by the existing cross-phase cache); all 4 completed
successfully (see `INTEGRITY_AND_REGRESSION_REPORT.md`).

## Headline result

| state weight | hy2 mean detected (n=11) | hy3 mean detected (n=11) |
|---:|---:|---:|
| 100% (State-Only) | 3.727 | 3.818 |
| 75% | 3.727 | 3.818 |
| 60% (hy2 native) | 3.727 | 3.818 |
| 50% (hy3 native) | 3.727 | 3.818 |
| 40% | 3.727 | 3.818 |
| 25% | 3.727 | 3.818 |
| **0% (CTD-Only)** | **3.182** | **3.182** |

**The mean is perfectly flat from 100% down to 25% state weight, for both functions, then drops
only at the extreme 0% (CTD removed entirely from the denominator, pure CTD-only score).**
Per-pool, the selected ensemble itself is literally identical across 100%-25% on 9 of 11 pools (the
2 exceptions reorder which of 2 near-tied high scorers wins, without changing the detected-fault
count -- see raw `data/weight_grid_full.json`).

## What this means, precisely

This is **not** "CTD is useless." CTD-Only alone still detects a real mean of 3.182 distinct
faults -- a meaningfully above-zero, non-trivial signal on its own.

It **is** evidence that, in the *current combined formula structure* (weighted average of a state
term and a CTD term, as both hy2 and hy3 -- and every other pilot function -- compute it), **CTD
contributes no observed incremental fault-detection value as long as the state term is given any
weight from 25% to 100%.** Across this whole range, State Feature information alone is already
sufficient to pick the ensemble that CTD-weighting would also have picked. The production-style
50/50 (or 60/40) split's real justification would have to come from robustness to a change in the
*candidate pool's* characteristics, not from this data -- here it buys nothing over State-Only.

**One genuine counter-example, honestly disclosed**: on `v5_pool_4`, the CTD-Only (0%) selection
uniquely detects `C3`, which the State-Only (100%) selection on the same pool misses (both detect
`F5`,`F6`; State-only's third slot is empty, CTD-only's third slot is `C3`). This is the single pool
out of 11 where CTD-only ensemble composition genuinely diverges in a way that adds a fault the
state-heavy end of the grid does not reach. It does not reverse the overall pattern (CTD-Only's
*mean* is still lower), but it is real evidence that CTD is not simply redundant information --
it is weaker on average here, but not a strict subset of what State already provides.

## Confidence

- Flat plateau from 100% to 25%, both functions: **CONFIRMED** (n=11 pools, exact ensemble/score
  data, not sampled).
- Drop specifically at 0%: **CONFIRMED** on this pool set.
- Generalization beyond these 11 development pools, or beyond hy2/hy3's specific state-term
  structure (importance-weighted frequency damping): **UNKNOWN** -- not tested for mink5's MIN-k
  structure or production's plain presence-union structure, which may behave differently since
  their state terms saturate faster (see `RANKING_FUNCTION_MATHEMATICAL_ANALYSIS.md` from Phase 2).
