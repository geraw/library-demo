# Doctoral Bug-Detection Infrastructure — Compatibility & Integration Report

Read-only investigation. Branch `parameter-coverage-redesign` @ `b1bf56f`, master unchanged at
`44adbe9`. No production file was modified, no mutant was generated or executed, nothing was
staged/committed/merged/pushed, and the branch was never switched to detached HEAD — every
historical file below was read with `git show <commit>:<path>` against the working tree's own
`.git`, never by checking out the historical commit.

**Source commit:** `791816c91f39e26a10292f742269cd29ea87d9e7`, "Consolidate three Library SUT bug
sets and add archive mutants" (2026-11-18). It is not an ancestor of `parameter-coverage-redesign`
or of `master`; it lives on `origin/codex/library-feature-mutants-v001` and
`origin/research/library-tool-evaluation` (the doctoral researcher's own branches). It was already
present in this local clone's object store, so no fetch was needed.

---

## Task 1 — Locate existing infrastructure

### Which B/F/C implementations already exist in our working branch

**None of the three new entry-point files exist in our tree at all** —
`library/sut/library_sut_literature_v003.py`, `library/sut/library_sut_netbox_gitea.py`,
`library/sut/library_sut_featurefuzz.py`, `library/sut/verify_netbox_gitea.py`, and the entire
`library/feature-mutants-v001/` directory are absent from `git ls-tree HEAD` and from the working
tree. They exist only in the historical commit.

**But the actual fault logic for B1-B6 is already in our tree, unmodified, as part of pre-existing
infrastructure that predates this task entirely:**

| Historical file | What it actually is | Our branch |
|---|---|---|
| `library/sut/library_sut_literature_v003.py` (9 lines) | A thin launcher: `runpy.run_path(.../mutants-v003/mutants.py)` | **Not present**, but... |
| `library/mutants-v003/mutants.py` (232 lines, the real B1-B6 implementation) | Identical `ARMS = ['original','baseline','B1'...'B6']`, same `--mode`/port 23600 | **Already present, byte-for-byte identical** (confirmed: `library_sut_literature_v003.py` is nothing but a wrapper around this exact file) |
| `library/mutants-v003/original.py` | The clean reference implementation all three fault sets patch | **Already present** — and confirmed **byte-identical** to `library/sut/sut.py` (`diff` produced zero output, equal line counts). The business rules B/F/C target are exactly the ones our model already exercises. |
| `library/mutants-v003/replay.py` | A dedicated Flask-`test_client` (in-process, not HTTP) replay/projection tool already built specifically for B1-B6 | **Already present**, unrelated to our HTTP-based `replay_driver.py` but usable as-is |

`library_sut_netbox_gitea.py` (139 lines, F1-F6) and `library_sut_featurefuzz.py` (9-line wrapper
around `feature-mutants-v001/server.py`, C1-C3) are genuinely new — both load
`mutants-v003/original.py` directly and patch it in-memory; neither depends on anything else
missing from our tree except, for C1-C3 only, the `feature-mutants-v001/` directory itself
(`server.py` 84 lines, `verify.py` 90 lines, `README.md`).

### Already represented by the previously studied M/N/C mutants?

**No overlap in intent anywhere — with one naming collision that must not be conflated, exactly
the risk the task asked to check for.** The earlier (already-studied) mutant catalog
(`BUG_DETECTION_EXPERIMENT_DESIGN.md` §2.1) is a completely different, hand-written set of direct
SUT-file patches: M1-M5 (`mutation_pilot/`, single business-rule-check removals: loan exclusivity,
delete-guards, hold cap), N1-N3 (`phase15_evaluation/`, empty-title/no-op-delete/wrong-block), and
**C1-C3** (`phase19_oracle_completion/`/`phase18_readiness/`: GET `/loans` AND-vs-OR filter
semantics, create-echo whitespace normalization, query-parameter-validation removal).

**The new FeatureFuzz-inspired set also calls its three faults C1/C2/C3.** They are unrelated:
the old C1 is a filter-logic bug in `GET /loans`'s own query evaluation; the new C1 is a
shared-list-identity corruption bug in `search_loans`'s response construction, triggered by a
*different* mechanism (compacting the backing list after a non-empty filtered read). Likewise old
C2 (whitespace echo) vs. new C2 (hold-cancel cross-deletion by `(userId,bookId)` pair instead of
by id) and old C3 (query validation) vs. new C3 (book-id reuse after delete) share nothing but the
label. **Verified by reading both implementations directly, not by name**, per the task's explicit
instruction.

### Does `replay_driver.py` support these SUTs?

**Yes, unmodified, for the HTTP/status-code layer — it is already fully generic.**
`library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py`'s `http_request`/`replay`/
`replay_full_trace` take a `base_url` parameter and know nothing about which process is listening
there; they only assume the route surface (`/reset`, `/users`, `/books`, `/loans`, `/holds`) that
`ENTITY_TYPE_BY_PATH` encodes — exactly the surface every one of the three new SUTs serves (they
all patch the same `original.py`/`sut.py`-identical app). Pointing it at port 23600/23601/23602
(or any `--port` override) instead of the usual reference port requires no code change.

**What it does *not* do, for either the old or the new fault sets:** its oracle
(`ExpectationCheck.match = result.status in expected_codes`) is **status-code only**. It has no
response-body comparison and no follow-up/state-aware verification step. This is the same
limitation already documented for the earlier M/N/C track (Task 0's saturation report) and it
applies with much greater force here — see Task 2.

### Verification scripts and oracle implementations available

| Script | Scope | Mechanism |
|---|---|---|
| `library/sut/verify_netbox_gitea.py` (historical only) | F1-F6 | Drives `library_sut_netbox_gitea.create_app()` directly via Flask `test_client`; one hand-written witness per fault with exact status **and** body/state assertions (e.g. F2: asserts the hold response's `bookId` field; F5: asserts `userId`; F3/F4: asserts list contents after the triggering call) |
| `library/feature-mutants-v001/verify.py` (historical only) | C1-C3 | Same pattern against `feature-mutants-v001/server.py`; each witness (`c1`/`c2`/`c3`) runs the triggering sequence twice (once where the bug is structurally inert, once where it fires) and returns a boolean "did the shared-state corruption actually happen" — a genuine state-comparison oracle, not a status check |
| `library/mutants-v003/replay.py` (already in our tree) | B1-B6 | In-process Flask-`test_client` projection/replay of recorded request rows against any `mutants.create(mode)` arm; retains "unexpected mutant 4xx", i.e. already status-and-response aware for this family specifically |
| `library/mutants-v003/verify.py`, `mutants-v003/test_driver.py`, `test_compact.py`, `test_full.py` (already in our tree) | B1-B6 | Existing regression/validation suite for the v003 arms, untouched, not inspected further here (out of this task's scope — confirmed present, not read line-by-line) |

**No existing script anywhere verifies F1-F6 or C1-C3 by replaying one of OUR generated traces or
ensembles** — every existing oracle for the new fault sets is a hand-written, fixed witness
sequence run directly against the Flask app, independent of `provengo sample`/`ensemble` and of
`replay_driver.py`. Reusing them for OUR evaluation means reusing their *assertion logic*, not
their *driving code* — see Task 3/4.

---

## Task 2 — Compatibility assessment (all 15 faults)

Business-rule descriptions are condensed from `BUG_README.MD`; triggering sequences and the
reachability/oracle columns were verified by reading `mutants.py` / `library_sut_netbox_gitea.py`
/ `feature-mutants-v001/server.py` directly (not inferred from the README prose alone), and
cross-checked against `library/provengo/spec/js/{interfaces.library.js,lib_stories.js,dal.js}` and
against the ESS migration's just-completed 542-scenario real-runtime run (`b1bf56f`) for direct
positive evidence wherever a fault's trigger matches an existing `StrictGuidedRun` scenario that
was independently confirmed `REACHED` in that run.

| ID | Violation | Required sequence (condensed) | Reachable now? | Needs removed fuzzing? | Oracle: status-code sufficient? | Needs body/state check? | Covered by old M/N/C? |
|---|---|---|---|---|---|---|---|
| **B1** | Stale reservation ("ticket") hand-off wrongly blocks a later valid loan | hold-queue hand-off to a 2nd holder → loan → return → a further loan attempt on the freed book, expecting 201 | **Reachable** — ESS scenario "3.16 Two users hold the SAME book, loan goes to the SECOND holder" (confirmed `REACHED` in the 542-scenario run) covers the hand-off prefix; `deleteLoan`+`createLoan` are both standard reachable actions | No | **Yes** (expects 201, fault returns 400) | No | No |
| **B2** | Deleting a book silently drops a *different* user's live loan via a mis-cascaded hand-off cycle | a symmetric 2-user/2-book cross: u1 loans b1 and holds b2, u2 loans b2 and holds b1, then `deleteBook(b2)` | **Reachable in principle, not yet verified** — requires a specific 2-user/2-book mutual-cross hold+loan pattern; our model combines multiple users/books (confirmed, e.g. ESS scenario 3.18) but no state feature in `lib_stories.js` specifically targets this *mutual* cross, unlike the single-user "loan+hold on different books" case, which *is* explicitly tracked | No | No — divergence is a silent removal from `loans`, invisible in the delete-book response itself; needs a later GET /loans or delete-loan call | Yes | No |
| **B3** | Deferred hold-position bookkeeping deletes the wrong hold by stale index | multi-book hold "pin" group (user holds >1 book while having a loan) + a specific delete-hold ordering | **Reachable in principle, not yet verified** — same multi-entity-timing caveat as B2 | No | No — status of the triggering delete stays 200 regardless; the wrong *physical* hold removed is only visible on a later GET /holds | Yes | No |
| **B4** | Cache-refresh merge bug returns an obsolete loan id from a filtered query | leased/cached `search_loans` entry + hold release while dirty, with a prior refresh pending | **Reachable in principle, not yet verified** — same caveat; also requires an interleaved filtered-GET at a specific point, which the model's per-step verify-bthreads do issue automatically but whose exact timing relative to the fault trigger is unconfirmed | No | No — status 200 throughout; the wrong *id value* is purely in the response body | Yes | No |
| **B5** | A return (delete-loan) removes an obsolete loan record, leaving the current one active | same rebound/lease mechanism as B2-B4, on `add_loan`+`delete_loan` | **Reachable in principle, not yet verified** — same caveat | No | No — the triggering delete's own response is unaffected; the stale-active-loan effect only surfaces on a later read or a later loan attempt | Yes | No |
| **B6** | A catalog read resurrects an already-deleted book | one user holds **two different books simultaneously** → `search_books` (any `q=`) snapshot taken while both are leased → delete one book → release both holds → catalog read shows the deleted book | **Reachable, high confidence** — "One user holds TWO different books simultaneously" is a literal ESS scenario (confirmed `REACHED`); `verifyBookExists`'s `GET /books?q=...` pattern is exactly `search_books`; `deleteBook`/`deleteHold` are standard reachable actions | No | No — status 200 throughout; the stale book only appears in the response *body* | Yes | No |
| **F1** | A valid loan is wrongly rejected (400) because the same user holds an unrelated book | `createHold(u, bookA)` then `createLoan(u, bookB)`, bookA≠bookB, expecting 201 | **Reachable** — matches the explicitly tracked state feature "user has a loan+hold on different books" (`markUserLoanPlusHoldDifferentBooksViaHold`, `lib_stories.js`) | No | **Yes** (expects 201, fault returns 400) | No | No |
| **F2** | A second hold (on a different, also-borrowed book) is stored against the *first* book instead | u holds bookA (loaned to v) then holds bookB (loaned to w) | **Reachable, moderate confidence** — `UserBook.CanCreateHold` (`dal.js:242`) is unconditional (no loan-status check), so holding an already-loaned book is permitted by the model's own gate; combined with the confirmed multi-book-hold pattern | No | No — both holds return 201; the wrong `bookId` is in the response body | Yes | No |
| **F3** | Cancelling one of several holds "succeeds" but the target hold is left in place | 2 holds + 1 loan on the same book → return the loan → delete one hold | **Reachable, high confidence** — composes two independently confirmed patterns: "two users hold the same book" (ESS 3.5, `REACHED`) and "hold survives loan"/"same hold deletable despite coexisting loan" (ESS 3.1/3.10, `REACHED`) | No | No — the delete still reports 200; only a later `GET /holds` shows the target still present | Yes | No |
| **F4** | A query for an old (borrower, book) pair returns the *new* borrower's loan | u1 loans b → return → u2 loans b → `GET /loans?userId=u1&bookId=b` | **Reachable, high confidence** — this exact prefix is ESS scenario "3.12-variant Book changes hands after return (different borrower)" (confirmed `REACHED`); `verifyLoanAbsent(u1,b)` already issues precisely this filtered GET | No | No — status 200 throughout; the wrong *array contents* is the only symptom | Yes | No |
| **F5** | A second hold's creation response reports the *first* holder's user id | two different users hold the same book | **Reachable, high confidence** — ESS scenario "3.5 Two DIFFERENT users hold the SAME book" (confirmed `REACHED`) | No | No — response is 201 either way; the wrong `userId` field is the only symptom | Yes | No |
| **F6** | Returning a book with a waiting hold reports HTTP 500 instead of 200 | loan + a *different* user's hold on the same book, then return the loan | **Reachable, high confidence** — "hold survives loan" (ESS 3.1, `REACHED`) is exactly this precondition | No | **Yes** (expects 200, fault returns 500) | No | No |
| **C1** (FeatureFuzz) | A filtered `GET /loans` read silently compacts the shared backing list, losing an unrelated loan | 2 loans (different pairs) → 1 filtered GET → 1 unfiltered GET | **Reachable, high confidence** — two `createLoan` calls are trivially combinable; `verifyLoanExists(userId,bookId)` issues exactly this filtered GET automatically after every loan, per `lib_stories.js:190` | No | No — every response is 200; the list silently shrinking is only visible on the later read | Yes | **Name collision with old C1 only — not the same fault** (see Task 1) |
| **C2** (FeatureFuzz) | Deleting one hold by id also deletes a *second* hold for the identical `(userId,bookId)` pair | two holds for the **same** `(userId,bookId)` pair must coexist | **Unreachable under the current model** — `UserBook.CanCreateHold` has no restriction (confirmed, same as F2), but a prior finding from this program's own earlier reachability-checker work (`project_library_demo` memory, independently re-confirmed here against the current `dal.js`) establishes that the one-shot `ctx.bthread` spawning per `UserBook` entity means a *second* `createHold` for an *already-held identical pair* structurally never gets generated — a coverage gap in the model's generation mechanism, not a divergence to detect | No | N/A | N/A | **Name collision with old C2 only — not the same fault** |
| **C3** (FeatureFuzz) | After deleting the first of two books, the next creation reuses the surviving book's id | create 2 books → delete the first → create a third → read both | **Reachable, high confidence** — trivial create/delete/create composition, no special gating | No | No — every response is 2xx; the wrong *id reuse* is the only symptom | Yes | **Name collision with old C3 only — not the same fault** |

**Summary:** 12 of 15 reachable (6 at high confidence with direct ESS-scenario or tracked-state
backing: B6, F3, F4, F5, F6, C1, C3 — that's actually 7; B1, F1, F2 at moderate-to-high
confidence; B2-B5 reachable in principle but **not yet verified**); 1 confirmed **unreachable**
(C2, for a model-generation reason, not an oracle reason); 3 (B1, F1, F6) are **measurable with
the existing status-code-only oracle as-is**; the other 11 reachable faults all **require an
enhanced, body/state-aware oracle** — none are detectable by `replay_driver.py` today. Zero of the
15 depend on the removed fuzzing/malformed-request layer — every witness in
`verify_netbox_gitea.py`/`feature-mutants-v001/verify.py` uses only well-formed business
operations, consistent with `original.py`/`sut.py` being byte-identical. None were covered by any
previous experiment in this research program.

---

## Task 3 — Preserving doctoral research & smallest integration

**Nothing under `library/sut/` (historical paths), `library/feature-mutants-v001/`,
`library/mutants-v003/`, or any of their verification/oracle scripts was modified, rewritten, or
executed by this task.** All content above was read via `git show <commit>:<path>` into memory for
analysis only.

**Smallest integration work identified (not performed — pending approval):**

1. **B1-B6: zero new files needed.** `library/mutants-v003/mutants.py`/`original.py`/`replay.py`
   are already in our tree, untouched. The only missing piece is the 9-line convenience wrapper
   `library_sut_literature_v003.py`, and it is not actually required — `mutants.py --mode B1`
   (etc.) is the identical program.
2. **F1-F6: one new, self-contained 139-line file** (`library_sut_netbox_gitea.py`), copied
   verbatim (read-only, per Task 3) into an isolated location under `bug_detection_eval/` rather
   than into `library/sut/` itself, so nothing is added to Gera's/the doctoral researcher's own
   directory. It needs nothing else copied — it loads `mutants-v003/original.py` directly, already
   present.
3. **C1-C3 (FeatureFuzz): the `feature-mutants-v001/` directory (3 files, ~180 lines total)**
   copied verbatim into the same isolated location. This is the only fault family needing more
   than one file.
4. **No change to `replay_driver.py`** for the status-code layer (Task 1). For the body/state
   layer needed by 11 of the 15 faults, the smallest addition is a **new, separate** per-fault
   assertion module confined to `bug_detection_eval/` (never touching the doctoral researcher's own
   `verify.py`/`verify_netbox_gitea.py`), reusing their exact assertion *logic* (e.g. F2's
   `created["bookId"] == prior["bookId"]` check, C1's list-length comparison) adapted to read from
   a replayed trace's captured responses instead of their own hand-written witness call sequence.
5. **No change to `sut.py`, `interfaces.library.js`, `lib_stories.js`, `dal.js`,
   `ensemble-code.js`, any ranking function, State Coverage, or CTD** is needed or proposed by any
   of the above — every integration point is additive and confined to new files under
   `bug_detection_eval/`.

---

## Task 4 — Proposed evaluation design (not executed)

**Objective:** compare the six already-selected candidate ranking functions
(`mink3RankingFunction`, `mink5RankingFunction`, `hy2ProfileBLinearRankingFunction`,
`hy3ProfileALogRankingFunction`, `combinedCoverageFunctionV3`, `mink2RankingFunction`) on real
business-logic fault detection using the doctoral researcher's B/F/C faults, reusing existing
infrastructure and results wherever possible.

- **Common fault set, tiered by what's already verified:**
  - **Tier 1 (start here — reachable + measurable with zero oracle work):** B1, F1, F6.
  - **Tier 2 (reachable, high/moderate confidence, needs the new body/state assertion module from
    Task 3 item 4 — still small, well-defined checks per fault):** B6, F2, F3, F4, F5, C1, C3.
  - **Deferred (not yet verified reachable — needs a targeted trace check, e.g. a small
    `StrictGuidedRun`-style scenario, before inclusion):** B2, B3, B4, B5.
  - **Excluded (confirmed unreachable):** C2.
- **Equivalent replay budgets:** reuse the **same 3 existing 10-trace pools**
  (`ranking_eval_post_fuzzing/pools/pool{1,2,3}.json`, already generated, ~350MB each, with
  pre-computed exhaustive C(10,k) baselines already on disk) at **ensemble sizes 3 and 5**, exactly
  matching the two prior campaigns (`ranking_eval_ensemble3/`, `ranking_eval_post_fuzzing/`) —
  same pools, same sizes, so fault-detection results are directly comparable to the existing
  coverage/regret findings rather than introducing a new, incomparable sample.
- **Suitable oracle per fault:** status-code comparison (`replay_driver.py` as-is) for Tier 1;
  the new per-fault body/state assertion module (ported from `verify_netbox_gitea.py`/
  `feature-mutants-v001/verify.py`'s own logic, applied to replayed responses) for Tier 2.
- **Independent evaluation pools:** keep the 3 pools independent per-pool as before (no pooling
  across pools); run every selected ensemble from every ranking function against every Tier
  1/2 fault, on all 3 pools, at both ensemble sizes — the same cross-evaluation shape as the prior
  8×8 regret matrices, now an 8-faults × 6-functions matrix (plus the production default already
  tracked), separately at size 3 and size 5.
- **Controls for selection bias:** reuse the already-built exhaustive-baseline machinery
  (`exhaustive_baseline.js`, `*_exhaustive.csv`) to compute, per pool and fault, whether *any*
  ensemble of the given size reaches/triggers that fault at all (an upper bound independent of any
  ranking function) — this is what separates "this ranking function failed to detect it" from
  "no ensemble of this size could have detected it from this pool," mirroring Task 0's own
  saturation/reachability distinction.
- **Reuse of existing infrastructure and results:** no new mutants, no new pools, no new SUT logic
  — only the 2 new fault-SUT files (F-series, FeatureFuzz-series) and one new, additive assertion
  module.
- **Clear separation, fault reachability vs. detection effectiveness:** compute, per pool and
  fault, (a) **reachability** — does *any* trace in the pool structurally satisfy the fault's
  precondition sequence (a property of the pool alone, independent of any ranking function); then
  (b) **detection effectiveness** — of the ensembles each ranking function actually *selects*,
  what fraction include a reachability-satisfying trace *and* the oracle confirms the fault's
  specific divergence. Reporting only (b) without (a) would silently blame a ranking function for
  a pool-composition limit it had no way to overcome — exactly the mistake Task 0's saturation
  analysis was built to avoid for the earlier mutant set.

**No full experiment was run.** This section is a design only, per the task's explicit instruction.

---

## Final status

- Branch: `parameter-coverage-redesign`. HEAD: `b1bf56f` (unchanged by this task).
- `master`: `44adbe9` (unchanged).
- No new mutant generated or executed; no production file modified; no file under
  `library/sut/`, `library/mutants-v003/`, or any historical commit path was altered.
- Nothing staged, committed, merged, or pushed.
- Deliverable: this file,
  `library/provengo/meta-spec/tests/bug_detection_eval/DOCTORAL_SUT_INTEGRATION_REPORT.md`.

Waiting for approval before any implementation (copying the 2 new SUT files + building the Tier-2
assertion module) or any execution (Tier 1/2 replay runs).
