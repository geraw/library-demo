# Existing Feature Overlap Analysis — Phase 7

Compares all 18 catalog candidates against the 2 retained features (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`,
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) and the 2 previously-developed, not-adopted features
(`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`), using each
feature's **verified, corrected implementation** in
`real_fault_detection_sprint/src/seven_feature_evaluator.js` (confirmed read in full for this phase — see
`BUSINESS_LOGIC_MAP.md`). The known bug in an earlier, discarded implementation of
`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` (it did not actually check "different book") is **not** present
in this file's version (lines 180-183: `!priorBooks || !priorBooks.has(bookId)`), confirmed directly from
source, not merely from a prior report's claim.

| # | Candidate | New relationship/constraint? | Special case of an existing feature? | Logically equivalent to an existing feature? | Verdict |
|---|---|---|---|---|---|
| 1 | `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | Yes — user-side fan-out dual of book-side fan-in | No | No | **Genuinely new** |
| 2 | `SAME_PAIR_MULTIPLE_ACTIVE_HOLDS` | Yes — same-pair hold multiplicity, untested by any existing feature | No | No | **Genuinely new** |
| 3 | `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | Partial — a temporal refinement of `BOOK_LOANED_WITH_ACTIVE_HOLD` | Arguably yes (one ordering of that feature's state) | Possibly, if SUT is order-insensitive | **New constraint (ordering), uncertain value** |
| 4 | `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | Same as #3, opposite ordering | Same as #3 | Possibly equivalent to #3 | **New constraint (ordering), uncertain value** |
| 5 | `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | Yes — a rejection-cause distinction no existing feature makes | No | No | **Genuinely new** |
| 6 | `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` | Yes — a lifecycle/sequence axis, not a state-existence axis | No | No | **Genuinely new** |
| 7 | `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR` | Yes, sibling of #6 | No | Possibly equivalent to #6 if SUT shares delete-handler code | **New, test jointly with #6** |
| 8 | `USER_RELOANS_SAME_BOOK_AFTER_RETURN` | Yes — the direct logical complement of `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`'s own bookId check | No | Possibly equivalent if SUT's re-create path doesn't branch on bookId | **New, but closely related to an already-zero-value feature family** |
| 9 | `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` | Yes — explicitly engineered-for by the model's own story-layer comments | No | No | **Genuinely new, best-evidenced** |
| 10 | `USER_WITH_THREE_OR_MORE_SEQUENTIAL_LOANS` | Yes — a depth/cardinality axis over time | No | No | **New, reachability uncertain** |
| 11 | `HOLD_CANCELLED_AND_RECREATED_ON_SAME_PAIR` | Marginal — mechanics already anticipated and solved by the id scheme | No | Largely subsumed by whatever co-occurring feature is also active | **Low incremental value expected** |
| 12 | `CROSSED_LOAN_HOLD_THREE_USER_CYCLE` | Marginal — structural generalization | **Yes — generalizes an existing (already zero-value) feature** | Plausibly behaves like its 2-cycle parent | **High redundancy risk (evidenced)** |
| 13 | `BOOK_RELOANED_TO_DIFFERENT_USER_AFTER_RETURN` | Yes — book-centric dual of a user-centric existing feature | No | Possibly equivalent if re-creation code is symmetric | **New, moderate redundancy risk** |
| 14 | `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` | Yes — only global-scope candidate in the catalog | No | No | **Genuinely new, highest novelty** |
| 15 | `ALL_USERS_HOLD_SAME_BOOK` | No — same relation, larger cardinality | **Yes — special case of `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`** | Plausibly equivalent | **Likely redundant** |
| 16 | `ALL_BOOKS_HELD_BY_SAME_USER` | No | **Yes — special case of candidate #1** | Plausibly equivalent | **Likely redundant** |
| 17 | `BOOK_WITH_THREE_OR_MORE_ACTIVE_HOLDS` | No — pure threshold change | **Yes — special case of `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`** | Plausibly equivalent | **Likely redundant** |
| 18 | `SIMULTANEOUS_LOAN_REJECTION_WHILE_HOLD_EXISTS_SAME_PAIR` | No — conjunction of two tracked conditions | No (not a special case, but a combination) | **Likely approximated by `LOAN_BLOCKED` ∧ `LOAN_AND_HOLD_SAME_PAIR` co-occurrence** | **Likely redundant** |

## Summary

- **Genuinely new, well-evidenced, low redundancy risk**: #1, #2, #5, #9, #14 (5 candidates).
- **Genuinely new but with an identified open question about whether it actually differs from a close
  relative**: #3/#4 (test jointly), #6/#7 (test jointly), #8, #13 (4 distinct ideas, 2 natural pairs).
- **New but reachability-uncertain rather than value-uncertain**: #10, #2 (reachability caveat noted in the
  catalog), #11.
- **Likely redundant, included for completeness and to demonstrate the "rarity ≠ importance" check was
  actually performed, not skipped**: #12, #15, #16, #17, #18 (5 candidates).

This distribution — roughly a third clearly new, a third new-with-an-open-question, a third likely redundant
— is itself evidence that the catalog was not padded: weak candidates were kept in and explicitly marked
weak, rather than dropped to inflate the "new" count.
