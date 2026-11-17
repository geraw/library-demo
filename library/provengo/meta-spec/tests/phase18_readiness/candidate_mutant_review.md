# Phase 18 Section 3 -- Candidate Mutant Review (C1/C2/C3)

Source of truth: `phase17_sensitivity/defect_family_catalog.md` (read fresh this phase,
not reconstructed from labels). Each candidate checked against the task's 10-point
checklist.

## C1 -- `GET /loans` combined-filter AND-vs-OR semantics

1. Violated business invariant: confirmed (`sut.py:316-320`, sequential AND narrowing).
2. Affected endpoint: `GET /loans?userId=&bookId=`, confirmed.
3. Reference behavior: confirmed (intersection semantics).
4. Intended faulty behavior: confirmed (union/OR semantics).
5. Required precondition: confirmed, non-trivial (needs two loans whose single-field
   filter sets differ) but ordinary.
6. Triggering operation: coincides with precondition.
7. Expected observable divergence: confirmed -- a **response-content-only** defect; no
   HTTP status changes.
8. Current-model triggerability: confirmed reachable, no new generator behavior needed
   (`interfaces.library.js:613-621` already sends this exact combined-filter request).
9. **Oracle detectability: FAILS.** Neither `HISTORICAL_STATUS_ONLY` nor the
   `CONTRACT_AWARE` mode built in Phase 17 can observe this defect -- every item in
   either response is individually well-shaped; the defect is a *membership/count*
   violation across the whole list, which requires a trace-level subset-invariant check
   neither oracle mode implements (confirmed by re-reading `contract_aware_oracle.py`
   this phase -- it validates per-item shape only, never cross-references different
   responses from the same trace).
10. Independence from M1-M5/N1-N3/C3: confirmed, distinct functional area (GET filter
    semantics).

**Verdict: REJECTED for this phase** (point 9 fails). Not invalid, not redundant, not
unreachable -- genuinely **unobservable by any oracle mode that exists today**. Per the
task's Section 3 ("reject candidates that are invalid, redundant, or unobservable") and
Section 8 ("if new generation behavior is required... do not include it in the primary
experiment unless the required [infrastructure] changes are independently justified and
frozen before evaluation") -- C1 needs a new oracle capability (a trace-level subset
check) that was not built, validated, or frozen in Phase 17 or this phase. Implementing
it now, in the same phase that decides acceptance, would blur exactly the
design-before-outcomes separation Section 9 protects. Left catalogued for a future
infrastructure phase, not implemented here.

## C2 -- create-echo exactness (`title`/`name`)

Same structure as C1's evaluation:

1-8: all confirmed (per `defect_family_catalog.md`'s citations, `sut.py:188-196`,
`interfaces.library.js:285`'s pre-existing space-padded-title variant).
9. **Oracle detectability: FAILS**, for a different reason than C1 -- the field is
   present and correctly typed in both reference and mutant responses; only its *value*
   differs from what was sent. `CONTRACT_AWARE` as built checks shape/type, never
   echo-fidelity against the request body. Confirmed by re-reading
   `contract_aware_oracle.py`: no code path compares a response field to the
   corresponding request field.
10. Independence: confirmed, distinct from every other family.

**Verdict: REJECTED for this phase**, same reasoning as C1 -- needs a new
"echo-consistency" oracle check not built or frozen. Catalogued, not implemented.

## C3 -- `GET /loans` query-parameter validation removal

1. Violated business invariant: confirmed (`sut.py:302-314`'s two `parse_positive_int`
   guards).
2. Affected endpoint: `GET /loans?userId=<malformed>`, confirmed.
3. Reference behavior: confirmed -- 400.
4. Intended faulty behavior: confirmed -- 200 `[]` (guard removed, filter against raw
   unvalidated value matches nothing).
5. Required precondition: none beyond an ordinary malformed-filter GET.
6. Triggering operation: coincides with precondition.
7. Expected observable divergence: **status-code only** (400 -> 200) -- no new oracle
   capability needed.
8. Current-model triggerability: confirmed -- `interfaces.library.js:605-611`'s
   `verifyLoanExists` already sends exactly this event as part of its existing
   valid/invalid fuzzing loop.
9. **Oracle detectability: PASSES.** The existing `HISTORICAL_STATUS_ONLY` oracle
   (unchanged since Phase 15/16) already detects a 400-vs-200 divergence with zero new
   code.
10. Independence from M1-M5/N1-N3: confirmed -- the only family in this catalog
    touching GET query-parameter validation.

**Verdict: ACCEPTED.** Implemented as
`mutant_c3_loan_filter_validation_removed_sut.py` (full `sut.py` copy, two-guard
removal in `search_loans()` only, reference `sut.py` never modified). Validated:

- **Smoke test** (live, both servers running on 23250/23260): reference returns 400 for
  `userId=0`, `userId=-1`, `userId=bad-user-id` (and `bookId` twins); mutant returns 200
  `[]` for all of them; both return identical results for the ordinary valid case
  (confirming no false-positive risk on the happy path).
- **Reset/repeatability**: confirmed via the existing `reset_sut()` helper (same
  `/reset` endpoint, unmodified).
- **Dynamic ID mapping**: not exercised by this mutant's trigger (the malformed filter
  values are literal, not model-local ids), so no new mapping logic was needed or
  changed.
- **Real-corpus replay** (not structural inference alone): ran the actual, live
  reference-vs-mutant replay across the full, already-frozen 100-trace Phase 15
  `fresh_pools` corpus (`run_c3_full_corpus_diagnosis.py`) -- result: **DETECTED=37,
  STATE_NOT_REACHED=63**, exactly matching an independent structural JSON scan done
  first as a cross-check. This is genuine executed evidence, not inference from trace
  structure.

## Summary

| ID | Verdict | Why |
|---|---|---|
| C1 | REJECTED (this phase) | Oracle cannot observe it today (point 9) |
| C2 | REJECTED (this phase) | Oracle cannot observe it today (point 9) |
| C3 | **ACCEPTED, implemented, validated** | Status-only; existing oracle suffices |

Only C3 enters this phase's defect-family independence matrix and feasibility-gate
calculation as a live candidate. No candidate was accepted or rejected based on which
method (S or B) it would favor -- the acceptance criterion applied uniformly is oracle
observability as built today, decided before any comparative outcome was computed or
even possible to compute (this phase runs no S-vs-B comparison at all).
