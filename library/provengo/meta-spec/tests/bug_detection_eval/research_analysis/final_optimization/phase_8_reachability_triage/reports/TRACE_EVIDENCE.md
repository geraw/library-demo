# Trace Evidence — Phase 8

Concrete trace/pool IDs for each candidate (first 5 occurrences recorded per predicate; full data
in `data/scan_full.json`, full per-trace boolean matrix across all 955 traces in
`data/per_trace_matrix.json`). Evidence tuples are `(entity_type, id)` for the delete-related
predicates, `(userId, bookId)` or `(holder, bookId, otherUserId)` for the relational ones, as
produced by `scripts/reachability_scan.py`.

All pool files below are paths relative to
`library/provengo/meta-spec/tests/bug_detection_eval/`.

## `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`
- `research_analysis/final_optimization/phase_4_final_validation/data/pools_p4/pool_0.json` trace 1 — blocked user 1, user 3, book 1
- same pool, trace 2 — blocked book 2, user 3 (×2)
- same pool, trace 3 — blocked book 2 (×2), user 1
- `.../pools_p4/pool_1.json` trace 2 — blocked user 2, book 1
- same pool, trace 6 — blocked user 2, book 1 (×2)

## `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` (STRICT — full 3-step)
- `.../pools_p4/pool_8.json` **trace 6, user 2** — hand-verified against the raw REST log (see
  below); reject(both) → loan removed+recreated → reject(both again) → hold removed → reject(one:
  the recreated loan) → loan removed → **succeed**.
- `.../pools_p4/pool_9.json` trace 4 — book 1
- `.../phase_6_final_state_validation/data/pools_p6/pool_11.json` trace 1 — book 3
- `.../pools_p6/pool_14.json` trace 7 — book 2
- `.../pools_p6/pool_3.json` trace 5 — book 1

### Manual hand-trace of `pool_8.json` trace 6, user 2 (correctness check)
Raw REST sequence (abridged to events touching user 2 / book 1 / hold 5):
1. `POST /loans {userId:2,bookId:1}` → 201 (loan 2/1 created)
2. `POST /holds {userId:2,bookId:1,id:5}` → 201 (hold 5 created — same pair as the loan)
3. `DELETE /users/2` → 400 "has a loan or a hold" — **both block** → `DELETE_BLOCKED_BY_BOTH` hit
4. `DELETE /loans/2/1` → 200 (loan removed — now only the hold blocks)
5. `POST /loans {userId:2,bookId:1}` → 201 (loan **recreated** — both block again)
6. `DELETE /users/2` → 400 "has a loan or a hold" — both block again (re-affirms step 3's flag)
7. `DELETE /loans/2/1` → 200 (loan removed again — only hold 5 blocks)
8. `DELETE /holds/5` → 200 (hold removed — **neither** blocks now)
9. `POST /loans {userId:2,bookId:1}` → 201 (loan recreated a second time — only the loan blocks now)
10. `DELETE /users/2` → 400 "has a loan or a hold" — **exactly one** blocker (the loan) remains,
    and a both-blocked rejection was already seen at steps 3/6 → **STRICT condition satisfied**
11. `DELETE /loans/2/1` → 200 (loan removed — neither blocks)
12. `DELETE /users/2` → **200 "Delete: User 2"** — succeeds immediately, confirming the STRICT hit.

This matches the script's recorded hit exactly — the implementation is correct, and the real
sequence is more intricate (two create/delete cycles) than the catalog's idealized description,
which is itself useful information carried forward to `IMPLEMENTATION_PRIORITY.md`.

## `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` (LOOSE)
- `.../pools_p4/pool_2.json` trace 6 — user 2
- same pool, trace 7 — user 4
- `.../pools_p4/pool_3.json` trace 8 — book 1, user 1
- `.../pools_p4/pool_4.json` trace 1 — user 1
- `.../pools_p4/pool_6.json` trace 3 — book 1

## `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`
- `.../pools_p4/pool_0.json` trace 2 — user 3 holding books {2, 4}
- same pool, trace 3 — user 1 holding books {2, 4}
- same pool, trace 9 — user 2 holding {2,4}; user 1 holding {2,4}
- `.../pools_p4/pool_1.json` trace 2 — user 1 holding {1, 2}
- same pool, trace 6 — user 4 holding {1, 2}

## `HOLD_CREATED_WHILE_BOOK_ON_LOAN` (holder, book, prior loaner — different users)
- `.../pools_p4/pool_0.json` trace 1 — holder 4, book 1, loaner 3
- same pool, trace 3 — (3,2,1), (4,2,1), (1,4,3)
- same pool, trace 5 — (2,3,1)
- same pool, trace 7 — (4,1,2)
- `.../pools_p4/pool_1.json` trace 6 — (4,1,2)

## `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` (holder, book, later loaner)
- `.../pools_p4/pool_0.json` trace 1 — (1,1,3), (3,2,1)
- same pool, trace 5 — (1,1,2)
- same pool, trace 7 — (2,3,4)
- same pool, trace 9 — (4,1,2), (1,1,2)
- `.../pools_p4/pool_1.json` trace 2 — (1,1,2)

## `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN`
**No occurrences in any of the 955 scanned traces.** See `REACHABILITY_RESULTS.md` for the
classification rationale.

## `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` (user, book pairs)
- `.../pools_p4/pool_0.json` trace 1 — (1,1), (3,1)
- `.../pools_p4/pool_1.json` trace 2 — (2,1)
- `.../pools_p4/pool_2.json` trace 0 — (2,1), (4,2)
- same pool, trace 3 — (1,4)
- same pool, trace 4 — (1,2)

## `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR` (user, book pairs)
- `.../pools_p4/pool_0.json` trace 2 — (1,2)
- same pool, trace 3 — (1,2)
- same pool, trace 5 — (1,3)
- `.../pools_p4/pool_1.json` trace 8 — (4,2) ×2
- `.../pools_p4/pool_3.json` trace 5 — (2,2)

## `USER_RELOANS_SAME_BOOK_AFTER_RETURN` (user, book)
- `.../pools_p4/pool_1.json` trace 8 — (4,2)
- `.../pools_p4/pool_2.json` trace 3 — (1,4)
- same pool, trace 4 — (3,2)
- `.../pools_p4/pool_3.json` trace 5 — (2,2)
- same pool, trace 7 — (1,1)
