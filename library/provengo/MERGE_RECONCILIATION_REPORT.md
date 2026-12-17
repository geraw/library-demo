# Merge Reconciliation Report: `master` x `single-event-actions`

**Status: read-only analysis.** Produced entirely via `git show`, `git diff`, and a detached
`git merge-tree --write-tree` (Git 2.38+ three-way merge computed into a tree object, never
touching the index or working tree). No checkout, merge, edit, stage, commit, or push occurred
while producing this report. Working tree: still `master` @ `7ada43e` (= `origin/master`, 0
ahead/0 behind), 12 pre-existing untracked items unchanged throughout.

Merge-base for `master` vs `origin/single-event-actions`: `30d9b7c`.
Detached merge-tree result (inspectable, not referenced by any branch): `6710dc5`.

## 0. Scope correction from the prior round

Last round's framing ("master already redesigned CTD, Gera only touched the old GOALS
placeholder") was incomplete. Master's `interfaces.library.js` **still runs the old fuzzing
interface** (`requestOneOfDirect`, `data.model.name`, valid/invalid variant loops) underneath its
newer CTD *measurement* code in `ensemble-code.js`. Gera's branch removes the fuzzing layer
entirely. The two conflicts are not independent: `ensemble-code.js`'s conflict is cosmetic
(adjacent, non-overlapping blocks); `interfaces.library.js`'s 9 regions are the real substance,
and they all stem from the same root cause — master's CTD classifier needs `data.model.name`,
which only the fuzzing layer produces.

One housekeeping note: `classifyRequestOutcome` (named in the task) no longer exists on **either**
tip — it belonged to master's earlier "outcome-class Parameter Coverage" design, already
superseded on master itself by commit `7ada43e`'s CTD redesign. Not a live conflict.

## 1. `ensemble-code.js` — the one conflict region (lines 1-71 of the 3-way merge)

| | Master (HEAD) | Gera (`single-event-actions`) |
|---|---|---|
| Content | `STATE_FEATURES` (7 features) + `distinctStateFeaturesHit` + `rankingFunction` (State Coverage) | `described(pattern)` helper + `GOALS` array (8 description-regex goals) + `countMetGoals` |
| Depends on | `event.data.lib==="Ctrl"` marker events (unaffected by the transport rewrite) | `event.data.parameters.description` (exists in both branches' event shapes, just populated differently) |
| Purpose | Suspicious-business-state coverage | Named-scenario/goal coverage, Gera's replacement for the dead `any(/Howdy/)` placeholder |

**Verdict: not a real conflict, just adjacency.** Both blocks are self-contained, call nothing
in common, and git only flagged it because both sides edited the same few lines of the original
26-line placeholder file. **Resolution: C — concatenate both blocks verbatim.** Nothing is lost
either way; this one is mechanical, not a design decision.

Caveat: `rankingFunction`'s own `STATE_FEATURES` list (7 entries, `LOAN_BLOCKED_VIA_{USER,BOOK}_ONLY`
+ `_VIA_BOTH`) is master's **own** older cut, different from `parameter-coverage-redesign`'s
5-entry list — that mismatch belongs entirely to the later, explicitly-out-of-scope
master-vs-research-branch merge, not this one.

## 2. `interfaces.library.js` — all 9 conflict regions

Every region has the same shape: master keeps a `requestOneOfDirect`-based fuzz loop (one
"valid" request plus 4-14 deliberately malformed variants: missing/null/wrong-type/zero/
negative/object), looping `while(true)` until a `valid:true` variant is chosen; Gera's side
sends exactly one real request via `svc.post`/`svc.delete`/`svc.get`. No region introduces new
*business*-rule logic on either side — the eligibility rules themselves are untouched (verified
in the prior round: `dal.js`'s `CanCreateLoan`/`CanCreateHold`/`CanDelete` are byte-identical
between branches).

