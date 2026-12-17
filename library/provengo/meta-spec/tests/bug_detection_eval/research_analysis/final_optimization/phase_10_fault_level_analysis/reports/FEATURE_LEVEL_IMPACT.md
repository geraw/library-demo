# Per-Feature Impact Analysis — Phase 10

Combines Phase 9's own selection-change counts (`RANKING_DISCRIMINATION_ANALYSIS.md`, re-verified
against raw `subset_select_9_results.json` this phase) with this phase's independently-confirmed
fault-identity result (`PER_FAULT_COMPARISON.md`).

| Feature | Selections changed vs. `A` (/11 pools) | Any new fault detection introduced? | Any previously-detected fault lost? | Effect |
|---|---:|---|---|---|
| `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 3 | No | No | Neutral |
| `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 1 | No | No | Neutral |
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 2 | No | No | Neutral |
| `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 6 | No | No | Neutral |
| `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` (STRICT) | 1 | No | No | Neutral |

**Every feature's effect is "neutral" in the strict sense required by Section 4**: changes in
selected traces (where they occur) never propagate to a change in detected faults. This holds
even for `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`, the strongest discriminator by
selection-change count (6/11) — its selection changes are real and verified (see
`CONFIGURATION_DIFFERENCES.md`'s `v5_pool_2` and `v5_pool_6` examples) but detection-neutral in
every one of those 6 pools.

## Distinguishing "changed selected traces" from "changed fault-detection outcome"

The brief explicitly requires this distinction, not a conflation. Restated plainly: **selection
sensitivity (how often a feature moves the top-5) is necessary but not sufficient for
fault-detection impact.** A feature can score strongly enough to swap which trace lands in the
ensemble while that swap is fault-irrelevant, because the two traces it's choosing between detect
the same faults. This is exactly what happened for all 5 candidates here. Phase 9's own
`RANKING_DISCRIMINATION_ANALYSIS.md` flagged this as a logical possibility in advance ("a changed
selection could select a differently-composed ensemble that detects the exact same faults"); this
phase confirms it is what actually happened, not merely what could have happened.

## `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` — the weakest by two independent measures

This feature has both the lowest selection-change count (1/11) and the highest correlation with
the retained `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (phi=0.749, `FEATURE_OVERLAP_ANALYSIS.md`,
Phase 9). The two findings are consistent with (not independent proof of) the same underlying
cause: this candidate rarely adds scoring information beyond what the retained feature already
supplies, because the two tend to co-occur on the same traces.

## `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` (STRICT) — resolved a design question, found no detection impact

Phase 8 resolved an open "1-marker-vs-3" design ambiguity in favor of the STRICT variant on
semantic-correctness grounds (it is the more precisely-defined predicate), not on an expectation
it would detect more faults. Its real-world impact here (1/11 selection changes, 0/11 detection
changes) is consistent with that framing: being the semantically correct choice among the two
candidate definitions does not by itself imply discriminative power.

## Correction (added during Phase 10 recovery): secondary-status effects, not just "neutral"

The "Effect: Neutral" column above is accurate for **detection outcomes** (confirmed: 0/88 cells
show a DETECTED-set difference from `A`, see `PER_FAULT_COMPARISON.md`). It is not quite accurate
at the full six-status level. Re-verified against raw data: `USER_WITH_MULTIPLE_ACTIVE_HOLDS_
DIFFERENT_BOOKS` and `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` each introduce 2 new
`REPLAY_ERROR` instances (on `v5_pool_3`'s `F2`/`B2`) that `A`'s ensemble did not have;
`HOLD_CREATED_WHILE_BOOK_ON_LOAN` and `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_
RELATION_REMOVED` (STRICT) each introduce 1 new `REPLAY_ERROR` (on `v5_pool_7`'s `F3`).
`DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` introduces 2 `NOT_APPLICABLE`→`NOT_DETECTED` transitions
(`v5_pool_1`, `v5_pool_5`'s `F4`/`F3`) but no new errors. In every case the swapped-in trace is one
flagged by the generation-defect detector in `FAULT_BLIND_SPOTS.md`. None of this changes the
detection-neutral conclusion above, but it means these features are better described as
"detection-neutral, mildly replay-reliability-negative in a few specific pools" rather than purely
neutral — see `PER_FAULT_COMPARISON.md` for the full cell-by-cell accounting.

## What this does and does not establish

- Does **not** establish these 5 features are globally useless — only that, on these 11
  development pools under the exact frozen `hy3ProfileALogRankingFunction` / 50-50 / full-CTD
  configuration, none of them changed which real faults got caught.
- Does **not** mean the features fail to represent real, distinct business scenarios — Phase 7/8
  already established genuine novelty and real occurrence in existing traces independently of this
  fault-detection question.
- **Does** establish that the bottleneck for this null result is not "these features never move
  the needle" (they measurably do, at the selection level) but something downstream — see
  `RANKING_SELECTION_ANALYSIS.md`.
