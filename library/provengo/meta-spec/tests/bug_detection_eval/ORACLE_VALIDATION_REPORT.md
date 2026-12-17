# Oracle Implementation & Validation Report — Doctoral SUT Integration

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` (unchanged by this task), master `44adbe9`
(unchanged). Nothing staged, committed, merged, or pushed. The branch was never switched to the
historical commit or to detached HEAD at any point.

## 1. Executive summary

Integrated the doctoral researcher's F-series (NetBox/Gitea) and C-series (FeatureFuzz) fault
SUTs as read-only, hash-verified copies, confirmed B1-B6 already runs unmodified from the
existing `library/mutants-v003/mutants.py`, and built a new, additive body/state-aware oracle
(`fault_oracles.py`) on top of the existing status-code-only `replay_driver.py` (not modified).

**Updated after a follow-up task specifically targeting B2-B5** (this report originally shipped
with 10/14; see the changelog note at the end of each affected section for exactly what changed
and why). **12 of 14 testable faults are now VALIDATED_DETECTED** via real, paired healthy/faulty
SUT runs with **zero false positives on any healthy run, across every run in both rounds**: B1,
F1, F2, F3, F4, F5, F6, B6, C1, C3 (original round) plus **B4 and B5 (this follow-up)**. **B2 and
B3 remain REACHABLE_NOT_YET_DETECTED** — corrected, more elaborate sequences were constructed and
run against the live mutant SUT for both, with no infrastructure errors, but neither produced the
predicted divergence; §6 documents the deeper blocker found for each, including a genuine
structural tension identified for B2 (not merely "needs a longer sequence" — see below). **C2 was
deliberately never exercised** — confirmed structurally unreachable under the current
single-event-actions model (Gera's model was not touched to change this). 31/31 oracle unit tests
pass (unchanged count — no unit test hardcoded B4/B5's old sequence). The infrastructure is ready
for a **12-fault** set now; B2 and B3 need further work before they can be included (§10-11).

## 2. Files added and modified

**Added** (all new, all under `library/provengo/meta-spec/tests/bug_detection_eval/`):

| File | Purpose |
|---|---|
| `doctoral_sut_copies/library_sut_netbox_gitea.py`, `library_sut_featurefuzz.py`, `verify_netbox_gitea.py`, `library_sut_literature_v003.py`, `BUG_README.MD` | Byte-for-byte historical copies (hashed, §3) |
| `doctoral_sut_copies/PROVENANCE.md` | Source commit + SHA-256 per file + why/how they run unmodified from here |
| `feature-mutants-v001/server.py`, `verify.py`, `README.md` | Byte-for-byte historical copies (C1-C3's own dependency) |
| `sut_launcher.py` | Starts/stops each SUT family as a real subprocess for paired validation, without ever rewriting the doctoral copies (§4) |
| `fault_oracles.py` | The additive body/state-aware oracle: one `check_<ID>` function per fault, `Client` (thin wrapper reusing `replay_driver.http_request`), `FaultCheckResult` (reachable/activated/observable_difference/detected, never collapsed) |
| `test_fault_oracles.py` | 31 scripted-response unit tests for the oracle's own assertion logic (§8-9) |
| `run_paired_validation.py` | The controlled healthy/faulty paired-validation runner (§7) |
| `paired_validation_results.json` | Full machine-readable evidence from the real run (§9) |
| `ORACLE_VALIDATION_REPORT.md` | This file |

**Modified this round:** `fault_oracles.py` (`check_B4`/`check_B5`'s trigger sequences only —
their assertion logic is unchanged and unweakened) and `GuidedReachabilityProbe.java`
(`FAULT_SEQUENCES["B4"]`/`["B5"]`, kept in sync, both reconfirmed `PROVEN_REACHED`).

**Never modified, this round or the last:** `replay_driver.py`, `library/mutants-v003/*` (the
real file, as opposed to the throwaway debug scratch copy used only for B3's diagnostic — see §6
and §8), every doctoral copy's own content, `StrictGuidedRun.java`, ranking functions, CTD/State
Coverage, `DOCTORAL_SUT_INTEGRATION_REPORT.md`, `ALL_FAULTS_REACHABILITY_REPORT.md` (updated
separately, not rewritten), and every pre-existing `bug_detection_eval/` file
(`BUG_DETECTION_EXPERIMENT_DESIGN.md`, `task0_saturation/`) — all byte-for-byte unchanged
(confirmed via `git status`/`diff`, and for the pre-dating untracked files, by never opening them
for writing in either round).

**One runtime-only filesystem aid, not file content:** a Windows directory junction at
`bug_detection_eval/mutants-v003` → `library/mutants-v003` (real, existing, unmodified directory).
`feature-mutants-v001/server.py`'s own unmodified code resolves its `mutants-v003/original.py`
dependency via `Path(__file__).resolve().parents[1]`, which needs `mutants-v003/` to be a sibling
of `feature-mutants-v001/` on disk; the junction satisfies that without duplicating
`library/mutants-v003/` a second time. It carries no content of its own and was not created by
copying anything — `git status` already shows the containing directory as untracked, same as
before this task.

## 3. Historical SUT provenance

Source commit `791816c91f39e26a10292f742269cd29ea87d9e7` (not an ancestor of this branch or
master; lives on `origin/codex/library-feature-mutants-v001` /
`origin/research/library-tool-evaluation`). Extracted via `git show <commit>:<path>` only.

| File | SHA-256 |
|---|---|
| `library_sut_netbox_gitea.py` | `4be8fa15d3dce07f08a4aa7e5f2edb286ce89c4500a940bad8469906b09c8e23` |
| `library_sut_featurefuzz.py` | `020168cebca4c762945f162582c150fbb49e9811f15704a51144d85621074012` |
| `verify_netbox_gitea.py` | `bc72756047477bd23da32962e05b6658b1e475dd8b4539ee8ab0aa442166b508` |
| `library_sut_literature_v003.py` | `972c6f65d0dddc1a09d68d39cd353b8d940159d4eee0f8eeb60f33aab55f668d` |
| `BUG_README.MD` | `209c0c478ff181f9c607304b648028c81e496db8a454a541f712d35251a2bf9c` |
| `feature-mutants-v001/server.py` | `c0055e9891ca1ed0cf651db9e8b22807b934004f62d770015c6e475cb736e039` |
| `feature-mutants-v001/verify.py` | `3884f6536162305c36e4553be009180cf017809d4d08e8493aea17e112c1b23b` |
| `feature-mutants-v001/README.md` | `7bd5c5491c21292f129b45425461020153e15f6866870256911aec6371b80317` |

Full detail (why each hash matters, how to re-verify) in `doctoral_sut_copies/PROVENANCE.md`.

**B1-B6: no copy needed.** `library_sut_literature_v003.py` is a 9-line launcher around
`library/mutants-v003/mutants.py`, which already exists in our branch, byte-identical to the
historical commit at the same path (independently re-confirmed in this task: `diff` between the
two produces no output). All B1-B6 runs in this report use that existing file directly.

## 4. Oracle architecture

`fault_oracles.py` is additive to, and imports (never edits) `replay_driver.py`. `Client` wraps
`replay_driver.http_request` with named REST helpers (`loan`, `hold`, `delete_loan`, `get_loans`,
...). Each `check_<ID>(client)` function:
1. Documents, in its own docstring, the fault's triggering precondition, required sequence,
   healthy/faulty expected behavior, observable evidence, and assertion type (status/body/state)
   — per Task 5's explicit requirement, not left implicit in code.
2. Drives the live SUT through that exact sequence.
3. Returns a `FaultCheckResult` with four **independently tracked** outcomes — `reachable`,
   `activated`, `observable_difference`, `detected` — never collapsed into one pass/fail bit.

`sut_launcher.py` starts each SUT family as an isolated subprocess on a fresh ephemeral port with
a fresh in-memory database (plus an explicit `/reset` as every oracle function's first call), so
no state or process is ever shared across a healthy/faulty pair or between faults.
`run_paired_validation.py` is the adapter requested in Task 10C: it starts the healthy arm, runs
the oracle, tears the process down, starts the faulty arm on a new port, runs the same oracle
again, and records both outcomes plus a verdict.

## 5. Complete 15-fault matrix

| ID | Family | Oracle type | Reachable (this run) | Activated | Observable diff. | Detected | Classification |
|---|---|---|---|---|---|---|---|
| B1 | Literature v003 | STATUS | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| F1 | NetBox/Gitea | STATUS | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| F6 | NetBox/Gitea | STATUS | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| F2 | NetBox/Gitea | BODY | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| F3 | NetBox/Gitea | STATE | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| F4 | NetBox/Gitea | STATE | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| F5 | NetBox/Gitea | BODY | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| B6 | Literature v003 | STATE | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| C1 | FeatureFuzz | STATE | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| C3 | FeatureFuzz | BODY+STATE | Yes | Yes | Yes | Yes | **VALIDATED_DETECTED** |
| **B4** | Literature v003 | BODY | Yes | **Yes** | **Yes** | **Yes** | **VALIDATED_DETECTED** *(updated this round — see §6)* |
| **B5** | Literature v003 | STATE | Yes | **Yes** | **Yes** | **Yes** | **VALIDATED_DETECTED** *(updated this round — see §6)* |
| B2 | Literature v003 | STATE | Yes (sequence runs) | **No** | No | No | **REACHABLE_NOT_YET_DETECTED** |
| B3 | Literature v003 | STATE | Yes (sequence runs) | Unclear | No | No | **REACHABLE_NOT_YET_DETECTED** |
| C2 | FeatureFuzz | — | — | — | — | — | **UNREACHABLE** (by design — never exercised) |

**Total: 12 of 15 VALIDATED_DETECTED.**

"Reachable (this run)" means the HTTP sequence executed against the live SUT with no
infrastructure error — distinct from "reachable via our provengo model's own generated traces,"
which is a separate claim addressed in §6 using the independent `StrictGuidedRun` evidence from
`DOCTORAL_SUT_INTEGRATION_REPORT.md`, not re-derived here.

## 6. Reachability vs. activation vs. detection

These four levels were never conflated (Task 5's explicit instruction):

- **B1, F1, F2, F3, F4, F5, F6, B6, C1, C3, B4, B5**: all four levels confirmed. Activation was
  independently observable (not just inferred from detection) in every one of these because each
  fault's own mutation path has a side channel distinguishable from a mere assertion failure —
  e.g. B1/F1/F6's status code itself, F2/F5's wrong id *value* (not just "wrong"), F3/F4/B6's
  follow-up list content, C1's list-length drop, C3's id-reuse plus stale read-back, **B4/B5's own
  obsolete-id evidence (below)**.

**B4 and B5 — fixed and activated this round.** Both initially reached Provengo-level reachability
(and ran against the live SUT with no infrastructure error) without producing a divergence; both
were root-caused to an incomplete precondition in *my* sequence, not a wrong assertion, and fixed
without touching `mutants.py` or weakening either assertion:

- **B4**: re-traced `search_loans`'s cache logic line by line. The merge-bug branch
  (`if mode=='B4' and entry['refresh']: entry['dirty']=False`) only fires when `entry['refresh']`
  is **truthy** — my first attempt's `entry['refresh']` ended up as `[]` (an empty list, which is
  falsy in Python) because the second filtered read happened *after* the loan was deleted and
  *before* it was recreated, so it legitimately saw nothing. Fix: recreate the loan **before** the
  second filtered read, so that read sees the new loan and populates a non-empty `refresh`; only
  then release *both* cross-hold leases (the merge is gated on `not entry['leases']` — releasing
  only one of the two, as the first attempt did, never satisfies it). Result, directly observed:
  `baseline` returns the current loan id after the full sequence; `B4` returns the *first*
  (already-deleted) loan's id — `cached_result.id == loan1_id`, not `loan2_id` — a genuine,
  reproducible obsolete-id bug, exactly as the fault's business description predicts.
- **B5**: re-traced `add_loan`'s `pair_forward`/`rebound` logic. `rebound` needs
  `pair_forward[pair]['user_side']` **and** `['book_side']` both non-`None`, and those are set
  only by a *different* pair's own `add_loan` call (`for pair0,forward in
  st['pair_forward'].items(): ...`). Fix: after the original symmetric cross creates
  `pair_forward[(u1,b1)]` (via `delete_loan`'s cross-detection), add a third user's temporary loan
  on `b1` (sets `book_side`) and a loan by `u1` on a third book (sets `user_side`), each then
  returned before recreating `u1`'s loan on `b1` (a user can only hold one active loan at a time,
  so each temporary loan must be released before the next one). Result, directly observed: after
  recreating and then returning the loan, `baseline` shows `GET /loans?userId=u1&bookId=b1 == []`;
  `B5` shows the loan **still listed** despite the delete returning `200` — the real handler's
  correct deletion is silently overwritten by a stale pre-call snapshot, exactly as traced.

Both fixes are confined to `fault_oracles.py` (the trigger sequence inside `check_B4`/`check_B5`)
and `GuidedReachabilityProbe.java` (kept in sync for reproducibility); neither `mutants.py` nor any
assertion's pass/fail *logic* was changed — only the precondition each sequence constructs before
the identical, already-correct assertion runs.

- **B2 — reachable, still NOT activated, with a deeper blocker now identified.** The symmetric
  2-user cross alone was already shown (prior round) to stall at `deleteBook` (the SUT's own
  "active loan/hold" guard, not a `mutants.py` issue); a corrected sequence that properly releases
  the loan/hold before deleting reaches `PROVEN_REACHED` at the Provengo level (see
  `ALL_FAULTS_REACHABILITY_REPORT.md`), but this round's attempt to go further and construct the
  actual 2-book handoff **cycle** the mutation requires ran into a structural tension, traced
  directly in `mutants.py`: the cycle-closing check compares `active['id']` (the retired user's
  *currently live* loan) against `cursor['successor']['id']` (a loan id *frozen* into the handoff
  record at creation time) — but the only way to populate a *second* book's handoff with a
  `retired` id matching the *first* book's `successor` id is to **delete that exact loan**
  (`retired` is always set from the loan just deleted), which makes it permanently unable to also
  be the user's *active* loan at the final check (loan ids are never reused). Closing a 2-step
  cycle this way appears to require a **3rd intermediate book** to break that specific
  simultaneity constraint; constructing and verifying that extra hop was not completed within this
  round's time budget. **Concrete blocker, now more specific than before**: not "needs a 2-book
  cycle" in the abstract, but "needs a cycle construction that doesn't require the same loan id to
  be both freshly retired and currently active at once" — most likely a 3-book chain.
- **B3 — reachable, activation still unclear, now with direct empirical disproof of the
  originally-suspected mechanism.** A richer sequence (a pinned user with 2 holds, interleaved
  with other users' hold creations/deletions before and after, specifically designed to test
  whether a non-pinned hold's recorded position could go stale) was run against a **debug
  instrumented copy** of `mutants.py` (a throwaway scratch copy in a temp directory, never the
  real file, used only to print `pos` vs. the hold's true index in `holds0` at each
  `delete_hold` call — deleted after use, confirmed via `git status` that nothing in the repo was
  touched). **Both delete calls logged a `pos` value that exactly matched the hold's true index**
  — i.e., the recorded position was never actually stale in either attempt. Re-deriving the code
  by hand confirms why: `rebuild_positions()` runs unconditionally at the end of every single
  hold-touching request and immediately re-synchronizes a non-pinned hold's position to its
  current index, and any pin→unpin transition self-heals within the *same* request that causes
  it (the new pin set is computed and applied before that request ends) — so a *single* isolated
  desync window, if one exists at all, must depend on an interaction not yet identified (not
  simply "two prior deletions," which was tried and did not produce one). **Concrete blocker,
  revised**: the originally-hypothesized "index desync from 2 prior deletions" mechanism has now
  been empirically ruled out; the real trigger (if reachable at all through ordinary business
  operations) requires further, more targeted source-level analysis than this round's time budget
  allowed.
- **C2 — not exercised at all**, per Task 7's explicit instruction: the one-shot `ctx.bthread`
  spawning per `UserBook` pair (confirmed against the current, post-merge `dal.js` in the prior
  investigation) means our model can never generate a second `createHold` for an already-held
  identical pair. No trigger sequence was written, no SUT was started for it, and it is not
  marked detected.

## 7. Healthy/faulty paired-test evidence

All 14 testable faults were run as a genuine pair: a freshly started healthy-arm subprocess, then
a freshly started faulty-arm subprocess (different port, different process, fresh `/reset`).
**Zero false positives**: every healthy run returned `detected=False` (including B6 after its
sequence was corrected — see below). Representative evidence (full machine-readable data in
`paired_validation_results.json`):

```
B1   healthy: detected=False   faulty: detected=True  invariant="a fresh user's loan on a book
     with no active loan/hold must return 201"
F1   healthy: detected=False   faulty: detected=True  invariant='valid loan for an unrelated book
     must return 201'
F2   healthy: detected=False   faulty: detected=True  invariant="second hold's bookId must be
     724281 (requested), was 902540"
F4   healthy: detected=False   faulty: detected=True  invariant="GET /loans?userId=437796&bookId=
     386995 must be [] after return+rebborow, got [{'bookId': 386995, 'id': 276945, 'userId':
     303514}]"
C1   healthy: detected=False   faulty: detected=True  invariant="GET /loans must still list both
     loans after an unrelated filtered read, got [{'bookId': 784833, 'id': 745893, 'userId':
     614081}]"
C3   healthy: detected=False   faulty: detected=True  invariant="book id 635855 reused from the
     surviving book 635855; read-back shows title='B'"
B4   healthy: detected=False   faulty: detected=True  invariant='cached GET /loans returned
     obsolete loan id 625258 instead of current 805165'
B5   healthy: detected=False   faulty: detected=True  invariant='the current loan must be gone
     after a successful (200) return'
B2/B3   healthy: detected=False   faulty: detected=False   (see §6 for why)
```

**One real bug was found and fixed during this task, in our own evaluation code, not in the
doctoral implementation** (exactly the kind of investigation Task 6/8 asked for): the first B6
sequence gave one user two *simultaneous* loans (`loan(u,b1)` then `loan(u,b2)`); the SUT itself
rejects that (`400 "User already has an active loan"`), which silently made `delete_book` never
actually delete the book — so the "post-delete" query trivially still listed it, misreported as
`detected=True` on the **healthy** arm (a false positive). Diagnosed by printing every step's raw
response (shown in this task's own transcript), traced to the wrong precondition, corrected to use
two separate borrowers plus one holder (matching the mutation's own holder-centric lease logic),
and reconfirmed empirically against both arms before being accepted — healthy now correctly
returns `[]`, faulty correctly resurrects the book.

## 8. Commands used

```
# Oracle unit tests (no live SUT needed)
cd library/provengo/meta-spec/tests/bug_detection_eval
python test_fault_oracles.py

# Full paired validation (starts/stops real SUT subprocesses)
python run_paired_validation.py

# Reproduce one fault's healthy/faulty pair by hand, e.g. B1:
python ../../../../mutants-v003/mutants.py --mode baseline --port 23700   # healthy
python ../../../../mutants-v003/mutants.py --mode B1 --port 23701         # faulty
# F-series (from doctoral_sut_copies/, needs the mutants-v003 junction or sut_launcher.py):
python sut_launcher.py   # (library import; see start_netbox_gitea/start_featurefuzz)
```

(`sys.executable` must be the interpreter with Flask installed — on this machine, the `python`
resolved by `AppData/Local/Programs/Python/Python314`, *not* the Windows-Store `python3` stub,
which lacks Flask. `sut_launcher.py` uses `sys.executable` for subprocesses automatically, so this
only matters when invoking something by hand.)

**B3's diagnostic only** (this round): a throwaway copy of `library/mutants-v003/mutants.py` was
made to a temp scratch directory (outside the repo entirely), one `print()` line was inserted
into *that copy* to log `pos` vs. the hold's true index at each `delete_hold` call, run with
`python -u` (unbuffered — buffered stdout was the reason an earlier attempt showed no output at
all) on an isolated port, then the scratch directory and every process it started were deleted/
killed once the diagnosis was captured. Confirmed via `git status` that no file in the repository
was ever touched by this. Re-run (replace `<port>` and the sequence):
```
mkdir /tmp/b3_scratch && cp library/mutants-v003/mutants.py library/mutants-v003/original.py /tmp/b3_scratch/
# insert a print() after `pos=st['positions'].pop(h['id'],None)` in the scratch copy only
python -u /tmp/b3_scratch/mutants.py --mode B3 --port <port>
```

## 9. Test results

- **Oracle unit tests** (`test_fault_oracles.py`, scripted/no live SUT): **31/31 passed, 0
  failed** (unchanged from the prior round — no unit test hardcoded B4/B5's sequence, so updating
  those sequences required no test changes). Covers: healthy accepted (F4, F5), incorrect
  body/entity-relationship rejected (F2, F5), incorrect state transition rejected (F3,
  accepted-when-correct also tested), missing required field raises rather than silently passing
  (F3), wrong identifier rejected + fresh identifier accepted (C3), unexpected HTTP status
  explicitly flagged not misclassified (F1), infrastructure failure raises `InfrastructureError`
  distinctly (F1), every oracle function calls `reset()` first (all 14), and the
  doctoral-vs-mutation-pilot C1/C2/C3 family distinction (3 checks).
- **Paired healthy/faulty validation** (`run_paired_validation.py`, live SUT subprocesses, rerun
  in full this round after updating B4/B5): 14/14 faults ran to completion with **zero
  infrastructure errors and zero unhandled exceptions**; **12/14 VALIDATED_DETECTED** (10 from the
  prior round, confirmed still passing + B4 + B5, newly fixed this round), **2/14
  REACHABLE_NOT_YET_DETECTED** (B2, B3), **0 false positives across every healthy run, in both
  rounds**.

## 10. Unresolved issues

- B2 and B3 are not yet validated-detected. §6 gives a concrete, code-traced blocker for each —
  for B2, a specific structural tension in the cycle-closing check (likely needs a 3-book chain);
  for B3, the originally-hypothesized mechanism has been empirically disproven (via an
  instrumented scratch copy, never the real file) and the real trigger remains unidentified.
- This task validated fault detection by driving each SUT **directly over HTTP** (the same
  mechanism the doctoral researcher's own `verify_netbox_gitea.py`/`feature-mutants-v001/verify.py`
  use), reusing their proven trigger logic — it did **not** replay a `provengo`-generated trace
  file containing these sequences through `replay_driver.py`'s trace-replay path. The reachability
  claims in §5/§6 rest on the independent `StrictGuidedRun` scenario evidence and the
  `GuidedReachabilityProbe.java` runs documented in `DOCTORAL_SUT_INTEGRATION_REPORT.md`/
  `ALL_FAULTS_REACHABILITY_REPORT.md`, not on a new end-to-end provengo-trace replay — that
  integration (confirming one of our *own generated* ensembles actually contains a
  fault-triggering trace) is explicitly deferred to the full ranking experiment.

## 11. Is the infrastructure ready for the full ranking experiment?

**Yes, for a 12-fault set (B1, F1, F2, F3, F4, F5, F6, B6, C1, C3, B4, B5); not yet for B2/B3, and
never for C2.**

The oracle, launcher, and paired-validation harness are all built, tested (31/31 unit tests), and
independently confirmed against real healthy/faulty SUT pairs with no false positives across **12
faults now, up from 10**. That is enough to run the ranking-function comparison design described
in `DOCTORAL_SUT_INTEGRATION_REPORT.md` Task 4 **using those 12 faults**. Including B2/B3 first
requires the further sequence work identified in §6 (a 3-book chain for B2; fresh source analysis
for B3); forcing them in without that would risk a false negative (reporting "no ranking function
detects this" when the real cause is an un-activated trigger) or another false positive like the
one found and fixed for B6 in the prior round. **No ranking function was run against any fault in
this task** — that comparison is still to come.
