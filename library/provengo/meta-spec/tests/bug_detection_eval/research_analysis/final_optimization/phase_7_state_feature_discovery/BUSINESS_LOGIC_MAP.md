# Business Logic Map — Phase 7

## Scope and which model this covers

This repo has two Provengo trees under `library/`: `library/provengo/` and `library/booking_provengo/`
(both untracked in git). Every prior phase of this research campaign (audits, ranking-framework-improvements,
final_optimization Phases 1-6) reads and writes under `library/provengo/meta-spec/tests/bug_detection_eval/...`,
and `library/provengo/meta-spec/ensemble-code.js` is the file containing the production ranking functions and
CTD logic referenced throughout. **`library/provengo/` is confirmed as Gera's active model for this research.**
`library/booking_provengo/` is a separate, unrelated tree (own `dal.booking.js`, own `phase23_evaluation` test
directory) and is out of scope for this phase; it was not read beyond listing its directory structure.

Source files read for this phase (all protected, read-only):
- `library/provengo/spec/js/dal.js` (254 lines) — entities, effects, queries.
- `library/provengo/spec/js/lib_stories.js` (510 lines) — story behavior, verification b-threads, the 5
  existing State Feature marker b-threads.
- `library/provengo/spec/js/interfaces.library.js` (627 lines) — REST actions, preconditions as expressed
  in expected response codes, EventSets.
- `library/provengo/meta-spec/tests/bug_detection_eval/real_fault_detection_sprint/src/seven_feature_evaluator.js`
  (253 lines) — the corrected standalone implementation of the 2 previously-developed candidate features,
  used as the authoritative "verified corrected semantics" per brief section 6.

## Entities

| Entity | Identity key (dal.js) | Created by | Deleted by | Notes |
|---|---|---|---|---|
| `book` | `"book:" + id` (dal.js:11-13) | `createBookEntity` (86-98) | `deleteBookEntity` (100-107) | id is the story's logical id 1..4, never the SUT id |
| `user` | `"user:" + id` (15-17) | `createUserEntity` (109-121) | `deleteUserEntity` (123-130) | logical id 1..4 |
| `loan` | `"loan:" + userId + ":" + bookId` (19-21) | `createLoanEntity` (132-139) | `deleteLoanEntity` (141-145) | **no id of its own** — identity is the (user,book) pair itself |
| `hold` | `"hold:" + id` (23-25) | `createHoldEntity` (158-170) | `deleteHoldEntity` (172-176) | `id` assigned by the story (`holdIdFor`, lib_stories.js:21-24), not derived from (user,book) |
| `user-book` | `"user-book:" + userId + ":" + bookId` (27-29) | `createUserBook` (54-60), fired for every existing user×book pair whenever a user or book is created (94-98, 117-120) | never explicitly deleted; cascaded away only when its book or user is deleted (104, 127) | the full user×book cross product always exists as long as both sides exist |
| `hold-record` | `"hold-record:" + userId + ":" + bookId + ":" + occurrence` (166-169) | `createHoldEntity`, alongside the `hold` it accompanies | **never removed** | bookkeeping only — used to compute a fresh hold id per pair, no registered query reads it (dal.js:147-151) |

`NUMBER_OF_USERS = NUMBER_OF_BOOKS = 4` (lib_stories.js:3-4) — all users and books are created once, at the
start of a trace, by plain (non-`ctx`) b-threads (`createUsers`/`createBooks`, 259-269) that are never
re-entered. **There is no path in this model to recreate a book or user after it has been deleted** — the
only way a `book`/`user` row comes into existence is these two startup b-threads. This matters directly for
Phase 7 candidate feasibility (see `STATE_FEATURE_CANDIDATE_CATALOG.md`).

## Core constraints (the actual eligibility rules, verbatim from the DAL)

1. **Loan mutual exclusivity (dal.js:246-248, `UserBook.CanCreateLoan`)**:
   ```
   e.type === 'user-book' && !hasLoanForUser(e.userid) && !hasLoanForBook(e.bookid)
   ```
   A new loan is only reachable when **neither** side already has one. Consequence: at any moment, a given
   user has **at most one** active loan (over all books), and a given book has **at most one** active loan
   (over all users). This is the single most important invariant in the model.

2. **Holds are unconstrained (dal.js:242-244, `UserBook.CanCreateHold`)**:
   ```
   e.type === 'user-book'
   ```
   No check at all — not against existing holds on the same book, not against existing holds by the same
   user, not against an existing loan on the same pair. The DAL places **zero** uniqueness or exclusivity
   constraint on holds. Confirmed by re-reading `createHoldEntity` (158-170): the only de-duplication is
   `entityExists('Hold.All', holdId(data.id))`, keyed by the hold's own assigned id, never by (user,book).

3. **Deletion is blocked symmetrically by loans and by holds, with OR semantics (dal.js:218-219, 238-239)**:
   ```
   Book.CanDelete:  e.type==='book' && !hasLoanForBook(e.bookid) && !hasHoldForBook(e.bookid)
   User.CanDelete:  e.type==='user' && !hasLoanForUser(e.userid) && !hasHoldForUser(e.userid)
   ```
   Either relation alone is sufficient to block a delete; both relations must be clear simultaneously for
   the delete to become legal. (See candidate #5 in the catalog for why this disjunction is a classic
   fault-injection target: an implementation that uses AND instead of OR — or vice-versa in the inverted
   form — produces observably different behavior only when exactly one of the two relations is present
   alone, which is why pairing "blocked by loan only" / "blocked by hold only" / "blocked by both" traces
   matters.)

