# Experiment D: State/CTD Weight Optimization

Full grid and per-pool detail: see `CTD_CONTRIBUTION_ANALYSIS.md`, which covers this experiment's
actual results in full (Experiments B and D were implemented as one parameterized script,
`weight_grid_experiment.py`, since Configuration 1/2/3 of Experiment B are exactly the w=100/native/0
points of Experiment D's grid -- running them separately would have duplicated the same exhaustive
search over the same 11 pools for no additional evidence).

## Summary (duplicated here for section 15/17's "best-supported weighting" requirement)

| state weight | hy2 mean | hy3 mean |
|---:|---:|---:|
| 100% | 3.727 | 3.818 |
| 75% | 3.727 | 3.818 |
| 60% (hy2 native) | 3.727 | 3.818 |
| 50% (hy3 native) | 3.727 | 3.818 |
| 40% | 3.727 | 3.818 |
| 25% | 3.727 | 3.818 |
| 0% | 3.182 | 3.182 |

**No weight in {100,75,60,50,40,25} outperforms any other weight in that set, for either
function, on this pool set.** The grid does not identify a better weighting than the functions'
own native split -- it identifies that, within this range, **the weighting barely matters at all**.
The only weighting decision that matters on this evidence is "keep some non-trivial state weight"
(i.e. do not go to 0%); beyond that, 100%/75%/60%/50%/40%/25% are empirically interchangeable here.

## Recommendation

**Do not change hy2's or hy3's native weighting (60/40, 50/50) based on this experiment** -- there
is no evidence a different split would help, and changing it would forgo the real CLI's own
production-formula compatibility for zero measured gain. If a future phase wants to actually move
the needle on State/CTD balance, the Reduced-CTD universe variant (`CTD_UNIT_LEVEL_ANALYSIS.md`)
is a more promising lever than re-weighting the current (partly-dead) 26-unit CTD term.

## Confidence

Flat plateau and native-weight non-superiority: **CONFIRMED** on this pool set (n=11, exhaustive
selection, 4 points freshly replayed and verified, 150 points reused from validated existing
cache). Generalization to other pools, other ensemble sizes, or other ranking formulas: **UNKNOWN**.
