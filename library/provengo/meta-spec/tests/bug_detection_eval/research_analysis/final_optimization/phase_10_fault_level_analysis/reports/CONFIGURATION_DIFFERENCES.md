# Configuration Differences: Selection vs. Detection — Phase 10

Direct comparison of the exact selected-ensemble trace indices (from `comparison_result.json`'s
`indices` field) across all 8 configurations, per pool.

## Which pools show any selection change at all

| Pool | Distinct index-sets across 8 configs | Any selection change? |
|---|---:|---|
| `v4_pool_0` | 1 | No |
| `v4_pool_1` | 3 | Yes |
| `v4_pool_2` | 2 | Yes |
| `v5_pool_0` | 1 | No |
| `v5_pool_1` | 2 | Yes |
| `v5_pool_2` | 2 | Yes |
| `v5_pool_3` | 2 | Yes |
| `v5_pool_4` | 1 | No |
| `v5_pool_5` | 2 | Yes |
| `v5_pool_6` | 3 | Yes |
| `v5_pool_7` | 2 | Yes |

**8 of 11 pools (73%) show at least one configuration selecting a genuinely different ensemble
than `A`.** Only 3 pools (`v4_pool_0`, `v5_pool_0`, `v5_pool_4`) are completely insensitive to
which of the 5 new features gets added — on those, this ranking function's score never moves
enough to change the selected top-5, regardless of feature.

## Concrete example (quoted directly from raw data, not paraphrased)

`v5_pool_2`: `A` selects trace indices `(0, 1, 4, 8, 9)`. `B_HOLD_CREATED_WHILE_BOOK_AVAILABLE_
THEN_LATER_LOANED`, `C`, and `D` all select `(0, 4, 5, 8, 9)` instead — **trace 1 swapped for
trace 5**. Despite this, `PER_FAULT_COMPARISON.md` confirms the detected-fault set is identical
between these two ensembles on this pool.

`v4_pool_2`: `A` and 4 of the 5 `B_` configs select `(0, 1, 2, 3, 9)`; `B_DELETE_BLOCKED_BY_BOTH_
LOAN_AND_HOLD` and `D` instead select `(0, 2, 3, 5, 9)` — **trace 1 swapped for trace 5.**

`v5_pool_6` shows the most churn (3 distinct index-sets across the 8 configs) — `A`/`B_DELETE`/
`B_USER_WITH_MULT`/`B_ENTITY_STRICT` agree on `(0,3,4,6,7)`; `B_HOLD_CREATED_WHILE_BOOK_ON_LOAN`/`C`
pick `(0,1,3,4,7)`; `B_HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`/`D` pick `(0,3,4,7,8)`.
Three genuinely different ensembles, one fault-detection outcome.

## Interpretation

Selection *did* respond to the new features exactly as intended — this is not a case of the
features being inert at the scoring level (see `FEATURE_LEVEL_IMPACT.md` and Phase 9's own
`RANKING_DISCRIMINATION_ANALYSIS.md` for the selection-change counts per feature). What happened
instead is downstream: the alternate traces these features promoted into the top-5 turned out, on
this specific 11-pool development sample, to be fault-equivalent substitutes for the traces they
displaced. This is a property of *this trace population*, not proof that it would hold on a
different or larger one — see `RANKING_SELECTION_ANALYSIS.md` for the candidate explanations and
`FAULT_BLIND_SPOTS.md` for direct evidence that a meaningful fraction of these specific pools'
traces carry a confirmed or suspected generation defect, which is itself part of the explanation
for why swapping between them so often lands on an equivalent outcome.
