# Phase 17 Section 11 — Independent Defect-Family Candidate Catalog

Per the task's explicit limit: this is a **catalog and independence review only**. None
of C1-C3 below are implemented as full mutant SUT copies in this phase — that would be
"a large mutant collection without first reviewing its independence and validity,"
which Section 11 disallows. All three are grounded directly in `sut.py`/
`interfaces.library.js` code citations, not speculation, and none was selected because
it would favor Method S or Method B — none references either feature set at all.

## C1 — `GET /loans` combined `userId`+`bookId` filter: AND vs. OR semantics

- **Violated invariant:** a loans search filtered by both `userId` and `bookId` must
  return only loans matching **both** (the reference implements this as sequential
  list-comprehension narrowing — AND — confirmed `sut.py:316-320`: `results = loans`,
  then narrowed by `userId` if present, then narrowed again by `bookId` if present).
- **Affected operation:** `GET /loans?userId=<X>&bookId=<Y>`.
- **Required precondition:** at least 2 loans exist such that one matches `userId=X`
  only and another matches `bookId=Y` only (no single loan satisfies both) — i.e. the
  two single-field filter sets are non-identical and non-empty.
- **Trigger:** issuing the combined-filter GET request.
- **Expected divergence:** reference returns the (possibly empty) intersection; an
  AND→OR mutant (e.g. swapping `results = [r for r in results if ...]` sequential
  narrowing for a union of the two single-filter result sets) returns a strict superset
  whenever the two single-filter sets differ.
- **Oracle requirement:** **not coverable by this phase's `CONTRACT_AWARE` mode as
  built.** Every item in either response is individually well-shaped (`{id, userId,
  bookId}`, all correctly typed) — this is a pure item-*count*/*membership* defect, which
  requires either (a) a trace-level invariant check ("the combined-filter result must be
  a subset of each single-filter result for the same entities") or (b) ground-truth
  reconstruction from the trace's own create/delete history (the same technique
  `verify_state_features.py` already uses for State Features). Flagged honestly as a
  **new oracle capability this phase did not build**, not claimed as already supported.
- **Reachability:** confirmed, not assumed — `interfaces.library.js:613-621`
  (`verifyLoanExists`) already sends combined `userId`+`bookId` GET requests on every
  invocation (both the one valid variant and all 6 invalid-parameter variants carry
  both fields); no new generator behavior is required.
- **Independence:** none of M1-M5/N1-N3 touch GET filter/query semantics at all — this
  is a genuinely distinct functional area (query/filtering, one of the task's own listed
  investigation areas).
- **Status: CATALOGUED, NOT IMPLEMENTED.** Requires building the subset-invariant
  oracle check first and validating it synthetically (analogous to
  `test_contract_aware_oracle.py`) before any mutant targeting it is accepted.

## C2 — `POST /books`/`POST /users` title/name echo-exactness

- **Violated invariant:** the create response echoes the submitted field value exactly
  (confirmed: `sut.py:188-196`'s `add_book` performs no normalization — `title` is
  stored and returned byte-for-byte as submitted, including leading/trailing
  whitespace; same for `add_user`'s `name`).
- **Affected operation:** `POST /books` (or `/users`).
- **Required precondition:** none beyond an ordinary valid create — and critically,
  `interfaces.library.js:285` (`createBook (valid-spaced-title)`) already sends a
  deliberately space-padded title (`" " + title`) as one of its 3 standard valid
  variants, specifically to exercise this exact invariant.
- **Trigger:** coincides with the precondition (the create call itself).
- **Expected divergence:** a plausible "helpful normalization" mutant (e.g. adding
  `title = title.strip()` before storing) returns **status 201 in both reference and
  mutant — no status-code symptom exists at all, ever** — only `response.body.title`
  differs (`" X"` vs `"X"`).
- **Oracle requirement:** **not coverable by `CONTRACT_AWARE` as built** — the field is
  present and correctly typed (`str`) in both cases, so the shape check passes for both.
  Would require a NEW "echo consistency" check comparing the response field to the
  exact value sent in the request body for that same event — a check this phase did not
  build. Flagged as a capability gap, not claimed solved.
- **Independence:** entirely distinct from every other family — no existing mutant
  touches field echo-fidelity.
- **Status: CATALOGUED, NOT IMPLEMENTED.**

## C3 — `GET /loans`/`GET /holds` query-parameter validation removal

- **Violated invariant:** `userId`/`bookId` query filters must be positive integers;
  a non-numeric, zero, or negative value must be rejected with 400 (confirmed
  `sut.py:302-314`'s two `parse_positive_int` guards in `search_loans`; `search_holds`
  has no equivalent param validation at all today — scoped to `search_loans` only,
  to keep this one invariant, not two).
- **Affected operation:** `GET /loans?userId=<non-numeric|0|-1>`.
- **Required precondition:** none — a bare malformed-filter GET suffices.
- **Trigger:** coincides with the precondition.
- **Expected divergence:** reference returns 400; a mutant removing the
  `parse_positive_int` guard (e.g. falling through to use the raw string/zero/negative
  value as a filter, matching nothing, and returning `200 []`) diverges on **status
  code alone** — immediately detectable by the EXISTING `HISTORICAL_STATUS_ONLY` oracle,
  no new oracle work required.
- **Reachability:** confirmed — `interfaces.library.js:605-610`'s `invalidCases` for
  `verifyLoanExists` already include exactly "bad userId", "zero userId", "negative
  userId" (and the book-side twins), each already wired to `expectedResponseCodes:
  [400]` and already sent as ordinary generated events; no new generator behavior
  needed.
- **Independence:** distinct functional area (GET parameter validation) from every one
  of M1-M5/N1-N3, all of which concern POST/DELETE business-rule guards or CREATE field
  validation, not GET filter validation.
- **Status: CATALOGUED, NOT IMPLEMENTED — but, unlike C1/C2, requires NO new oracle
  capability; this is the single most "ready to implement in the next phase" candidate
  of the three**, since it would slot into the existing N1-style status-only pipeline
  unchanged.

## Summary

| ID | Area | Divergence type | Oracle-ready today? | Independent of M1-M5/N1-N3? |
|---|---|---|---|---|
| C1 | GET filter semantics (AND/OR) | content-only (count/membership) | No — needs new subset-invariant check | Yes |
| C2 | CREATE echo-fidelity | content-only (field value) | No — needs new echo-consistency check | Yes |
| C3 | GET filter validation | status-only | **Yes** | Yes |

Consistent with the task's own Section 10 instruction not to assume response-content
mutants are inherently better: C3 (a plain status-changing defect) is the most
immediately usable of the three, precisely because it needs no new oracle machinery —
the oracle-capability gap this phase found (K1/body-awareness) matters for C1/C2, not
for every future candidate.
