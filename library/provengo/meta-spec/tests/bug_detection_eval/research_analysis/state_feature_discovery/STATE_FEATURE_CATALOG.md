# State Feature Catalog — Existing and Proposed

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, master `44adbe9`, unchanged.
`interfaces.library.js`, `lib_stories.js`, `dal.js`, `ensemble-code.js`, `StrictGuidedRun.java`,
and every doctoral SUT file were read, never modified. **The original 5 State Features remain
exactly as defined in `ensemble-code.js`/`lib_stories.js` — nothing was renamed, deleted, or
redefined.** All measurements below come from an offline state simulator
(`scripts/simulate_state_features.js`) that replays each of the 132 real 3-fault-pilot
candidates' own recorded REST events (no new SUT calls) and independently re-derives the 5
existing features — **cross-validated against the real `Ctrl` markers already recorded for those
same candidates: 0 mismatches across 660 checks**, after one real bug in the simulator itself
(counting deliberately-rejected negative-test requests as successful state changes) was found
and fixed during this task — see `STATE_FEATURE_DISCOVERY_REPORT.md` for that fix's own account.

## Part 1 — The 5 existing features (as implemented, verbatim from the model)

| ID | `lib_stories.js` trigger (exact) | Entities/relationships required |
|---|---|---|
| `LOAN_BLOCKED` | `markLoanBlockedSubConditions`/`markLoanBlockedViaBothRescan`: fires when a `UserBook.CannotCreateLoan` match exists and `hasLoanForUser` and/or `hasLoanForBook` is true | 1 user, 1 book, 1 pre-existing loan (by that user or on that book) |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | `hasHoldForBook(loan.bookid)` OR `hasLoanForBook(hold.bookid)` | 1 book with both a loan and a hold — **not required to be the same user** |
| `LOAN_AND_HOLD_SAME_PAIR` | `samePairHasHold(loan.userid, loan.bookid)` OR a hold whose `(userid,bookid)` matches an active loan | 1 user, 1 book, same pair has both |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | `holdsForThisBook.length >= 2` | 1 book, ≥2 holds (any users) |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | `hasUserLoanPlusHoldDifferentBooks`: the user's loan book ≠ any of their hold books | 1 user, 2 distinct books |

## Part 2 — Proved logical relationship between the two previously-flagged "redundant" features

