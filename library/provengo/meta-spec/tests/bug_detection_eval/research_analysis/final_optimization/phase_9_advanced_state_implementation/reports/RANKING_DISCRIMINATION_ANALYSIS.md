# Ranking Discrimination Analysis — Phase 9

Two complementary views, both mathematical/score-level only (explicitly not a fault-detection
claim — that is `FAULT_DETECTION_COMPARISON.md`).

## 1. Population-level discrimination proxy

From `scripts/quality_analysis.js`: all 5 candidates sit in the "MODERATE" population-frequency
band (6.4%-64.3%, none above the 90% saturation-risk threshold or below the 5% low-sample
threshold) — none is a priori expected to be a poor discriminator purely from how often it occurs
across the whole trace population.

## 2. Real ensemble-selection discrimination (the metric that actually matters for this ranking
function)

What matters for `hy3ProfileALogRankingFunction` is not population frequency but whether adding a
feature to the scoring subset **changes which ensemble gets selected** on real candidate pools —
a feature that never changes a selection, however frequent, cannot possibly change fault detection
through this ranking function's mechanism. Computed by `src/subset_select_9.js` (exhaustive C(10,5)
search, exactly Phase 4/6's frozen scoring structure) across all 11 development pools.

| Config (baseline `A` = the 2 retained features + this one feature) | Selections differing from `A` (/11 pools) |
|---|---|
| `+ DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 3 |
| `+ USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 1 |
| `+ HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 2 |
| `+ HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 6 |
| `+ ENTITY_DELETE_..._STRICT` | 1 |
| `C` (all 5 added together) | 6 |

`HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` is the strongest individual discriminator by
this measure (6/11 pools change selection — more than adding all 5 features together changes in
total, meaning its effect is not simply diluted when combined with the others on most pools).
`USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` and `ENTITY_DELETE_..._STRICT` are the weakest (1
pool each) — for `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`, this is consistent with (though
does not by itself prove) the high correlation with the retained `USER_LOAN_PLUS_HOLD_DIFFERENT_
BOOKS` flagged in `FEATURE_OVERLAP_ANALYSIS.md`: if the two features tend to fire on the same
traces, adding one on top of a baseline that already includes a near-equivalent is mathematically
likely to leave the ranking's relative ordering largely unchanged.

This selection-change count is the basis on which config `D` was chosen (the two single-feature
configs with the most real selection changes: `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`
and `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`) — a data-driven, parsimonious choice made from
selection-change evidence, decided **before** any real fault-detection outcome was observed, per
the brief's "do not confuse frequency or discrimination with actual fault-detection value" /
"do not select a subset solely because of score-level properties" guidance: selection-change count
is used only to pick *which* configurations are worth spending real replay budget on, never as a
substitute for the replay result itself.

## Explicit caveat

Selection-change count is a *necessary* condition for a feature to matter through this ranking
mechanism, not a *sufficient* one — a changed selection could select a differently-composed
ensemble that detects the exact same faults (Phase 5/6 found real examples of this: changed scores
without changed fault detection). `FAULT_DETECTION_COMPARISON.md` is the only source that can
answer whether these selection changes actually mattered.
