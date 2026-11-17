# Phase 15 Stage 15A — Mutant Design Audit

All investigation below was done by reading `library/sut/sut.py`, `library/provengo/spec/js/{dal,interfaces.library}.js`, and `library/provengo/meta-spec/tests/mutation_pilot/mutant_m{1..5}_*.py` directly, and by live smoke-testing against real SUT instances. No ranking/selection outcome was consulted before a mutant was accepted or rejected.

## 1. Existing mutants M1–M5 (mutation_pilot/, inherited, NOT modified)

| ID | Defect | Code location | Family |
|---|---|---|---|
| M1 | Loan-overflow: per-user loan cap removed | `add_loan`, sut.py:262-263 | loan-exclusivity |
| M2 | Delete user despite active hold | `delete_user`, sut.py:157-160 | hold-vs-loan delete-guard |
| M3 | Delete book despite active hold | `delete_book`, sut.py:210-213 | hold-vs-loan delete-guard (twin of M2) |
| M4 | Incorrect hold-cap added to `add_hold` | sut.py:326-348 | hold-multiplicity |
| M5 | Loan created referencing nonexistent book | `add_loan`, sut.py:259-260 | referential integrity (create) |

M2/M3 are explicitly one family (same invariant, user-side/book-side twins), per the mutation_pilot's own docstrings and this project's established precedent. So M1–M5 = **4 distinct historical families**: {M1}, {M2,M3}, {M4}, {M5}.

Per Phase 15 task Section 20/21, M1–M5 are used **only as labeled, non-independent, exploratory secondary diagnostics** in this phase — never folded into the primary `D_family`/`Delta` metric, because they have already been examined extensively in Phases 10B–13 and because M1's own defect family was historically motivated by a real regression (`b931015`), a circularity flagged since Phase 6.

## 2. Candidates investigated for Stage 15A (new, independent families)