Read directly from the code (not inferred from correlation alone, per the task's explicit
warning): `LOAN_AND_HOLD_SAME_PAIR`'s trigger (`samePairHasHold`) requires the SAME (user, book)
pair to have both relations — which, by definition, makes that *book* one that has both a loan
and a hold. **`LOAN_AND_HOLD_SAME_PAIR` → `BOOK_LOANED_WITH_ACTIVE_HOLD` is a strict logical
implication, true by construction, confirmed with 0 counterexamples across all 132 candidates**
(`B-only` cell in the cross-tabulation below is empty). The reverse is **not** a logical
implication — `BOOK_LOANED_WITH_ACTIVE_HOLD` only requires a book to have *some* loan and *some*
hold, which `dal.js`'s unconditional `UserBook.CanCreateHold` explicitly permits for two
*different* users — yet **`A-only` is also empty across all 132 candidates**, meaning the apparent
full equivalence is a property of *this specific candidate corpus* (small entity universe,
`provengo sample`'s own random-walk tendencies), not a property of the business model. Full
analysis in `EXISTING_FEATURE_REDUNDANCY_ANALYSIS.md`.

## Part 3 — Proposed new features (10 candidates, measured where the data supports it)

Each entry gives the 9 required fields. "Measured" values are from the same offline simulator
described above (real data, 132 candidates); "Hypothesis" items are explicitly unverified.

### P1 — `LOAN_BLOCKED_BY_USER_ONLY` / `LOAN_BLOCKED_BY_BOOK_ONLY` / `LOAN_BLOCKED_BY_BOTH`
1. **Business meaning**: splits the existing `LOAN_BLOCKED` marker into the three sub-conditions
   `markLoanBlockedSubConditions` *already computes internally* (`viaUser`, `viaBook`, both) but
   currently discards by routing all three into one marker name.
2. **Exact logical definition**: identical to `LOAN_BLOCKED`'s own branches, just not collapsed.
3. **Entities**: same as `LOAN_BLOCKED`.
4. **Model evidence**: `lib_stories.js:390-402`, verbatim — this is not a new rule, it is an
   existing distinction the code already makes and throws away.
5. **Example sequence**: any trace reaching `LOAN_BLOCKED` already reaches exactly one of these.
6. **Already represented?** Partially — by the single collapsed `LOAN_BLOCKED` marker.
7. **Measured discrimination**: **negative result, reported honestly**: all three sub-conditions
   are **100% saturated (132/132)**, exactly like the parent feature. Splitting `LOAN_BLOCKED`
   does not, by itself, add any discriminating information in this corpus — the hypothesis that
   it would help is **not supported** by the data.
8. **Limitation**: may still have value as a *documentation*/interpretability improvement, or at
   a different pool/ensemble scale not tested here — but not as a ranking-discrimination fix.

### P2 — `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK`
1. **Meaning**: a stricter version of `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` requiring the ≥2 holds to
   belong to ≥2 *distinct* users (the existing feature counts holds regardless of user identity).
2. **Definition**: `|{h.userId : h ∈ holdsForBook(b)}| ≥ 2`.
3. **Entities**: 1 book, 2 distinct users, 2 holds.
4. **Model evidence**: `UserBook.CanCreateHold` is unconditional (`dal.js:242-244`); the one-shot
   `ctx.bthread` spawn limitation already established (`ALL_FAULTS_REACHABILITY_REPORT.md`) means
   a *same*-user duplicate-pair hold is structurally unreachable, so in practice this condition is
   nearly equivalent to the existing feature — confirmed: **129/132 (97.7%)**, within 0 of the
   existing feature's own 97.7%. Association with detection: `num_detected` phi=0.167, F6
   phi=0.227 (identical to the existing feature's own F6 association, since they are
   near-identical in this data).
5. **Recommendation**: not a meaningful improvement over the existing feature given the C2
   unreachability constraint — reported for completeness, not pursued further.

### P3 — `USER_HOLDS_TWO_DIFFERENT_BOOKS`
1. **Meaning**: one user simultaneously holding (not loaning) two different books — the
   hold-hold analogue of the existing loan-hold feature, directly relevant to F2's own validated
   precondition (`fault_oracles.py`: a user holds two different borrowed books).
2. **Definition**: `|{h.bookId : h ∈ holdsForUser(u)}| ≥ 2`.
3. **Entities**: 1 user, 2 distinct books, 2 holds.
4. **Model evidence**: same `CanCreateHold` unconditional rule; directly exercised by F2's
   confirmed trigger (`ORACLE_VALIDATION_REPORT.md`).
5. **Measured**: **124/132 (93.9%)** — less saturated than the existing 5. Association:
   `num_detected` phi=0.203, F1 phi=0.141 — real, if modest.
6. **Already represented?** No — distinct from `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (which
   requires a *loan*, not two holds).
7. **Limitation**: fault-motivated (F2) — disclosed, not hidden.

### P4 — `BOOK_WITH_LOAN_AND_TWO_HOLDS`
1. **Meaning**: a book with an active loan *and* ≥2 active holds simultaneously — F3's own
   validated precondition exactly (`fault_oracles.py`'s `check_F3`).
2. **Definition**: `hasLoanForBook(b) ∧ |holdsForBook(b)| ≥ 2`.
3. **Entities**: 1 book, 1 loan, 2 holds (any users).
4. **Measured**: **115/132 (87.1%)** — the least saturated of the compound-condition proposals.
   Association: F1 phi=0.187, `num_detected` phi=0.141.
5. **Already represented?** Partially — implied by the conjunction of two existing features, but
   not tracked as its own distinguishable condition today.
6. **Limitation**: fault-motivated (F3) — disclosed.

### P5 — `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` — the strongest finding in this discovery pass
1. **Meaning**: two users, two books, where user 1 loans book 1 and holds book 2, **and**
   simultaneously user 2 loans book 2 and holds book 1 — a genuine mutual cross-relationship.
   Directly motivated by the doctoral B2/B5 faults' own `crossed()` precondition
   (`mutants.py`), disclosed as such.
2. **Exact definition**: `∃ u1≠u2: loan(u1)=b1 ∧ loan(u2)=b2 ∧ hold(u1,b2) ∧ hold(u2,b1)`.
3. **Entities**: 2 users, 2 books, 2 loans, 2 holds — the most structurally complex of any
   feature in this catalog, existing or proposed.
4. **Model evidence**: `CanCreateLoan`/`CanCreateHold`'s own unconditional/single-loan-per-user
   rules permit exactly this configuration; not hypothetical — it is reachable under the current
   rules, and this measurement confirms it is actually reached.
5. **Example sequence**: createUser×2, createBook×2, loan(u1,b1), loan(u2,b2), hold(u1,b2),
   hold(u2,b1).
6. **Already represented?** No existing feature tracks any 2-user/2-book mutual relationship.
7. **Measured discrimination**: **42/132 (31.8%) — genuinely NOT saturated**, and shows the
   **strongest association with any outcome measured in this entire analysis**: `num_detected`
   phi=**0.463**, F1 phi=0.365, F6 phi=0.353 — stronger than every existing feature and every
   proposed feature in this catalog. **Caveat found and disclosed**: its presence is highly
   uneven across cells — 0/33 in Fault-Relevant-track size 3, 45.5% in every other cell tested —
   so part of its measured association may reflect this concentration rather than a uniform
   effect; this needs follow-up before being trusted as a general-purpose feature (see
   `FEATURE_INFORMATION_VALUE.md`).
8. **Limitation**: the most fault-motivated proposal in this catalog (directly modeled on B2/B5's
   own mutation precondition) — disclosed prominently, not buried.

### P6 — `ENTITY_ID_REUSED_AFTER_DELETE`
1. **Meaning**: a book or user id is created, deleted, and a *new* entity later reuses that exact
   model-local id slot — C3's precondition family.
2. **Definition**: a `createBook`/`createUser` whose id was previously seen in a successful
   `deleteBook`/`deleteUser`.
3. **Measured**: **0/132 (0%) — never once observed**, independently confirming (via a completely
   different method — trace replay simulation, not Ctrl markers) the same finding already made in
   `CANDIDATE_GENERATION_DESIGN.md` (0/22 raw traces across two independent samples). **Three
   independent measurements now agree: this condition essentially never arises from
   `provengo sample`'s own generation process**, at any scale tested so far.
4. **Already represented?** No.
5. **Recommendation**: *investigate further*, not reject — its complete absence makes it
   impossible to evaluate discrimination value empirically; whether it is reachable *at all* via
   `provengo sample`/`ensemble` (as opposed to only via `StrictGuidedRun`-style guided sequences,
   already confirmed reachable in `ALL_FAULTS_REACHABILITY_REPORT.md`) is itself the open
   question, not whether the feature idea is sound.

### P7 — `SAME_PAIR_LOAN_REPEATED`
1. **Meaning**: the same (user, book) pair loans, returns, and loans again — B5's own precondition
   family (loan-pair recreation).
2. **Measured**: **119/132 (90.2%)**. Association: `num_detected` phi=0.241, F1 phi=0.212.
3. **Already represented?** No.
4. **Limitation**: fault-motivated (B5) — disclosed.

### P8 — `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`
1. **Meaning**: a user returns a loan and later loans a *different* book — tests re-eligibility
   after a relationship ends, the general case B1's staleness bug is a special (buggy) instance
   of.
2. **Measured**: **127/132 (96.2%)**. Association: `num_detected` phi=0.293, F1 phi=0.337 — the
   second-strongest association found among all proposals, and the strongest with F1 specifically.
3. **Already represented?** No.
4. **Limitation**: close to saturated (96.2%) — real but modest headroom over the existing set.

## Evidence gaps

- `LOAN_BLOCKED_BY_*`'s negative result and `ENTITY_ID_REUSED_AFTER_DELETE`'s complete absence are
  both measured only on the 3-fault pilot's 132 candidates (10-trace natural/structurally-selected
  pools, sizes 3/5) — not confirmed at other scales.
- `CROSSED_LOAN_HOLD`'s uneven distribution across track/size cells (0% to 45.5%) was found but
  not root-caused in this pass — flagged, not explained away.
