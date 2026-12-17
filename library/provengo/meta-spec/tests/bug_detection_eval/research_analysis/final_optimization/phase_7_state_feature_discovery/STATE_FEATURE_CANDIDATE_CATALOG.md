# State Feature Candidate Catalog — Phase 7

18 candidates, grounded in `BUSINESS_RULE_INVENTORY.md` and `ENTITY_RELATIONSHIP_ANALYSIS.md`. This is not
a quota — the business logic in this model (a 4-entity CRUD library with one strong exclusivity rule and one
unconstrained relation) is genuinely small, and 18 is the count of distinct, source-grounded scenarios found
after excluding scenarios ruled out by R9 (no entity recreation) and R11 (no hold ordering). Each candidate
gives all 10 items the brief requires. Priority scores and overlap analysis are **not** included per-item
here — they are in `FEATURE_COMPLEXITY_AND_PRIORITY.md` and `EXISTING_FEATURE_OVERLAP_ANALYSIS.md`
respectively, cross-referenced by the same numbering.

---

### 1. `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`
1. **Explanation**: One user simultaneously holds 2 or more distinct books.
2. **Entities**: 1 user, ≥2 books.
3. **Relationships**: hold(user, book_a), hold(user, book_b), a≠b, both active at once.
4. **Preconditions**: none beyond the pair existing (R3) — any user can hold any 2 books at once.
5. **Actions/transitions**: 2+ `createHold` calls for the same `userId`, different `bookId`s, with neither
   cancelled before the second fires.
6. **Evidence**: dal.js:242-244 (`UserBook.CanCreateHold` has no per-user restriction); no existing marker
   b-thread in lib_stories.js checks "how many distinct books does this user hold."
7. **Fault-exposure rationale**: exercises the hold side of the model from the user's perspective instead of
   the book's — a SUT that (incorrectly) enforces a "one hold per user" limit, or that indexes holds only by
   book and mishandles a second hold by the same user on a different book, would diverge here.
8. **New information beyond the 2 retained features**: `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` is the *book*-side
   fan-in; this is the *user*-side fan-out. `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` requires a loan; this
   requires none. Genuinely a different shape in the relation graph (see `ENTITY_RELATIONSHIP_ANALYSIS.md`).
9. **Potential redundancy**: could turn out to behave like `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` if the SUT's
   hold-handling code is symmetric/shared — an empirical question, not assumed here.

### 2. `SAME_PAIR_MULTIPLE_ACTIVE_HOLDS`
1. **Explanation**: The *same* (user,book) pair has 2 (or more) active holds simultaneously.
2. **Entities**: 1 user, 1 book.
3. **Relationships**: two distinct `hold` entities, both referencing the identical (userId,bookId).
4. **Preconditions**: none — this is exactly what R3 (BUSINESS_RULE_INVENTORY.md) says the DAL does not
   prevent.
5. **Actions/transitions**: `createHold` for pair (u,b); without cancelling it, `createHold` again for the
   identical pair (u,b), producing a second, different hold id (per `holdIdFor`).
6. **Evidence**: dal.js:158-165 — `createHoldEntity`'s only dedup check is on the hold's own assigned id,
   never on (userId,bookId); dal.js:242-244 confirms `UserBook.CanCreateHold` carries no such restriction
   either.
7. **Fault-exposure rationale**: this is the single clearest "the model permits it, does the real SUT?"
   candidate in the whole catalog — a double-hold-per-pair bug (the SUT silently ignoring, erroring on, or
   merging the second hold) is a classic missed-edge-case defect, and the model's own comments
   (lib_stories.js:13-16) show the id-assignment logic was explicitly built to make re-holding (sequential)
   safe, without ever discussing the *simultaneous* case.