| # | Lines | Functions | Master-only | Gera-only | Coexist? | Lost if Gera wins outright | Lost if master wins outright |
|---|---|---|---|---|---|---|---|
| 1 | 246-450 | `createBook`, `tryToCreateBookWithBadParametersAndExpectError`, `deleteBook`, `verifyBookDetailExists`, `tryToUpdateBookAndExpectError`, `tryToDeleteBookAndExpectError` family, `matchAnyBookDeleted` | Fuzz variants (missing/null/wrong-type/empty title); `data.model.name` tagging for CTD visibility; embedded "// Claude:"/"// Gera:" review notes flagging this code as questionable | Content-checked reads via `extractEventData`; simpler, single-request shape | No — same functions, incompatible transport shape | All malformed-title fuzz coverage; PUT/405 probe (`tryToUpdateBookAndExpectError`) | Gera's clean single-request model; `deleteBook` would still have no 404-vs-400 distinction for "deleted" vs "on loan" (master conflates some of this — see region 2) |
| 2 | 481-620 | `deleteLoan` fuzz tail, `tryToUpdateLoanAndExpectError`, `createLoan` (full fuzz), `tryToCreateLoan*` family, `tryToCreateLoanWithBadParametersAndExpectError` vs. Gera's `createBook`/start of `createLoan` | 14-case id-type/null/zero/negative/object fuzz matrix per create action | Clean `createLoan` via `pairBody`; explicit `missing` flag for nonexistent-FK negatives (business-rule only) | No | Full id-type fuzz matrix (WRONG_TYPE/NULL/OUT_OF_RANGE classes — i.e., most of the current CTD universe's reachable mass) | Gera's clean shape; the 405/PUT probe |
| 3 | 643-656 | `tryToDeleteLoanAndExpectError` (requestOneOfDirect wrapper, business-reject) | Same `data.model.name`-tagging purpose as region 1 | `verifyBookExists` with content check (`expectListed`) | No | — (3 and 4 are two different functions landing in the same hunk; see note below) | Content-checked `verifyBookExists` |
| 4 | 664-677 | `tryToDeleteNonexistingLoanAndExpectError` | same pattern | `verifyBookAbsentFromLoans` content check | No | — | Content-checked absence read |
| 5 | 719-776 | `createUser` full fuzz + `tryToCreateUserWithBadParametersAndExpectError` start | name-type/null/empty fuzz | Clean `createUser` | No | Full string-param fuzz classes (WRONG_TYPE/NULL/EMPTY — the only classes that keep `createUser`'s CTD universe entry non-trivial) | Gera's clean shape |
| 6 | 798-810 | `tryToDeleteUserAndExpectError` wrapper | tagging purpose | `verifyUserAbsentFromLoans` content check | No | — | Content check |
| 7 | 839-950 | `tryToDeleteNonexistingUserAndExpectError` tail, `matchAnyUserDeleted`, full `createHold` fuzz + bad-params start | id-type fuzz matrix (14 cases) | `deleteUser`'s "the reader does not exist" 404 path, cleanly separated from the "deleted" 404 path elsewhere | No | Hold's id-type fuzz coverage; `matchAnyUserDeleted` pass-through (trivial to re-add if needed — EventSet itself is unconflicted) | Gera's explicit nonexistent-vs-deleted textual distinction |
| 8 | 1124-1137 | `verifyHoldAbsent` (status-only) + `tryToDeleteHoldAndExpectError` wrapper start | tagging purpose | `verifyHoldAbsent` **with** content check (`expectNotListed`) | No | Content check (real correctness gap closed by Gera — README's "content checks on reads" commit) | — |
| 9 | 1152-1164 | `tryToDeleteNonexistingHoldAndExpectError` body, `matchAnyHoldDeleted` | tagging purpose | Same function, clean single request, distinct "does not exist" text | No | `matchAnyHoldDeleted` pass-through (trivial) | — |

**Pattern, not nine separate designs:** regions 1, 2, 5, 7 (the four `create*` functions) are the
core of the fuzz-vs-single-request clash. Regions 3, 4, 6, 8, 9 are smaller knock-on hunks from
the same file-wide restructuring (business-reject wrappers and content-checked reads landing
next to deleted code). There is exactly **one substantive design question**, not nine.

## 3. Dependency trace (key functions)

| Function / mechanism | Called by | Expects event shape | Old or new format | Covered by tests |
|---|---|---|---|---|
| `requestOneOfDirect` (master only) | every master `create*`/`delete*`/`verify*Detail` | `data.model={name,valid}` | **old** | `ctd-parameter-coverage.test.js`, `ensemble-code.test.js` fixtures (hand-built, old shape) |
| `extractEventData` (Gera) | `dal.js` exclusively (verified: zero direct `data.model`/`.body` reads in `dal.js`) | `data.parameters` + `getJsonBody(e)` | **new** | `test_v013.py::ClassifyTest` (passed, this round) |
| `classifyCtdCombination` (master's `ensemble-code.js`) | `ctdParameterCoverageFunction`, `coverageBreakdownV3` | `event.data.model.name` | **old** — breaks silently (returns `null` always) if fed new-shape traces | `ctd-parameter-coverage.test.js` (fixtures still old-shape, so it "passes" without catching this) |
| `distinctStateFeaturesHit` | `rankingFunction`, `coverageBreakdownV3` | `event.data.lib==="Ctrl"`, marker events | **format-agnostic** — markers are emitted by `lib_stories.js` bthreads, not derived from `data.model`, so this one is **not** at risk from the transport change | `ensemble-code.test.js` |
| `described()`/`GOALS`/`countMetGoals` (Gera's `ensemble-code.js` addition) | nothing yet (new, unreferenced by any `rankingFunction`) | `data.parameters.description` | **new** | none yet — no test file for this addition found on either tip |
| AnyBookAdded/AnyLoanAdded/etc. EventSets (Gera) | `dal.js`, `matchLoanAdded` | verb + path + `hasExpectedCode` + body/parameters per-field checks | **new**, already adapted | `test_v013.py` (passed) |

## 4. Reconciliation classification

| Conflict | Class | Reasoning |
|---|---|---|
| `ensemble-code.js` (State Coverage vs GOALS) | **C** | Mechanically concatenable; zero semantic overlap. |
| `interfaces.library.js`, all 9 regions, *as code* | **B**, mechanically | Gera's shape is what every region converges to once fuzzing is gone; master's own inline comments already flag the fuzz loops as dead-end/questionable. |
| The fuzz-coverage **loss** itself (malformed-request/type classes disappearing project-wide) | **D** | Not a code question — a research/product decision: is that coverage being deliberately retired, or does it need to live on as a different kind of test (e.g., a dedicated schema-validation suite outside the CTD model)? |
| CTD classifier (`classifyCtdCombination`) silently reading 0 under the new shape | **D** | Already flagged in prior rounds; explicitly out of scope this round, but it is the mechanical consequence of choosing B above and must be resolved before any trace-based coverage work resumes. |
| `matchAnyBookDeleted`/`matchAnyUserDeleted`/`matchAnyHoldDeleted` pass-throughs | **C** | Trivial one-line re-adds if any story still calls them by name; cheap to port either way. |

## 5. Questions for Gera

1. Is dropping all malformed-request/type-fuzz coverage (missing/null/wrong-type/zero/negative/
   object variants) a deliberate, permanent decision, or should an equivalent check move to a
   different layer (e.g., a dedicated schema/contract-validation suite, separate from the
   business-rule model)?
2. `GOALS`/`countMetGoals` in your branch's `ensemble-code.js` edit isn't wired into any
   `rankingFunction` yet — is that intentional (work in progress), or should it replace/extend
   master's `rankingFunction` once merged?
3. Master's business-reject helpers route through `requestOneOfDirect` *specifically* to set
   `data.model.name` for the CTD classifier's benefit (per master's own comment). Once your
   shape is adopted, should CTD classification move to `data.parameters.description`
   (your pattern), or is a different hook preferred?
4. Several master-side inline comments ("// Claude: ... Drop them?", "// Gera: ... is it
   needed?") read as still-open questions addressed to you from an earlier review pass — are
   those already resolved by this branch, or do they need an explicit answer first?

## 6. Proposed integration order (not executed — for discussion only)

1. Resolve the single conceptual question in §5.1 (fuzz-coverage retirement) — this determines
   whether `interfaces.library.js` is a straight accept-Gera's-side resolution or needs a new
   parallel schema-check mechanism added back in.
2. Merge `interfaces.library.js` taking Gera's side per-region (Class B above), re-adding the
   three trivial `matchAny*Deleted` pass-throughs if anything still references them.
3. Concatenate `ensemble-code.js`'s two independent blocks (Class C).
4. Only then, as a **separate**, explicitly-scoped follow-up: redesign `classifyCtdCombination`
   for the new event shape (already tracked from prior rounds) — do not fold this into the
   Gera-branch merge itself.
5. Re-run `ctd-parameter-coverage.test.js`/`ensemble-code.test.js` only after step 4; they will
   give false confidence if run against the merged-but-unfixed classifier.

---
*Saved as an untracked file at `library/provengo/MERGE_RECONCILIATION_REPORT.md` (not staged).
Chosen location: top of `library/provengo/`, alongside `Lib_Rule.MD`/`README.md`, since this
concerns master's own model layer, not research-branch content.*
