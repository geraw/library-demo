# Phase 18 Section 5 -- Defect-Family Independence Matrix (M1-M5, N1-N3, C1-C3)

Grouped by underlying violated invariant. Historical/exploratory families (M1-M5) are
kept clearly separated from the held-out confirmatory candidates (N1-N3, C1-C3) per
this project's standing Phase 15/16/17 convention -- M1-M5 were examined extensively
during instrumentation design and are not independent validation of anything.

| Family | Area | Violated invariant | Status | Independent of others? |
|---|---|---|---|---|
| M1 | Loan CREATE | per-user loan exclusivity | Historical/exploratory | N/A (non-independent by design history) |
| M2 | User DELETE | delete-guard OR disjunct (hold side) | Historical/exploratory | N/A |
| M3 | Book DELETE | delete-guard OR disjunct (hold side) | Historical/exploratory | N/A |
| M4 | Hold CREATE | missing hold-count cap | Historical/exploratory | N/A |
| M5 | Loan CREATE | referential check (nonexistent book) | Historical/exploratory | N/A |
| N1 | Book/User CREATE | empty-title/name field validation | Confirmatory (Phase 15), real | Yes, from M1-M5 and N2/N3 |
| N2 | Loan DELETE | state-consistency (claimed vs. actual effect) | Confirmatory (Phase 15), real | Yes, from M1-M5, N1, N3 |
| N3 | Hold DELETE | delete-guard cross-entity gap (loan-blocks-hold-delete) | Confirmatory (Phase 15), real | Yes, from M1-M5, N1, N2 |
| C1 | GET /loans filter | AND-vs-OR list semantics | Catalogued, **rejected this phase** (oracle gap) | Yes, from all of the above -- distinct functional area (query/filtering) |
| C2 | POST /books,/users CREATE | echo-fidelity of submitted field value | Catalogued, **rejected this phase** (oracle gap) | Yes, from all of the above -- distinct mechanism (value-echo, not validation/guard/effect) |
| C3 | GET /loans filter | query-parameter validation (numeric guard) | **Accepted, implemented, validated** | Yes, from all of M1-M5/N1-N3 -- the only family touching GET parameter validation; also distinct from C1/C2 (a *validation* defect, not a *semantics* or *echo* defect, even though all three share the GET/CREATE area in general) |

No two accepted/confirmatory families (N1, N2, N3, C3) represent the same underlying
mechanism manifesting twice: N1 is a CREATE field-validation gap, N2 is a DELETE
state-consistency gap, N3 is a DELETE cross-entity guard gap, C3 is a GET
parameter-validation gap -- four distinct mechanisms, not near-duplicates counted as
independent families. This matches the Phase 15 Stage 15A acceptance criteria (Section
6 of that phase's own task), re-confirmed rather than re-derived here.
