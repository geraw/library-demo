# State Feature Validation

Scope: re-verify the prior sprint's claimed fix to `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`
against the actual DAL (`library/provengo/spec/js/dal.js`), not against that sprint's own report
of itself — per the brief's explicit instruction. The original five State Features and the
original DAL were not touched, read-only throughout.

## What the DAL actually enforces

Read directly, not inferred:

- `hasLoanForUser(userId)` (`dal.js`, `Loan.All` query filtered by `userid`) is a boolean
  existence check — the loan-creation business rule elsewhere in the model uses this to gate a
  second concurrent loan for the same user. **A user has at most one active loan at a time.**
- `createLoanEntity`/`deleteLoanEntity` insert/remove exactly one `loan` entity keyed by
  `loanId(userId, bookId)` — a 1:1, no-hidden-state mapping between "a loan event happened" and
  "the Loan entity exists."

## What the evaluator (`real_fault_detection_sprint/src/seven_feature_evaluator.js`) models

`activeLoans: Map<userId, bookId>` — exactly one entry per user, matching the one-active-loan
invariant above. On `DELETE /loans/*` success, the entry is removed and the (userId,bookId) pair
is recorded as returned. On `POST /loans` success, `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`
fires only if (a) this user has returned a loan before (`everReturned`) AND (b) the book now
being loaned is not one this same user has loaned before, ever (`loanedBooksByUser`, a
per-user Set, not just "not the one just returned").

## Verdict

**CONFIRMED**: the evaluator's model matches the DAL's actual loan lifecycle exactly — no
hidden state the DAL tracks that the evaluator ignores, and no state the evaluator invents that
the DAL doesn't have. The fix's semantics (require a genuinely *different* book, checked against
the user's entire loan history, not merely "not the single book just returned") is the correct
reading of the feature's own name given this DAL, and is consistent with the one-active-loan
invariant that makes "return" and "reloan" well-defined single events per user. No further
change made — the brief's instruction is to verify and correct only where a real inconsistency is
found, and preserve the original DAL and the original five features regardless; neither was
touched.

## What this check does not establish

This confirms **feature correctness** (the fixed definition computes what its name promises,
given this DAL) — it says nothing about **feature discrimination or fault-detection value**,
which remain exactly where the second prior audit left them: `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`
occurred in 31.8% of the one independent pool checked and `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`'s
own occurrence rate was not re-measured in this pass (out of scope; it was already measured in the
second prior audit). No fault-detection claim is made for either feature here.
