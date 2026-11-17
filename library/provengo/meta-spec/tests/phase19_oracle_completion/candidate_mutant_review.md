# Phase 19 Section 3 -- C1/C2 Review (10-point checklist, from `defect_family_catalog.md`)

## C1 -- GET /loans combined filter AND-vs-OR semantics

1. **Violated business invariant**: confirmed, `sut.py:316-320` -- combined filter
   narrows sequentially (AND).
2. **Affected API endpoint**: `GET /loans?userId=X&bookId=Y`.
3. **Reference behavior**: returns the exact intersection; smoke-tested live, confirmed
   empty response when no loan matches both filters.
4. **Intended faulty behavior**: union (OR) of the two single-filter sets.
5. **Required precondition**: at least one loan matching only one of the two filters.
6. **Triggering operation**: the combined-filter GET itself (coincides with precondition).
7. **Model execution of trigger**: YES -- confirmed naturally reachable in 41/100 real
   traces (no handcrafted sequence needed; `interfaces.library.js`'s `verifyLoanExists`
   already sends combined filters routinely).
8. **Oracle detection**: YES, now -- `check_combined_loan_filter_subset`, built this
   phase, demonstrated live against a real mutant response.
9. **Independence from M1-M5/N1-N3**: YES -- distinct functional area (GET
   list-content semantics), confirmed in the updated independence matrix.
10. **Accepted before examining comparative outcomes**: YES -- acceptance (point 8/9)
    was settled before any pool-size/detection-rate measurement in this phase; the
    real detection-rate measurement (Section 5) came after, as required.

**Verdict: ACCEPTED as a valid, independent, now-observable family.** Its real
measured detection rate (Section 5) turned out to be 0/100 (ALMOST_IMPOSSIBLE at
every pool) -- a feasibility finding, not a validity rejection. It remains a genuine,
correctly-implemented, independently-detectable defect family; it simply does not
help THIS gate, because its real-world trigger rate is too low to produce
ensemble-level selection variation.

## C2 -- POST /books,/users create echo-exactness

1. **Violated business invariant**: confirmed, `sut.py:188-196`/`add_user` -- no
   normalization; byte-for-byte echo.
2. **Affected API endpoint**: `POST /books`, `POST /users`.
3. **Reference behavior**: echoes the exact submitted string; smoke-tested live,
   confirmed `" Padded Title"` round-trips unchanged.
4. **Intended faulty behavior**: `.strip()` before storing/echoing.
5. **Required precondition**: submitted value has leading/trailing whitespace.
6. **Triggering operation**: the create call itself (coincides with precondition).
7. **Model execution of trigger**: YES -- confirmed naturally reachable in 87/100 real
   traces (`interfaces.library.js`'s `createBook (valid-spaced-title)` variant, one of
   3 standard create variants, fires routinely).
8. **Oracle detection**: YES, now -- `check_echo_consistency`, built this phase,
   demonstrated live against a real mutant response.
9. **Independence from M1-M5/N1-N3**: YES -- distinct mechanism (value-echo), confirmed
   in the updated independence matrix.
10. **Accepted before examining comparative outcomes**: YES, same ordering as C1.

**Verdict: ACCEPTED as a valid, independent, now-observable family.** Its real
measured detection rate turned out to be 87/100 (ALMOST_GUARANTEED at every pool) --
again a feasibility finding, not a validity rejection, but on the OPPOSITE extreme
from C1: too common rather than too rare.

## Net effect on the feasibility gate

Both candidates pass every validity/independence/observability check. Neither helps
the gate. This is itself the headline result of Phase 19 (see `phase19_report.md`
Section H): completing the oracle capability Phase 17/18 identified as the blocker
was necessary but not sufficient -- the SUT's own real defect-manifestation rates for
these two specific candidates happen to fall outside the usable middle band entirely.
