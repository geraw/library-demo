# Stage 3.7, Decision 4/5: State-Feature Observability for Generator-Produced Traces

## Headline finding

The prior Stage 3.7 proposal's pessimistic assumption was **wrong**. All five ORIGINAL state
features (`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`,
`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) **can be faithfully
reconstructed from REST events alone**, without touching the original Provengo model and without
fabricating marker events. A hand-built, pure-REST generator trace no longer has to score zero on
all five by construction — that was an artifact of using the wrong detector (the marker-based one),
not a real information gap.

## What was done

1. Read the real marker-emission source directly: `library/provengo/spec/js/lib_stories.js:388-470`
   (read-only, not modified). Each of the five features turns out to be emitted by a dedicated
   bthread firing on a `Loan.All`/`Hold.All`/`UserBook.CannotCreateLoan` DAL event, checking a
   simple relational predicate over the **currently active** loans/holds. None of the five actually
   depends on anything a REST event stream can't see — the original implementation just happened to
   use markers for convenience, reusing the DAL's own queries, not because REST data is insufficient.
2. Wrote `scripts/reconstruct_original5_from_rest.py`: a pure-Python, REST-event-only
   reconstruction of all five predicates, reusing the relationship-tracking pattern this campaign
   already established in Phase 8's `reachability_scan.py` (4 of 5 predicates were in fact already
   written there for a different purpose — overlap cross-referencing — just never validated against
   real marker ground truth).
3. Wrote `scripts/extract_marker_ground_truth.js` (same vm-sandbox technique as
   `extract_pool_features.js`, reusing the real unmodified `ensemble-code.js`) to get real marker
   ground truth per trace.
4. Wrote `scripts/validate_reconstruction_against_markers.py` and ran it across **110 real traces**
   from 11 real pools spanning four different generation campaigns (`ranking_framework_v4`,
   `ranking_framework_v5`, `phase_4_final_validation`, `phase_6_final_state_validation`).

## Empirical validation result (final, after fixing three real bugs found along the way)

| Feature | Agreement rate (110 traces) |
|---|---|
| `LOAN_BLOCKED` | **100.0%** |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | **100.0%** |
| `LOAN_AND_HOLD_SAME_PAIR` | **100.0%** |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | **100.0%** |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 98.2% (2/110) — see below |

Raw results: `data/stage_3_7_reconstruction_validation.json`.

### Three real bugs found and fixed during validation (disclosed, not hidden)

1. **Exact-pair duplicate attempts.** A rejected re-attempt to create a loan that already exists
   for that exact (user,book) pair was initially mis-classified as "blocked by competing state."
   Fixed by adding the same early-return guard `lib_stories.js` itself uses
   (`entityExists(Loan.All, loanId(u,b))`).
2. **Unguarded DELETE handling.** The first draft removed an entity from `active_loans`/
   `active_holds` on ANY `DELETE /loans/.../.`  or `DELETE /holds/{id}` event, including **rejected**
   ones (e.g. "delete Loan X/Y is rejected because the loan no longer exists," which real traces
   generate constantly as negative tests). This silently wiped out a *different*, still-active
   relationship that happened to share a user id. Fixed by gating every DELETE on `expectedResponseCodes`
   succeeding, exactly like every POST handler already did.
3. **`LOAN_BLOCKED`'s real trigger is reactive, not attempt-based.** The marker fired in a real
   trace the instant the *first* loan was ever created, with **zero** rejected-loan REST events
   anywhere in the trace. Root cause: `UserBook.CannotCreateLoan` is a *derived* relation recomputed
   over **every currently-existing** (user, book) pair — not only pairs someone actually tried. As
   soon as one loan (u0,b0) exists, any other existing user instantly forms a blocked pair with b0,
   and any other existing book instantly forms a blocked pair with u0 — and `markLoanBlockedSubConditions`
   fires on *new entities joining this derived set*, which includes a brand-new user or book being
   created, not only a rejected creation attempt. The final implementation re-checks this condition
   on every successful loan creation **and** every successful user/book creation.

### The one residual disagreement, explained (not a reconstruction defect)

Both of the 2 `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` disagreements are traces of **exactly 80
events** — the `--max-length 80` cap confirmed in Phase 4's generation command — whose **very last
event** is the successful loan/hold creation that would trigger the marker. The marker itself is a
*separate, trailing* event; the real sampling run was truncated at the length cap before that
trailing marker could be recorded. The REST reconstruction, needing only the triggering REST event
itself (not a following marker), correctly detects the true state-feature value. **The REST
reconstruction is, in this edge case, more complete than the production marker-based detector, not
less** — a genuinely interesting side-finding, not a weakness to paper over.

## Consequence for the generator design

Decision 5 ("do not silently assign `false` when information is unavailable") is satisfied by
construction: there is no remaining case where the original five features are genuinely
unobservable from a REST-only generator trace. `reconstruct_original5_from_rest.py` should be wired
into the evaluation path specifically for generator-produced traces (B2/B3 and any future ones),
replacing the structurally-zeroed reading the marker-based detector would otherwise give them.
Applied to the actual validated candidates:

| Trace | LOAN_BLOCKED | BOOK_LOANED_WITH_ACTIVE_HOLD | LOAN_AND_HOLD_SAME_PAIR | BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS |
|---|---|---|---|---|---|
| B3 (`b3_deferred_repair_candidate_trace.json`) | True | True | True | False | True |
| B2 (`b2_three_book_chain_candidate_trace.json`, newly built — see below) | True | True | False | False | False |

Neither trace is "worth zero" on the original state features, as the earlier proposal assumed —
B3's genuinely hits 4 of 5.

## A second, unplanned finding: the B2 fixture was never actually replayable

While building the parameterized generators, discovered that the only existing B2 trace artifact
(`test_b2_generalized.py::build_trace()`) was explicitly built as a **finder-validation fixture
only** — it has no `POST /users` or `POST /books` events at all, so it could never be fed through
a real replay/pool pipeline, unlike B3's `candidate_trace.json`. Built the missing real, replayable
equivalent: `data/b2_three_book_chain_candidate_trace.json`, directly transcribing the already-live-
SUT-validated 17-action sequence from `b2_three_book_chain.py::run_b2_three_book_chain` into the
same bare `{"data": {...}}` REST-event schema B3 already uses. Verified it independently finds
exactly 1 real candidate via the real, unmodified `b2_generalized_adapter.py::find_b2_chain_candidates`,
matching the already-validated live-SUT result (`owner=USER1, deleted_book=BOOK1,
surviving_book=BOOK2`).
