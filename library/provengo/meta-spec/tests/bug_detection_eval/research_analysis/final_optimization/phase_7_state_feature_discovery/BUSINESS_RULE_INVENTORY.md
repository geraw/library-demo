# Business Rule Inventory — Phase 7

Every rule below is quoted or paraphrased directly from `dal.js`/`interfaces.library.js`; none is inferred
from a report or from entity/feature names.

| # | Rule | Source | Currently covered by a State Feature? |
|---|---|---|---|
| R1 | A user may hold at most one active loan, across all books, at a time. | dal.js:247 `!hasLoanForUser` | Indirectly, via `LOAN_BLOCKED` (the rejection), not as a positive feature |
| R2 | A book may be on loan to at most one user at a time. | dal.js:247 `!hasLoanForBook` | Same as R1 |
| R3 | A hold has no exclusivity constraint of any kind — not per book, not per user, not per pair. | dal.js:242-244 | Positively exploited by `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`, `LOAN_AND_HOLD_SAME_PAIR` — but the *same-pair-double-hold* corner of this rule is untested (candidate #2) |
| R4 | A book cannot be deleted while it has any loan OR any hold. | dal.js:218-219 | Exercised as a rejection check on every trace (lib_stories.js:151-157), but the *disjunction itself* (loan-only vs hold-only vs both) is not a distinguished State Feature (candidate #5) |
| R5 | A user cannot be deleted while they have any loan OR any hold. | dal.js:238-239 | Same gap as R4, user side |
| R6 | Deleting a book/user cascades deletion of its `user-book`, `loan`, `hold` rows. | dal.js:100-107, 123-130 | Not a reachable scenario in practice (R4/R5 already guarantee the loan/hold sets are empty before a delete can succeed) |
| R7 | A returned loan's pair, user, or book may all loan again — no history is kept beyond current existence. | dal.js:141-145, 246-248 (no negative check referencing past loans) | Only the "different book" sub-case is covered (`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`); same-book re-loan (candidate #8) and book-centric reloan-by-different-user (candidate #13) are not |
| R8 | A cancelled hold's pair may hold again; the id-assignment scheme explicitly anticipates this ("an id never repeats even when a pair holds again after a cancellation", lib_stories.js:16) | lib_stories.js:21-24, dal.js:147-156 | Not covered (candidate #11) |
| R9 | Books and users are created once at trace start (ids 1..4) and never recreated after deletion — there is no "recreate after delete" path in this model's story layer. | lib_stories.js:259-269 (plain, non-repeating b-threads) | N/A — ruled OUT as infeasible; flagged explicitly so no candidate is proposed for it |
| R10 | A loan rejection's exact cause (blocked by user / by book / by both) is computed in the DAL (`markLoanBlockedSubConditions`, lib_stories.js:390-402) but collapsed into one feature name and one rejection-reason string at the interface layer. | lib_stories.js:390-416, interfaces.library.js:466-468 | Partially — the computation exists but the 3-way distinction is not surfaced as 3 features |
| R11 | Holds carry no queue/priority/position concept — the DAL models holds as an unordered set, nothing more. | absence of any ordering field anywhere in dal.js | Rules OUT any "hold queue position" style feature as unsupported by the actual model |
| R12 | The system-wide ceiling is `NUMBER_OF_USERS = NUMBER_OF_BOOKS = 4` (lib_stories.js:3-4); full utilization (all 4 books simultaneously on loan, necessarily to 4 distinct users by R1/R2) is a reachable but extreme global state. | lib_stories.js:3-4 + R1/R2 | Not covered by any existing feature, which are all local (single book/user/pair), not global (candidate #14) |

## Rules explicitly confirmed absent (do not propose features assuming they exist)

- No rule limits the *total* number of books a user may loan over the trace's history (only the *current*
  single-loan constraint, R1).
- No rule treats a hold differently depending on whether the held book is currently on loan or currently
  free (R3's "no constraint at all" applies uniformly) — this absence is itself the basis for candidate #3/#4,
  not a reason to assume such a distinction is modeled.
- No rule reuses a deleted book's or user's logical id (R9) — ruling out any entity-id-reuse-after-delete
  style feature as unreachable in this model's current story structure.
- No rule orders or prioritizes concurrent holds on the same book (R11).
