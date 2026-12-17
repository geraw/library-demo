# Complete State Feature Inventory (Section 1)

## The 12 features this campaign investigates, verified from source

### Original 5 (in `ensemble-code.js`'s `STATE_FEATURES` const, ensemble-code.js:57-61; scored via
`PILOT_PROFILE_A` in every production ranking formula; detected by marker events emitted from
`lib_stories.js:388-470`)

| # | Identifier | PILOT_PROFILE_A weight | Implementation |
|---|---|---|---|
| 1 | `LOAN_BLOCKED` | 1 | marker (lib_stories.js); REST-reconstructable (Stage 3.7) |
| 2 | `BOOK_LOANED_WITH_ACTIVE_HOLD` | 3 | marker; REST-reconstructable |
| 3 | `LOAN_AND_HOLD_SAME_PAIR` | 3 | marker; REST-reconstructable |
| 4 | `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 3 | marker; REST-reconstructable |
| 5 | `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 1 | marker; REST-reconstructable (98.2%, edge case explained) |

### 2 additional (never part of `ensemble-code.js`'s `STATE_FEATURES`; pure REST-event evaluators
from the start, `real_fault_detection_sprint/src/seven_feature_evaluator.js`)

| # | Identifier | Implementation status |
|---|---|---|
| 6 | `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | implemented, `seven_feature_evaluator.js:123-135` |
| 7 | `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | implemented, **verified using the corrected, post-bug-fix
  version** currently in the file (requires both a prior return AND a genuinely different book —
  `seven_feature_evaluator.js:180-183`; the file's own header/comments document the original bug
  this fixed: an earlier discovery simulator did not check "different book" at all) |

### 5 Phase-9 advanced (pure REST-event evaluators, `phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js`,
ported verbatim from Phase 8's independently-validated Python scanner)

| # | Identifier |
|---|---|
| 8 | `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` |
| 9 | `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` |
| 10 | `HOLD_CREATED_WHILE_BOOK_ON_LOAN` |
| 11 | `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` (reverse-order sibling of #10) |
| 12 | `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT` |

## Previously investigated but never implemented (Phase 7's 18-candidate discovery catalog) —
documented per Section 1's "do not silently omit" instruction, not re-opened as a 13th experimental
track in this campaign

Of Phase 7's 18 candidates, exactly 5 became the Phase-9 advanced set above (its #1, #3, #4, #5, #9
by the catalog's own numbering). The other **13 were never implemented**:

| Catalog # | Identifier | Why not carried forward |
|---|---|---|
| 2 | `SAME_PAIR_MULTIPLE_ACTIVE_HOLDS` | reachability flagged uncertain in Phase 7 itself, never resolved |
| 6 | `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` | verification-style (needs real SUT replay per-se, not a trace predicate); never implemented |
| 7 | `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR` | sibling of #6, same reason |
| 8 | `USER_RELOANS_SAME_BOOK_AFTER_RETURN` | explicitly deferred in Phase 7/8 over risk of duplicating #7's (`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`) code path |
| 10 | `USER_WITH_THREE_OR_MORE_SEQUENTIAL_LOANS` | reachability concern (sampler's "eager to delete" bias), never resolved |
| 11 | `HOLD_CANCELLED_AND_RECREATED_ON_SAME_PAIR` | Phase 7's own assessment: likely subsumed by existing state, lower priority |
| 12 | `CROSSED_LOAN_HOLD_THREE_USER_CYCLE` | Phase 6 already found the length-2 parent (feature #6 in this inventory) adds zero value; no reason to expect length-3 differs |
| 13 | `BOOK_RELOANED_TO_DIFFERENT_USER_AFTER_RETURN` | never prioritized past the catalog stage |
| 14 | `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` | Phase 7/8 found 0 natural occurrences; needs targeted generation, never built |
| 15 | `ALL_USERS_HOLD_SAME_BOOK` | Phase 7's own call: "very likely a special case of" feature #4, judged redundant without implementation |
| 16 | `ALL_BOOKS_HELD_BY_SAME_USER` | same call, special case of feature #9 |
| 17 | `BOOK_WITH_THREE_OR_MORE_ACTIVE_HOLDS` | Phase 7's own call: explicit special case of feature #4, included only to illustrate "rarity ≠ importance" |
| 18 | `SIMULTANEOUS_LOAN_REJECTION_WHILE_HOLD_EXISTS_SAME_PAIR` | Phase 7's own call: likely approximated by co-occurrence of two existing features, weakest-evidenced candidate |

None of these 13 is re-implemented in this campaign — Section 1 only requires they not be silently
omitted from the record, and this table satisfies that.

## Prior experimental evidence per feature, carried forward (not re-derived here except where this
campaign's own sections 3/5/6/7 add new evidence)

- Features 1-5: Phase 5 leave-one-out (11 dev pools) found 1,2,3 contribute 0/11 when removed
  (individually and jointly, two independent real-replay experiments); 4 costs 3/11 when removed
  alone; {4,5} reproduces full-five detection exactly; Phase 6 independently confirmed {4,5} on 15
  fresh pools and found both individually necessary.
- Feature 6 (`CROSSED_LOAN_HOLD...`): Phase 6 found **zero** measurable incremental fault-detection
  value over the {4,5} baseline, on real replay evidence.
- Feature 7 (`USER_RELOANS...DIFFERENT_BOOK`): implemented and bug-fixed early in this campaign;
  no dedicated real-replay ablation evidence exists prior to this campaign (see
  `INDIVIDUAL_FEATURE_CONTRIBUTION.md` for what this campaign adds).
- Features 8-12: Phase 9 implemented and unit-tested all 5 (30/30 tests pass); the overnight
  campaign's claim that they add value (5W/5T/1 trade/1L, p≈0.219) **was measured through a
  methodologically incorrect scoring script** and does not survive correct re-integration (see
  `corrected_ranking_state_optimization/CORRECTED_STATE_ABLATION.md` and this campaign's own
  `STATE_REDUNDANCY_ANALYSIS.md`/`EXHAUSTIVE_SUBSET_ANALYSIS.md`).