4. **Deletion cascades (dal.js:100-107, 123-130)**: deleting a book removes its `user-book`, `loan`, and
   `hold` rows; deleting a user does the same from the other side. Since rule 3 already guarantees no
   loan/hold exists at the moment a delete succeeds, these cascades are in practice always no-ops on
   `loan`/`hold` — they exist to clean up the always-present `user-book` rows.

5. **Re-loaning a book/re-borrowing by a user is permitted after return**: `deleteLoanEntity` fully removes
   the `loan` row (141-145), and `UserBook.CanCreateLoan`'s only test is *current* absence of a loan — it
   has no memory of history. So the **same** user can re-loan the **same** book they just returned, the same
   user can loan a **different** book, and a **different** user can loan the book that was just returned.
   All three are distinct business scenarios and only one (different user, different book — i.e.
   `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`) is currently captured as a State Feature.

6. **Holds can be re-created on the same pair after cancellation, and the DAL does not prevent two
   simultaneously-active holds on the same (user,book) pair.** `holdsCreatedFor` (147-156) counts
   `hold-record` entities (never removed) to hand out a fresh id per occurrence — the explicit purpose,
   per its own comment, is letting "an id never repeat even when a pair holds again after a cancellation."
   Nothing in the DAL's `Hold.All` query or `createHoldEntity`'s dedup check would reject a **second**,
   concurrently active hold on the same pair while the first is still open; whether this is actually
   reachable in a generated trace depends on the story layer (see `createHold`'s trigger condition below),
   not on any DAL-level rule forbidding it.

## Story-layer behavior (lib_stories.js)

- `createLoan` (278-280) is offered for every `UserBook.CanCreateLoan` entity — fires once per pair whenever
  that pair becomes eligible.
- `createHold` (282-284) is offered for every `UserBook.CanCreateHold` entity, i.e. for every (user,book)
  pair unconditionally, as soon as it exists — not gated on any hold/loan state.
- `deleteUser`/`deleteBook`/`deleteLoan`/`deleteHold` (299-313) are offered as soon as their precondition
  query is non-empty: the model comment at 292-297 explicitly notes the sampler is "eager to delete" and
  that this is handled by sampler *weighting*, not by changing the model — i.e. the model intentionally
  keeps deletion reachable at every opportunity, including early.
- The 5 existing State Feature markers are emitted by dedicated `ctx.bthread`s added purely for ranking
  purposes (365-480), each reusing the DAL's own queries rather than re-implementing business rules; each
  fires **at most once per trace** (`markStateFeatureOnce`, 381-385, backed by a `ConcurrentHashMap`).
  Their exact logic (confirmed from source, not names):
  - `LOAN_BLOCKED` (388-416): a loan attempt is blocked, and the block is resolved to be "by user", "by
    book", or "by both" — but **all three sub-conditions mark the identical feature name**; the three-way
    distinction exists in code (viaUser/viaBook) but is **not** exposed as 3 separate markers today.
  - `BOOK_LOANED_WITH_ACTIVE_HOLD` (418-425): a book simultaneously has an active loan and an active hold,
    regardless of whether the holder and the loaner are the same user or different, and regardless of
    which came first in time.
  - `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (427-433): a book has **2 or more** simultaneous active holds
    (threshold of exactly 2, not parameterized elsewhere).
  - `LOAN_AND_HOLD_SAME_PAIR` (435-454): the *same* (user,book) pair has both an active loan and an active
    hold at once.
  - `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (456-480): one user has an active loan on book X and a
    simultaneous active hold on a **different** book Y.

## Interface layer (interfaces.library.js) — actions and their real preconditions

Every action sends exactly one REST request and declares its own `expectedResponseCodes` (used by the
corrected feature evaluator's `expectsSuccess` gate — see `EXISTING_FEATURE_OVERLAP_ANALYSIS.md`). Actions
confirmed from source:

| Action | Route | Success code | Rejection code(s) used | Rejection reasons actually modeled |
|---|---|---|---|---|
| `createBook`/`createUser` | POST /books, /users | 201 | — | none (always succeeds; no precondition) |
| `createLoan` | POST /loans | 201 | 400 | book or reader already has a loan; nonexistent/deleted user or book (441-489) |
| `createHold` | POST /holds | 201 | 400 | nonexistent/deleted user or book only (546-588) — **no business-rule rejection reason exists for holds at all**, confirming rule 2 above at the interface layer too |
| `deleteBook`/`deleteUser` | DELETE /books/{id}, /users/{id} | 200 | 400, 404 | 400 = "on loan or on hold" (one combined reason string, not split by which); 404 = already deleted / never existed |
| `deleteLoan` | DELETE /loans/{userId}/{bookId} | 200 | 404 | already returned / never existed |
| `deleteHold` | DELETE /holds/{id} | 200 | 404 | already cancelled / never existed |

Notably, `tryToCreateLoanAndExpectError` (466-468) carries one combined human-readable reason ("the book or
the reader already has a loan") for both of `LOAN_BLOCKED`'s via-user/via-book/via-both cases — the model
does not distinguish them at the interface/event level either, only internally in the DAL predicate.

## CTD layer (ensemble-code.js, read-only, not modified)

The 26-unit CTD universe (`library/provengo/meta-spec/ensemble-code.js`, CTD section ~lines 84-380) classifies
parameter-level combinations of action type × id-validity-class (fresh/existing/deleted/nonexistent) for the
same actions documented above; it operates purely on individual request parameters and does not encode any
cross-action/relational business state. It is therefore a different axis of coverage from State Features
(which are exactly about such relational/temporal state) and was not a source of new candidates for this
phase — confirmed by inspection, not merely assumed from the name.
