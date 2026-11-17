# Phase 19 Section 4 -- Defect-Family Independence Matrix, Updated (M1-M5, N1-N3, C1-C3)

Supersedes Phase 18's matrix only in C1/C2's status column (now accepted, implemented,
and really measured, not rejected-for-lack-of-oracle-support). No mechanism
classification changed -- C1, C2, and C3 remain three genuinely distinct underlying
defect mechanisms, confirmed again this phase against the real implementations.

| Family | Area | Violated invariant | Status | Independent of others? |
|---|---|---|---|---|
| M1 | Loan CREATE | per-user loan exclusivity | Historical/exploratory | N/A (non-independent by design history) |
| M2 | User DELETE | delete-guard OR disjunct (hold side) | Historical/exploratory | N/A |
| M3 | Book DELETE | delete-guard OR disjunct (hold side) | Historical/exploratory | N/A |
| M4 | Hold CREATE | missing hold-count cap | Historical/exploratory | N/A |
| M5 | Loan CREATE | referential check (nonexistent book) | Historical/exploratory | N/A |
| N1 | Book/User CREATE | empty-title/name field validation | Confirmatory (Phase 15), real | Yes |
| N2 | Loan DELETE | state-consistency (claimed vs. actual effect) | Confirmatory (Phase 15), real | Yes |
| N3 | Hold DELETE | delete-guard cross-entity gap (loan-blocks-hold-delete) | Confirmatory (Phase 15), real | Yes |
| C3 | GET /loans filter | query-parameter validation (numeric guard) | Accepted, implemented, validated (Phase 18) | Yes |
| **C1** | GET /loans filter | **AND-vs-OR list semantics (content, not validation)** | **Implemented and validated THIS phase; real measured outcome: ALMOST_IMPOSSIBLE (k=0/10 in every one of the 10 real pools)** | Yes -- distinct mechanism from C3 (a *semantics* defect on an otherwise-valid combined filter, not a *validation* defect on a malformed one); distinct from every M/N family (none touch GET filter semantics) |
| **C2** | POST /books,/users CREATE | **echo-fidelity of submitted field value** | **Implemented and validated THIS phase; real measured outcome: ALMOST_GUARANTEED (k>=7/10 in every one of the 10 real pools)** | Yes -- distinct mechanism from every other family (value-echo on an otherwise-successful create, not a validation/guard/effect/semantics defect) |

No two of the six real confirmatory candidates (N1, N2, N3, C1, C2, C3) share an
underlying mechanism: N1 (CREATE field validation), N2 (DELETE state-consistency), N3
(DELETE cross-entity guard), C1 (GET list semantics), C2 (CREATE echo-fidelity), C3
(GET parameter validation) -- six distinct areas. The independence finding from Phase
18 is unchanged; only C1/C2's feasibility (not their mechanism) is new information
this phase.

## The gate's real failure mode, now fully characterized

Across all six real confirmatory candidates ever measured in this research program,
every single one lands at one of the two non-discriminating extremes except C3:

| Band | Families |
|---|---|
| ALMOST_IMPOSSIBLE (k=0, every pool) | N2, N3, **C1** |
| SENSITIVE_TO_SELECTION (reliably, 6+/10 pools) | **C3 only** |
| ALMOST_GUARANTEED (k>=6, every pool) | N1, **C2** |

C1 and C2 fail for OPPOSITE reasons: C1's genuine AND-vs-OR-distinguishing
precondition (a loan that matches only one of two given filters) simply never arose
in 100 real traces -- too rare. C2's padded-title/name precondition is nearly
universal (`interfaces.library.js`'s own `createBook (valid-spaced-title)` variant is
one of only 3 standard create variants, so it fires on roughly 1/3 of all create
events, and with ~8-16 creates per 80-step trace this saturates almost every pool) --
too common. Building the missing oracle capability (Section 1) was necessary but NOT
sufficient on its own: both new candidates needed it to be OBSERVABLE at all, but
observability turned out to be the easy half of the problem -- landing in the narrow
middle band where ensemble-level detection actually varies with trace selection is a
separate, harder, and in this case unmet bar.