8. **New information**: none of the 7 existing/candidate features tests same-pair hold multiplicity; all
   existing hold-cardinality features (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`) require different users.
9. **Potential redundancy/limitation**: reachability is uncertain — depends on whether the story layer's
   `createHold` b-thread (triggered once per `UserBook.CanCreateHold` entity, lib_stories.js:282-284) can
   actually fire twice for the same pair while the first hold is still open, which depends on COBP's
   `ctx.bthread` re-entry semantics for an always-true query predicate. This needs to be checked empirically
   before implementation (flagged explicitly in `PROPOSED_EXPERIMENTAL_PLAN.md`), not assumed reachable.

### 3. `HOLD_CREATED_WHILE_BOOK_ON_LOAN`
1. **Explanation**: A hold is placed on a book that, at the moment of the hold request, already has an
   active loan (a "waitlist" scenario).
2. **Entities**: 2 users (loaner + holder) or possibly 1 (same user holds a book they already loaned —
   overlaps `LOAN_AND_HOLD_SAME_PAIR`; this candidate is scoped to the **different-user** sub-case to avoid
   that overlap), 1 book.
3. **Relationships**: loan(user_a, book_x) exists; hold(user_b, book_x) created afterward, a≠b.
4. **Preconditions**: none for the hold itself (R3); the loan must already exist.
5. **Actions/transitions**: `createLoan(a,x)`, then `createHold(..,b,x)`.
6. **Evidence**: interfaces.library.js:546-588 — `createHold` has no code path that checks loan state at
   all, confirming the model treats "hold on a free book" and "hold on a loaned book" identically at the
   interface level; dal.js:158-170 confirms the same at the DAL level.
7. **Fault-exposure rationale**: real-world library systems often treat a hold-on-an-unavailable-book as
   semantically a "waitlist/reservation" with different backing logic (e.g., auto-notify on return) than a
   hold on a freely available book; if the real SUT implements any such distinction while the model does
   not, this is exactly the ordering that would surface a divergence. `BOOK_LOANED_WITH_ACTIVE_HOLD` already
   detects the simultaneous *state* but is agnostic to *which came first* — this candidate isolates the
   loan-before-hold ordering specifically.
8. **New information**: a strict temporal refinement of `BOOK_LOANED_WITH_ACTIVE_HOLD`, isolating one of its
   two possible orderings.
9. **Potential redundancy**: if the SUT's hold-creation code genuinely never inspects loan state (plausible,
   matching the model), this and `BOOK_LOANED_WITH_ACTIVE_HOLD` may prove behaviorally identical — an
   empirical question for `PROPOSED_EXPERIMENTAL_PLAN.md`.

### 4. `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`
1. **Explanation**: The mirror ordering of #3 — a hold is placed on a book while it is still free, and only
   afterward does someone (a different user) successfully loan that same book.
2. **Entities**: 2 users, 1 book.
3. **Relationships**: hold(user_b, book_x) created while no loan(*, book_x) exists; loan(user_a, book_x)
   created afterward, a≠b.
4. **Preconditions**: the hold's precondition is none (R3); the subsequent loan's precondition is R2 (book
   has no active loan) — satisfied since the hold itself never blocks a loan.
5. **Actions/transitions**: `createHold(..,b,x)`, then `createLoan(a,x)`.
6. **Evidence**: same as #3 — dal.js:246-248 confirms a hold on book_x never appears in `UserBook.CanCreateLoan`'s
   predicate, so the loan is unaffected by the pre-existing hold.
7. **Fault-exposure rationale**: same rationale as #3, opposite ordering — together #3 and #4 give full
   coverage of "which happened first" for `BOOK_LOANED_WITH_ACTIVE_HOLD`'s underlying state.
8. **New information**: same as #3; genuinely new only to the extent temporal ordering matters to the real
   SUT, which is unknown and explicitly not assumed here.
9. **Potential redundancy**: directly redundant with #3 if ordering provably does not matter to the SUT —
   the two should be evaluated together, not independently, in any future experiment.

### 5. `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`
1. **Explanation**: A delete attempt on a book or user is rejected while **both** an active loan and an
   active hold exist for that entity simultaneously (as opposed to being blocked by only one of the two).
2. **Entities**: 1 book (or 1 user), with a loan and a hold both referencing it.
3. **Relationships**: loan(*, book_x) and hold(*, book_x) both active; `tryToDeleteBookAndExpectError(x)`
   issued while both hold.
4. **Preconditions**: both R4's sub-conditions true at once.
5. **Actions/transitions**: create a loan and a hold both touching book_x (or user_x), then attempt delete.
6. **Evidence**: dal.js:218-219/238-239 — the `||`-style disjunction (`!hasLoanForBook && !hasHoldForBook`
   must both hold for the delete to succeed, i.e. the delete is blocked by `hasLoanForBook || hasHoldForBook`)
   is exactly the kind of boolean condition where an AND/OR mutation (a very common real coding mistake) is
   only observable when exactly one side is false and the other true, or when both are true simultaneously
   versus exactly one. `lib_stories.js:151-157` already re-issues the delete-rejection check after every
   relation change, so the model clearly treats loan-only and hold-only as reachable-and-checked today — but
   no State Feature currently singles out the **both-at-once** combination as a distinct ranking signal.
7. **Fault-exposure rationale**: directly targets a classic business-logic mutation class (wrong boolean
   operator in an eligibility check) at the exact point where it is observable.
8. **New information**: none of the 7 existing/candidate features is about delete-rejection *causes*; all
   are about loan/hold co-occurrence for its own sake, not as the reason behind a rejected delete.
9. **Potential redundancy**: low — this is a genuinely distinct observable condition (a specific *rejection*
   combination) from anything in the current feature set.

### 6. `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR`
1. **Explanation**: A user has both a loan and a hold on the same book (`LOAN_AND_HOLD_SAME_PAIR`'s
   precondition); the hold is then cancelled while the loan remains, and the loan is verified to still exist.
2. **Entities**: 1 user, 1 book.
3. **Relationships**: loan(u,b) and hold(u,b) both active, then hold(u,b) deleted, loan(u,b) still active.
4. **Preconditions**: `LOAN_AND_HOLD_SAME_PAIR`'s state, then a successful `deleteHold`.
5. **Actions/transitions**: `createLoan(u,b)`, `createHold(id,u,b)`, `deleteHold(id,u,b)`.
6. **Evidence**: dal.js:19-21 vs 23-25 — `loan` and `hold` are stored as entirely separate entity ids
   (`"loan:"+u+":"+b` vs `"hold:"+id`), so `deleteHoldEntity` (172-176) only ever calls `ctx.removeEntity(holdId(data.id))`
   and has no code path that could touch the loan row — but this separation is exactly the kind of
   implementation detail a real SUT could get wrong if it conflates "this pair's relationship" into one
   combined record instead of two independent ones.
7. **Fault-exposure rationale**: targets an entity-identity/aliasing bug class: a SUT that keys loans and
   holds by the same (user,book) composite key internally could accidentally delete or corrupt the loan
   when the hold is cancelled.
8. **New information**: existing features test *simultaneous existence*, never *survival of one relation
   through the other's removal* — a genuinely different (sequential/lifecycle) axis.
9. **Potential redundancy/limitation**: this is a verification-style feature (its value is in the
   post-condition check, not merely in reaching a state) — slightly different in character from the
   existing features, which are pure state markers; worth flagging in `PROPOSED_EXPERIMENTAL_PLAN.md` as
   needing a different scoring treatment if adopted.

### 7. `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR`
1. **Explanation**: Sibling of #6 — same starting state (loan and hold both on pair u,b), but the **loan**
   is returned instead, and the hold is verified to survive.
2. **Entities/Relationships/Preconditions**: symmetric to #6.
3. **Actions/transitions**: `createLoan(u,b)`, `createHold(id,u,b)`, `deleteLoan(u,b)`.
4. **Evidence**: dal.js:141-145 (`deleteLoanEntity` only removes the `loan:` entity) — same separation
   argument as #6, opposite direction.
5. **Fault-exposure rationale**: same aliasing-bug class as #6, but exercises the `DELETE /loans` code path
   instead of `DELETE /holds` — not guaranteed to be symmetric in a real implementation even if the model
   treats them symmetrically.
6. **New information**: same axis as #6; a genuine sibling, not a duplicate (different action, different
   code path in a real implementation).
7. **Potential redundancy**: if the real SUT shares code between its loan-delete and hold-delete handlers,
   this may produce identical results to #6 — again an empirical question, not assumed.

### 8. `USER_RELOANS_SAME_BOOK_AFTER_RETURN`
1. **Explanation**: A user returns a loan on book X, then later re-borrows the **same** book X (as opposed
   to the existing feature, which requires a *different* book).
2. **Entities**: 1 user, 1 book.
3. **Relationships**: loan(u,x) → deleted → loan(u,x) re-created.
4. **Preconditions**: R7 — nothing in the DAL prevents re-loaning the same pair; `UserBook.CanCreateLoan`
   only checks *current* absence.
5. **Actions/transitions**: `createLoan(u,x)`, `deleteLoan(u,x)`, `createLoan(u,x)` again.
6. **Evidence**: dal.js:132-139/141-145 — `createLoanEntity`'s only guard (`entityExists`) checks current
   existence, not history; `loanId(u,x)` is deterministic, so the second create produces the identical
   entity id as the first.
7. **Fault-exposure rationale**: tests whether the SUT correctly treats a loan's (user,book) key as fully
   reusable after deletion, versus e.g. incorrectly retaining stale state (a soft-delete bug, or a
   once-returned-never-again constraint the model does not have but a real implementation might mistakenly
   add).
8. **New information**: `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` explicitly requires `bookId` to differ
   (seven_feature_evaluator.js:180-183, `!priorBooks || !priorBooks.has(bookId)`) — this is its direct
   logical complement, the case that feature's own fix explicitly excludes.
9. **Potential redundancy**: moderate risk that this exercises the identical "re-create with same natural
   key" code path regardless of which book is involved, in which case it would behave like the existing
   feature's un-fixed (buggy) version rather than adding new information — worth testing directly against
   it.

### 9. `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED`
1. **Explanation**: A delete attempt on a book/user is rejected while blocked by (say) both a loan and a
   hold; one blocking relation is removed; the delete is rejected again (correctly, since the other
   relation remains); the second blocking relation is removed; the delete now succeeds on the very next
   attempt.
2. **Entities**: 1 book (or user), with both a loan and hold.
3. **Relationships**: as in #5, but with the explicit before/after transition sequence.
4. **Preconditions**: both of R4's sub-conditions, then both cleared in sequence.
5. **Actions/transitions**: create loan+hold on book_x; attempt delete (rejected); clear one relation;
   attempt delete (rejected again); clear the other; attempt delete (succeeds).
6. **Evidence**: lib_stories.js:74-86 (`recheckAfterEveryRelationChange`) and its doc-comment: "after the
   loan-based and hold-based checks of one book were satisfied together by a single rejected delete,
   cancelling the hold must re-offer the loan-based check" — the model's authors went out of their way to
   build and document this exact scenario as reachable and important, making this one of the
   best-evidenced candidates in the catalog.
7. **Fault-exposure rationale**: targets a very common real bug — an eligibility check that is only
   re-evaluated once (e.g. cached at the start of a transaction) rather than freshly on every attempt, which
   would cause a delete to wrongly succeed too early or wrongly keep failing after the last block is lifted.
8. **New information**: existing features are all state-existence markers; this is the only candidate (with
   #6/#7) that explicitly scores a *sequence of state transitions*, matching the brief's "temporal and
   sequential patterns" category directly, and the model's own code comments single out exactly this
   scenario as worth preserving reachability for.
9. **Potential redundancy**: low, given the explicit authorial intent found in the source comment.

### 10. `USER_WITH_THREE_OR_MORE_SEQUENTIAL_LOANS`
1. **Explanation**: A single user completes 3 or more separate loan→return cycles (on any books, same or
   different) over the course of one trace.
2. **Entities**: 1 user, ≥1 book (possibly reused).
3. **Relationships**: loan(u,*) created and deleted, 3+ times.
4. **Preconditions**: each cycle individually satisfies R1/R7; no DAL-level cap on cycle count.
5. **Actions/transitions**: (`createLoan`, `deleteLoan`) × 3+ for the same user.
6. **Evidence**: no rule anywhere limits loan *count* over time (confirmed absent per
   `BUSINESS_RULE_INVENTORY.md` explicit-absence section); purely a cardinality/depth extension of R7.
7. **Fault-exposure rationale**: tests for resource leaks, counters, or history-tracking bugs that only
   manifest after repeated cycles (e.g. an id-reuse counter overflow, or a SUT-side history log that
   degrades after N entries).
8. **New information**: a depth dimension (3+) not tested by the single-cycle features (#8, existing
   `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`).
9. **Potential redundancy/limitation**: **reachability concern** — lib_stories.js:292-297 explicitly notes
   the sampler is "eager to delete" users/books early, and with only 4 books total, reaching 3 full cycles
   for the *same* user within typical pool trace lengths is plausible but not guaranteed; flagged as needing
   an empirical reachability check before any implementation effort, per the brief's explicit "feasibility of
   detecting it from Traces" criterion.

### 11. `HOLD_CANCELLED_AND_RECREATED_ON_SAME_PAIR`
1. **Explanation**: A (user,book) pair has a hold, the hold is cancelled, and later the same pair creates a
   new hold (sequentially, not simultaneously — contrast with #2).
2. **Entities**: 1 user, 1 book.
3. **Relationships**: hold(u,b) → deleted → hold(u,b) re-created (new id).
4. **Preconditions**: R8.
5. **Actions/transitions**: `createHold(id1,u,b)`, `deleteHold(id1,u,b)`, `createHold(id2,u,b)`.
6. **Evidence**: lib_stories.js:13-16, 21-24 — the id-assignment scheme's own documented purpose is making
   exactly this sequence safe (non-colliding ids); dal.js:147-156 (`holdsCreatedFor`) is the mechanism.
7. **Fault-exposure rationale**: tests whether a cancelled-and-reopened hold on the same pair is handled
   cleanly by the SUT (e.g., not confused with the original, now-deleted hold).
8. **New information**: sequential (not simultaneous) same-pair hold churn — a different scenario from #2.
9. **Potential redundancy**: likely to be substantially subsumed by whatever `LOAN_AND_HOLD_SAME_PAIR`/
   `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`-style state the trace happens to also be in at the time; on its own, the
   re-creation mechanics are mostly an id-management concern the model already anticipated and solved
   (point 7), so the probability of this exposing a *new* fault beyond #2 is judged lower.

### 12. `CROSSED_LOAN_HOLD_THREE_USER_CYCLE`
1. **Explanation**: Three users A, B, C and three books X, Y, Z such that A loans X and holds Y, B loans Y
   and holds Z, C loans Z and holds X — a length-3 alternating cycle, generalizing the existing
   `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` (length-2 cycle).
2. **Entities**: 3 users, 3 books.
3. **Relationships**: a cyclic alternation of loan/hold edges, length 3.
4. **Preconditions**: each loan/hold individually legal per R1/R2/R3; the cycle itself has no extra
   precondition.
5. **Actions/transitions**: 3 `createLoan` + 3 `createHold` calls arranged in the cycle.
6. **Evidence**: direct structural generalization of `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`'s own logic
   (seven_feature_evaluator.js:123-135, `checkCrossed`), which itself is grounded in R1/R2/R3.
7. **Fault-exposure rationale**: in principle could expose a fault specific to deeper cyclic dependency
   chains (e.g. a deadlock-detection or circular-reference bug that only manifests at cycle length ≥3) —
   but this is speculative, not evidenced by anything SUT-specific found in this phase.
8. **New information**: marginal over the existing 2-cycle feature.
9. **Potential redundancy — important finding**: Phase 6 (`final_optimization/phase_6_final_state_validation/`)
   already found the length-2 version adds **zero** measurable incremental fault-detection value over the
   retained 2-feature configuration, on real replay evidence. A length-3 cycle is strictly harder to reach
   (needs 3 of the 4 available users and 3 of the 4 available books to align in a specific cyclic pattern
   simultaneously) and there is no source-code reason to expect it would behave differently from its already
   zero-value 2-cycle parent. Listed for completeness (the brief asks the catalog to be systematic about
   category A), but this is the catalog's weakest candidate by prior evidence, not speculation.

### 13. `BOOK_RELOANED_TO_DIFFERENT_USER_AFTER_RETURN`
1. **Explanation**: Book X is loaned by user A, returned, then loaned by a **different** user B (the
   book-centric dual of the existing user-centric `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`).
2. **Entities**: 2 users, 1 book.
3. **Relationships**: loan(a,x) → deleted → loan(b,x), a≠b.
4. **Preconditions**: R2/R7.
5. **Actions/transitions**: `createLoan(a,x)`, `deleteLoan(a,x)`, `createLoan(b,x)`.
6. **Evidence**: same DAL mechanics as #8 (dal.js:132-145), viewed from the book side instead of the user
   side — direct structural dual.
7. **Fault-exposure rationale**: tests whether a book's loan history correctly resets between different
   borrowers (e.g., a SUT bug that retains the previous borrower's reference, or double-counts loan history
   per book rather than per pair).
8. **New information**: genuinely distinct from `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` — that feature
   tracks one user across different books; this tracks one book across different users. Neither implies the
   other.
9. **Potential redundancy**: moderate — plausible that whatever code path handles "loan id reuse after
   delete" is shared and symmetric in the SUT, in which case this adds little beyond the user-centric
   version; this is exactly the kind of claim that needs a real replay comparison before being asserted
   either way.

### 14. `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN`
1. **Explanation**: All `NUMBER_OF_BOOKS` (=4) books are simultaneously on loan (necessarily to 4 distinct
   users, by R1/R2) — the system's global loan-capacity ceiling.
2. **Entities**: all 4 users, all 4 books.
3. **Relationships**: 4 simultaneous loan edges forming a perfect matching between users and books.
4. **Preconditions**: R1, R2, satisfied simultaneously for every book.
5. **Actions/transitions**: 4 successful `createLoan` calls with all-distinct users and all-distinct books,
   none returned before the 4th succeeds.
6. **Evidence**: lib_stories.js:3-4 (`NUMBER_OF_USERS = NUMBER_OF_BOOKS = 4`) combined with R1/R2
   (dal.js:246-248) — this is the precise global boundary condition those two local constraints jointly
   imply at full population scale.
7. **Fault-exposure rationale**: a global saturation state is the single most natural place for a resource-
   accounting bug (off-by-one in a capacity counter, an incorrectly-cached "books available" aggregate, a
   race condition that only manifests when every slot is simultaneously occupied) to surface. None of the
   7 existing/candidate features reasons about the system as a whole — all are local to one book, one user,
   or one pair.
8. **New information**: the **only** candidate in this catalog operating at global/system scope rather than
   local entity or pair scope — a genuinely different granularity, not a scaled instance of an existing
   local feature.
9. **Potential redundancy/limitation**: reachability requires exact coordination of 4 independent loan
   creations without any intervening return — plausible but not certain within typical generated trace
   lengths; this is the catalog's highest-novelty candidate and is flagged accordingly in
   `FEATURE_COMPLEXITY_AND_PRIORITY.md`, with the caveat that its rarity should not be read as unimportant
   per the brief's own instruction.

### 15. `ALL_USERS_HOLD_SAME_BOOK`
1. **Explanation**: All 4 users simultaneously hold the identical single book.
2. **Entities**: all 4 users, 1 book.
3. **Relationships**: 4 simultaneous hold edges, all targeting the same book.
4. **Preconditions**: R3 only (no limit), scaled to full population.
5. **Actions/transitions**: 4 `createHold` calls, same `bookId`, 4 distinct `userId`s.
6. **Evidence**: direct scaling of `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`'s own mechanism (dal.js, R3) to the
   maximum population size.
7. **Fault-exposure rationale**: speculative beyond "more of the same" — no DAL evidence suggests the SUT
   treats hold-count=4 differently from hold-count=2 (no copy-count or hold-limit concept exists anywhere in
   the model, confirmed in `BUSINESS_RULE_INVENTORY.md`, explicit-absence section).
8. **New information**: minimal — a higher-cardinality instance of an already-implemented feature, not a
   new relational shape.
9. **Potential redundancy — explicit call-out**: this is very likely a **special case of**
   `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` rather than new information, per section 6's required overlap test;
   listed for catalog completeness and because the brief explicitly warns not to assume "rare implies
   unimportant" without checking, but the prior here leans toward redundant.

### 16. `ALL_BOOKS_HELD_BY_SAME_USER`
1. **Explanation**: One user simultaneously holds all 4 books. Dual of #15; scaled instance of #1.
2-6. Symmetric to #15, with user/book roles swapped.
7. **Fault-exposure rationale**: same caveat as #15 — speculative, no DAL evidence of a user-side hold cap.
8. **New information**: minimal, same reasoning as #15.
9. **Potential redundancy**: likely a special case of candidate #1 (`USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`),
   same call-out as #15.

### 17. `BOOK_WITH_THREE_OR_MORE_ACTIVE_HOLDS`
1. **Explanation**: Raises `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`'s threshold from 2 to 3.
2-6. Identical mechanics to the existing feature (dal.js, R3), different threshold constant.
7. **Fault-exposure rationale**: could matter only if the SUT has some internal array/list implementation
   with a small fixed capacity that silently breaks past a specific count — no evidence either way.
8. **New information**: none beyond threshold.
9. **Potential redundancy**: explicitly a special case of the already-implemented `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`
   per section 6's test — included to make the "don't confuse rarity with importance" point concrete:
   this candidate is *rarer* than the existing feature but is judged **not more important**, precisely
   because nothing in the source code suggests the threshold itself is business-meaningful.

### 18. `SIMULTANEOUS_LOAN_REJECTION_WHILE_HOLD_EXISTS_SAME_PAIR`
1. **Explanation**: A loan request for pair (u,b) is rejected (because the book or user already has a loan
   elsewhere) at a moment when a hold **also** already exists for the identical pair (u,b).
2. **Entities**: 1 user, 1 book (plus whichever other user/book holds the blocking loan).
3. **Relationships**: hold(u,b) active; a loan(u, b') or loan(u', b) exists elsewhere, causing
   `tryToCreateLoanAndExpectError(u,b)`.
4. **Preconditions**: `LOAN_AND_HOLD_SAME_PAIR`'s hold half, plus `LOAN_BLOCKED`'s rejection condition,
   co-occurring.
5. **Actions/transitions**: create the blocking loan elsewhere, create hold(u,b), then attempt loan(u,b)
   and expect rejection.
6. **Evidence**: dal.js:242-248, 390-402 — both predicates are independently well-evidenced; this candidate
   is their conjunction.
7. **Fault-exposure rationale**: speculative — no source evidence suggests the rejection path behaves any
   differently in the presence of an unrelated hold on the same pair, since `UserBook.CannotCreateLoan`
   (dal.js:250-251) does not reference hold state at all.
8. **New information**: low — essentially the logical AND of two already-tracked conditions
   (`LOAN_BLOCKED` ∧ `LOAN_AND_HOLD_SAME_PAIR`'s hold-only precondition).
9. **Potential redundancy**: high — likely well-approximated by co-occurrence of two existing features
   rather than carrying independent information; weakest-evidenced candidate alongside #12 and #17.