Investigation areas scanned directly in `sut.py`: CRUD validation, referential integrity, entity lifecycle, deletion constraints, query/filtering, loan/hold interaction, parameter handling, state consistency (all areas listed in the Phase 15 task's Section 5).

### 2.1 Accepted: N1 — entity creation accepts an empty required field

- **Location:** `add_book`, sut.py:188-190 (title `== ""` disjunct removed; `add_user`'s `name == ""` twin exists but is NOT separately counted — same invariant, same relationship M2/M3 have to each other).
- **Business rule violated:** "title must be a non-empty string."
- **Independence:** targets CREATE-time field validation, a functional area untouched by any of M1–M5 (all of which govern relationships between *already-existing* entities).
- **Reachability:** `interfaces.library.js`'s `createBook`/`tryToCreateBookWithBadParametersAndExpectError` already include a `{"title": ""}` negative-test variant expecting 400 — part of the *existing* generated story repertoire, no new generator behavior needed.
- **Validation performed:**
  - Direct curl smoke test against reference (port 23250, returns 400) and mutant (port 23256, returns 201) — confirmed divergent, all other behavior (non-empty title, non-string title) unchanged.
  - Full semantic diff against `sut.py`: confirmed the *only* functional change is the one `if` condition in `add_book`; every other function byte-identical modulo an incidental type-annotation quoting style difference (`tuple[...]` vs `"tuple[...]"`, functionally inert).
  - Full-trace replay (`replay_driver.replay_full_trace`) of a real generated trace (smoke pool trace 0) against reference: 0/71 expectation mismatches. Against N1 mutant: exactly 1 mismatch, at the empty-title creation event (expected 400, got 201) — everything else in the same 80-event trace matches.
  - **Empirical frequency:** the empty-title creation event appears in 9 of 10 traces in the first diagnostic smoke batch (`diagnostic/smoke_traces.json`). This is a **known limitation, disclosed up front**: N1 is a near-saturating defect family (see Section 5 of the frozen protocol) — almost any trace contains it, so it is likely to be detected by nearly any 5-trace ensemble regardless of selection strategy. Accepted anyway because it is the only new family that cleared both independence and reachability bars with high confidence; its near-saturation is reported as a predeclared caveat, not discovered after the fact.
- **Status: ACCEPTED, frozen, primary defect family for Stage 15B.**

### 2.2 Investigated and rejected: N2 — `delete_loan` claims success but does not remove the record

- **Location:** `delete_loan`, sut.py:292 (the `loans = [...]` reassignment that performs the removal, deleted).
- **Business rule violated:** a 200-status delete response implies the record is actually gone (state-consistency / entity-lifecycle, explicitly an investigation area in the task).
- **Independence:** genuinely distinct from all of M1-M5/N1 — not a business-rule-guard defect at all, but an operation-effect defect.
- **Oracle-observability finding (important, generalizes beyond N2):** confirmed by reading every `readSutList`/list-search caller in `interfaces.library.js` that **every list/search-returning check in this project's oracle infrastructure validates only the HTTP status code, never response body content** (reconfirmed directly: `interfaces.library.js:388`'s own comment, "Checking the list's contents would need a REST callback"). This means N2's defect is NOT directly visible in `delete_loan`'s own response or in any list endpoint. It is only indirectly observable through a natural follow-up action: the model's own `deleteLoan`/`createLoan` bthreads update the DAL's local state **optimistically** (confirmed: `dal.js:190`, `deleteLoanEntity` fires the instant the model's own event is chosen, never from a live SUT response), so the DAL believes `UserBook.CanCreateLoan` becomes true again immediately after a delete and will naturally attempt to re-create the same loan — which the reference accepts (201) and N2 would wrongly reject (400, since the record secretly persists).
- **Direct smoke test (port 23250 vs 23257):** confirmed exactly as predicted — reference: create→201, delete→200, recreate→201; N2 mutant: create→201, delete→200, recreate→**400**. The defect is real and detectable in principle.
- **Empirical reachability check (required before acceptance, Section 7/8):** scanned 25 diagnostic smoke traces (`diagnostic/smoke_traces.json` + `diagnostic/smoke_traces_batch2.json`, generated against the live reference SUT). Found only 5 genuinely successful (200-status) loan-deletions across all 25 traces, and **0 of the 5** were followed anywhere later in the same trace by a recreate of the exact same (user, book) pair before the trace ended. Two occurred very close to the max-length-80 truncation point (consistent with this project's known end-of-trace truncation effect); two others had more room left in the trace and still did not retrigger, suggesting the retry is simply a low-probability branch among many competing actions at each step, not merely a truncation artifact.
- **Classification (Section 8): valid business defect — API-observable in principle — reachable through the existing generator (confirmed: the precondition, a successful delete, does occur) — but NOT empirically confirmed to produce the divergence-revealing follow-up action within the frozen generation budget (0/5 opportunities realized in 25 traces).**
- **Status: REJECTED from the primary experiment** per Section 8's explicit instruction not to include a candidate requiring new generation behavior (here: a higher retry probability than the model naturally exhibits) without independently justifying and freezing that change first — out of scope for this phase. Not deleted; implementation kept in this directory as a documented, validated-but-rare artifact, excluded from Stage 15B.

### 2.3 Investigated and rejected: N3 — hold deletion incorrectly blocked by an unrelated active loan

- **Location:** `delete_hold`, sut.py:359-362 (an unjustified `any(loan.get("bookId")==target.get("bookId") ...)` restriction added).
- **Business rule violated:** the reference's `delete_hold` never reads `loans` at all — hold deletion is unconditional once the hold exists. N3 asks whether that absence of a loan-check is load-bearing.
- **Independence:** distinct direction (an added restriction, like M4, but on hold *deletion* rather than hold *creation*) and distinct entity (hold deletion, not book/user deletion as in M2/M3) — not a reordering of any existing family.
- **Direct smoke test (port 23250 vs 23258):** confirmed exactly as predicted (reference: delete succeeds, 200; N3 mutant: delete rejected, 400) when a hold is deleted while its book has an unrelated active loan from a different user.
- **Empirical reachability check:** scanned the same 25-trace diagnostic pool for "a successful hold-delete whose book had an active loan at that moment" using ground-truth state tracking (not the live markers). Found only **3 successful hold-delete events total** across all 25 traces, and in **0 of the 3** did the book have an active loan at that moment.
- **Classification: valid business defect — API-observable — reachable through the existing generator in principle (confirmed via direct smoke test) — but the necessary conjunction of two independently-rare conditions (a successful hold-delete AND a concurrently-active loan on that same book) was not observed even once in 25 traces.**
- **Status: REJECTED from the primary experiment**, same reasoning as N2. Implementation kept, documented, excluded from Stage 15B.

### 2.4 Considered and rejected without implementation

- **Hold-side referential-integrity twin of M5** (hold referencing a nonexistent user/book): same underlying invariant as M5 applied to a different relationship type, the same relationship M2/M3 have to each other — would not count as independent. Not implemented.
- **`search_loans`'s combined userId+bookId filter (AND vs. OR) and any `q`-based substring-search logic bug** (`search_books`/`search_users`/`search_holds`): confirmed unobservable by the existing oracle infrastructure — these endpoints' responses are never checked for content (same systemic finding as N2's Section 2.2), and unlike N2/N3, no natural follow-up action's status code depends on a GET's result (reads have no side effect to later diverge on). Not implemented.
- **`sut.py:266-267`'s dead "loan already exists for this exact pair" check**: confirmed in Phase 14 Stage A to be unreachable (checks 262-263/264-265 always fire first for an identical pair). Removing it would be a **provably equivalent mutant** (zero observable effect) — reconfirmed here, not implemented.
- **`delete_user`/`delete_book`'s not-found-vs-blocked check ordering** (inconsistent between the two functions): shown to be unobservable given the SUT's random/never-reused id scheme (a nonexistent id can never coincide with a real loan/hold reference) — equivalent mutant, not implemented.
- **`parse_positive_int`'s bool-exclusion check removal**: shown to produce the *same* final status code in every reachable case (ids are 6-digit random numbers, so `True`→`1` never collides with a real entity) — equivalent mutant in practice, not implemented.

## 3. Summary

**Primary defect family for Stage 15B: {N1} only.** This is a materially thinner primary signal than hoped (a single, near-saturating family), and is reported as such rather than padded with N2/N3, both of which are real, validated defects that failed the empirical reachability-within-budget bar rather than the business-validity or oracle-observability bars. This outcome — more candidates investigated than accepted — is treated as a legitimate, disclosed limitation per the task's own Section 6/8 instructions, not a shortfall to be hidden.

**Secondary, exploratory, clearly non-independent diagnostics: {M1}, {M2,M3}, {M4}, {M5}** (4 historical families, reused unmodified from `mutation_pilot/`), reported separately per Section 20 and never mixed into the primary `Delta` metric.
