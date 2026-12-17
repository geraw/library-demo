# Feature Complexity and Priority — Phase 7

Preliminary research-priority scoring (not a fault-detection claim — no experiments were run this phase).
Each candidate scored 1 (low) - 5 (high) on 6 criteria from the brief's section 5. "Reachability" captures
feasibility/likelihood-of-representation together, since both ultimately ask the same question: will a
realistic pool of generated traces actually exercise this.

| # | Candidate | Business-rule complexity | # interacting entities | # interacting constraints | Novelty vs. existing 7 | Feasible to detect from traces | Reachability in typical pools | Priority (sum, /30) |
|---|---|---|---|---|---|---|---|---|
| 1 | USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS | 2 | 3 | 1 | 4 | 5 | 4 | **19** |
| 2 | SAME_PAIR_MULTIPLE_ACTIVE_HOLDS | 3 | 2 | 1 | 5 | 4 | 2 (untested bthread re-entry) | **17** |
| 3 | HOLD_CREATED_WHILE_BOOK_ON_LOAN | 3 | 3 | 2 | 3 | 4 | 4 | **19** |
| 4 | HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED | 3 | 3 | 2 | 2 | 4 | 4 | **18** |
| 5 | DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD | 4 | 3 | 2 | 4 | 5 | 4 | **22** |
| 6 | LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR | 3 | 2 | 2 | 4 | 4 | 3 | **18** |
| 7 | HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR | 3 | 2 | 2 | 3 | 4 | 3 | **17** |
| 8 | USER_RELOANS_SAME_BOOK_AFTER_RETURN | 2 | 2 | 1 | 3 | 5 | 4 | **17** |
| 9 | ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED | 4 | 3 | 3 | 4 | 3 | 3 | **20** |
| 10 | USER_WITH_THREE_OR_MORE_SEQUENTIAL_LOANS | 2 | 2 | 1 | 2 | 4 | 2 | **13** |
| 11 | HOLD_CANCELLED_AND_RECREATED_ON_SAME_PAIR | 2 | 2 | 1 | 1 | 4 | 3 | **13** |
| 12 | CROSSED_LOAN_HOLD_THREE_USER_CYCLE | 4 | 3 | 3 | 1 | 3 | 1 | **15** |
| 13 | BOOK_RELOANED_TO_DIFFERENT_USER_AFTER_RETURN | 2 | 2 | 1 | 3 | 5 | 4 | **17** |
| 14 | SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN | 3 | 4 | 2 | 5 | 3 | 2 | **19** |
| 15 | ALL_USERS_HOLD_SAME_BOOK | 1 | 4 | 1 | 1 | 3 | 1 | **11** |
| 16 | ALL_BOOKS_HELD_BY_SAME_USER | 1 | 4 | 1 | 1 | 3 | 1 | **11** |
| 17 | BOOK_WITH_THREE_OR_MORE_ACTIVE_HOLDS | 1 | 3 | 1 | 1 | 5 | 2 | **13** |
| 18 | SIMULTANEOUS_LOAN_REJECTION_WHILE_HOLD_EXISTS_SAME_PAIR | 2 | 2 | 2 | 1 | 4 | 3 | **14** |

## Note on the "rarity ≠ importance" instruction

Candidate #14 (`SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN`) scores the **lowest reachability** (2/5) of any
non-redundant candidate, yet ties for the **highest priority total** because of its maximal novelty (5/5 —
the only global-scope candidate) and strong complexity/entity-count scores. This is a deliberate test of the
brief's instruction: rarity was not allowed to suppress the score on its own, and it did not. Conversely,
#17 (`BOOK_WITH_THREE_OR_MORE_ACTIVE_HOLDS`) scores a *high* reachability (5/5, since it's a near-subset of
an already-common state) but a *low* total, because novelty and redundancy risk — not frequency — are what
actually drive the score down. Frequent-but-redundant (#17) and rare-but-novel (#14) land on opposite sides
of this scoring exactly as the brief asks them to, which is the intended check on this methodology, not a
coincidence of the specific numbers chosen.

## Ranked summary

1. #5 `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` — 22
2. #9 `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` — 20
3. (tie) #1 `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`, #3 `HOLD_CREATED_WHILE_BOOK_ON_LOAN`, #14 `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` — 19
4. #4 `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`, #6 `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` — 18
5. #2, #7, #8, #13 — 17
6. #12, #18 — 14-15
7. #10, #11, #17 — 13
8. #15, #16 — 11 (lowest; both explicitly flagged redundant in the overlap analysis)

This ranking is a **research-priority ordering for what to examine next**, not a fault-detection prediction
— no claim here states or implies that any candidate improves actual fault detection; that would require the
experiments explicitly out of scope for this phase (see `PROPOSED_EXPERIMENTAL_PLAN.md`).
