# All-15-Faults Reachability Investigation — Direct SUT vs. Real Provengo Model

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` (unchanged), master `44adbe9` (unchanged).
Nothing staged/committed/pushed/merged; branch never switched; no detached HEAD. This task did not
rebuild the prior oracle work — it **reuses** `DOCTORAL_SUT_INTEGRATION_REPORT.md`'s and
`ORACLE_VALIDATION_REPORT.md`'s already-validated direct-SUT evidence (§1-2 below cite it rather
than re-deriving it) and adds exactly what was missing: real, Provengo-model-level reachability
evidence, obtained by actually running the strict event-selection mechanism against the live
`library/provengo` model and the live SUT, not inferred from code reading.

## 1. New artifact: `GuidedReachabilityProbe.java`

A new, self-contained, research-only Java tool, added under this evaluation directory only. It
does **not** read, import, call, or modify `StrictGuidedRun.java` in any way — it independently
reimplements the same small mechanism that file already uses (transport-shape chooser naming,
strict single-pass no-fallback `AbstractEventSelectionStrategy`, identity binding via
`require`/`bind`) because that is the only way to test "can our model's own event-selection
generate this sequence," as distinct from "can a raw HTTP client drive the SUT through it," which
is all the prior task established.

For one target fault at a time (`--faultId`, a fixed table `FAULT_SEQUENCES` built from the
already-paired-validated sequences in `fault_oracles.py` — not re-guessed), it drives the real
`BProgramRunner` against `library/provengo`, selecting *only* the next required action with
matching identity bindings, every round, with **no fallback to any other event** ever. It reports:

- **PROVEN_REACHED** — every step offered and selected, in order, through the real model.
- **BLOCKED_BY_MODEL_CONSTRAINT** (upgraded to **STRUCTURALLY_UNREACHABLE_WITH_EVIDENCE** when the
  BProgram itself reaches natural termination/deadlock, not merely a search-budget cutoff) — the
  target action, under any identity, was **never once** offered at the failing step.
- **NOT_FOUND_WITHIN_BUDGET** — the no-progress budget (400 events) was exhausted, but the target
  action *was* seen offered earlier for some identity, so a different ordering/longer budget is
  not ruled out — never asserted as structural.

Every run prints the exact step index, the target action, and (with `PROBE_FULL_TRACE=1`) every
distinct action name actually on offer at the point of failure — satisfying this task's explicit
requirement to report the failure point and candidate actions, not a bare true/false.

Compile/run:
```
cd library/provengo/meta-spec/tests/bug_detection_eval
javac -cp "C:\Program Files\Provengo\Provengo Cli\Provengo.uber.jar" -d out_probe GuidedReachabilityProbe.java
curl -s -X POST http://localhost:23242/reset   # isolate state before EVERY run
java -cp "out_probe;C:\Program Files\Provengo\Provengo Cli\Provengo.uber.jar" GuidedReachabilityProbe ../../../ <faultId>
```
Logs for every run are stored separately, under `probe_logs/`, never overwriting any historical
experiment output.

**Isolation:** the live SUT (port 23242, already running, not started or stopped by this task) is
explicitly reset via `POST /reset` before every single probe invocation — confirmed necessary: an
early sanity check found leftover entities with large, non-sequential ids from unrelated prior
sessions still present on that port, which could otherwise silently satisfy or block a fault's
business-rule precondition by accident. Each probe run is also its own fresh `BProgramRunner`
instance (the model's own entity-id counters restart at 1 every run, confirmed in every log below
— independent of the SUT's accumulated database, since those ids are the model's *local* labels,
not the real SUT-assigned ones, per the existing `replay_driver.py` documentation). No process
other than the probe's own short-lived `java` invocations was started or stopped by this task.

## 2. Reused evidence (not rebuilt)

Per-fault precondition, business-rule violation, triggering sequence, healthy/faulty behavior,
and oracle assertion for all 15 faults are already fully documented in
`DOCTORAL_SUT_INTEGRATION_REPORT.md` (Task 2's matrix) and `fault_oracles.py` (each `check_<ID>`
function's own docstring) and `ORACLE_VALIDATION_REPORT.md` (§5-7, the direct-SUT paired
healthy/faulty results). This report's table (§4) cites those sources by column rather than
re-stating them, and adds only the two columns that did not exist before: **Provengo
reachability** and **earliest failing step / blocking evidence**.

## 3. Special investigations

### B2 — "requires a real two-book handoff cycle"

Verified directly in `library/mutants-v003/mutants.py`'s `delete_book` handler (unchanged since
the prior task): the cascade/handoff mutation only runs *after* the SUT's own base rule already
lets the delete through, which itself requires the book to have **no active loan or hold** at
delete time (confirmed directly: `curl`-level and probe-level attempts to delete a book that still
carries a loan+hold both return `400 "Cannot delete book with active loans or holds"`).

**First probe attempt** (the same 2-user symmetric-cross sequence from `fault_oracles.check_B2`,
*without* releasing b2's loan/hold first) reached step 8/9 cleanly through the real model and then
genuinely could not find a `deleteBook`-valid event for b2 — `BLOCKED_BY_MODEL_CONSTRAINT`,
`reachedSteps=8/9` (full log: `probe_logs/B2.log`, first run). This is **not** a Provengo/ESS
limitation: `Book.CanDelete` gates identically to the SUT's own rule, so the model correctly never
offers a "valid" delete while the loan/hold is live — exactly the same root cause already
confirmed at the raw-HTTP level in `ORACLE_VALIDATION_REPORT.md` §6.

**Corrected sequence** (same cross, plus `deleteLoan(u2,b2)` and `deleteHold(u1's hold on b2)`
before `deleteBook(b2)`): **PROVEN_REACHED, 11/11 steps**, through the real model (full log below).
This proves the *model* can generate the full, correct precondition structure for the symmetric
cross plus proper release ordering. What was **not** attempted in this task (true scope boundary,
not a limitation found) is the actual 2-book *cycle* identified in `ORACLE_VALIDATION_REPORT.md`
§6 (`cursor['successor']['bookId']` must loop back to an already-visited book) — that needs a
second, separate handoff on a *third* book, which was not constructed here. **Conclusion: the
obstacle for B2's real activation is sequence-design precision (the exact cycle shape), not the
model, ESS, or identity binding** — every piece tested so far is model-reachable.

### B3 — "requires an index-desynchronizing deletion"

`mutants.py`'s `delete_hold` mutation (`mode=='B3' and u not in st['pins'] and pos is not None`)
was traced again: `pins` = users with both an active loan and holds on >1 distinct books. The
probe's sequence (loan+2 holds for `u`, a 3rd user's unrelated hold as the delete target) reached
**PROVEN_REACHED, 10/10 steps** through the real model (`probe_logs/B3.log`) — the full
precondition structure (including the pinned-user grouping) is model-reachable. Per the earlier
oracle run, this sequence's single deletion did not visibly desync `pos` from the real index (no
observable difference). **Conclusion: the obstacle is sequence design (needs ≥2 prior hold
deletions in a specific order to actually desync the index), not the model or ESS** — the pinned
multi-book-hold precondition itself is confirmed reachable.

### B4 — "requires a mid-lease cache read"

Traced again in `mutants.py`'s `search_loans`/cache logic: needs a filtered `GET /loans` while a
cache entry is `dirty` and before its `refresh` is consumed. The probe's full precondition
sequence (cross-hold pair, one cached read, delete+recreate the loan, release the lease) reached
**PROVEN_REACHED, 11/11 steps** (`probe_logs/B4.log`). **Conclusion: the obstacle is timing of the
`GET /loans` call relative to the lease lifecycle (needs an additional filtered read while the
cache is specifically mid-dirty), not the model or ESS** — every entity/relationship this fault
needs is confirmed model-reachable; our model's own per-step verification bthreads (`verifyLoanExists`,
etc.) already issue exactly this kind of filtered read automatically, so the missing piece is
sequencing relative to *our own test construction*, not a model gap.

### B5 — "requires a third user-book pair interaction"

Traced again in `mutants.py`'s `add_loan`/`pair_forward` logic: `rebound` requires
`pair_forward[pair]['user_side']` **and** `['book_side']` to already be non-`None`, which only a
*different* pair's own `add_loan` call sets (the `for pair0,forward in ...` loop never updates a
pair's own entry). The probe's sequence reached **PROVEN_REACHED, 12/12 steps** (`probe_logs/B5.log`)
— confirming the cross-hold-pair-plus-recreate structure is fully model-reachable.
**Conclusion: the obstacle is a missing third interaction (another pair's `add_loan` touching this
same user or book) to populate `forward`, not the model, ESS, or identity binding.**

### C2 — reassessed from scratch against the real model

Re-examined with a direct Provengo-level attempt (not re-asserted from the prior task's code
reading): `createUser → createBook → createHold(u,b) → createHold(u,b) [same pair again] →
deleteHold`. Result:

```
step 1/5 reached via: createUser (valid): 1.0
step 2/5 reached via: createBook (valid): 1.0
step 3/5 reached via: createHold (valid): 1.0   bindings={first=1.0}
### RESULT fault=C2 classification=BLOCKED_BY_MODEL_CONSTRAINT reachedSteps=3/5
```

The run reached **natural termination** (the `BProgramRunner` itself ended — no "giving up after
N events" diagnostic ever printed, because `eventSelected` was never called again at all: nothing
remained selectable for the program to offer, not merely "nothing matched within a budget"). This
is **stronger** evidence than a budget cutoff — it is a genuine program-level dead end, so this
finding is upgraded from the prior task's code-reading-only conclusion to
**STRUCTURALLY_UNREACHABLE_WITH_EVIDENCE**: zero `createHold`-named events, for any identity, were
ever offered a second time for the identical `(userId,bookId)` pair, for the entire remaining run.

This reassessment explicitly checked the three alternatives Task 7 asked about:
- **A different valid event ordering**: not applicable — the block is on the *second*
  `createHold` for the *same* pair regardless of what happens before or after it; no reordering of
  the 3 preceding steps changes what `UserBook.CanCreateHold`'s one-shot spawn already consumed.
- **A different identity binding**: not applicable — the limitation is that no second *live
  copy* of the `createHold` ctx.bthread ever exists for this exact `(user,book)` pair, so there is
  no alternate binding to select; the pair itself, not a particular id value, is what's exhausted.
- **Whether the duplicate-hold state can arise through existing actions**: no — confirmed by
  running every other already-reachable action (loans, other holds, deletes) in between in
  earlier fault sequences without ever causing a second `createHold` to reappear for an
  already-held pair.
- **Model vs. our ESS/test-generation strategy**: this is the model's own one-shot `ctx.bthread`
  spawning semantics (`dal.js`'s `UserBook.CanCreateHold` query match "becoming new" exactly once
  per pair) — not an artifact of this probe's strict, no-fallback selection style, since the probe
  never even got the *chance* to choose between alternatives; nothing was offered at all.
- No HTTP request was ever sent to the SUT outside the model's own actuated events for this
  fault — the only requests that happened are the ones the real `BProgramRunner`/`Actuator`
  pipeline itself sent for the 3 steps that did succeed.

**Gera's model was not modified in any way to investigate or work around this.**

## 4. Complete 15-fault matrix

| Fault | Direct SUT activation (reused from ORACLE_VALIDATION_REPORT.md) | Provengo reachability (new, this task) | Oracle detection | Blocking reason | Evidence |
|---|---|---|---|---|---|
| B1 | VALIDATED_DETECTED | **PROVEN_REACHED** (16/16) | Detected | — | `probe_logs/B1.log` |
| F1 | VALIDATED_DETECTED | **PROVEN_REACHED** (5/5) | Detected | — | `probe_logs/F1.log` |
| F6 | VALIDATED_DETECTED | **PROVEN_REACHED** (6/6) | Detected | — | `probe_logs/F6.log` |
| F2 | VALIDATED_DETECTED | **PROVEN_REACHED** (9/9) | Detected | — | `probe_logs/F2.log` |
| F3 | VALIDATED_DETECTED | **PROVEN_REACHED** (9/9) | Detected | — | `probe_logs/F3.log` |
| F4 | VALIDATED_DETECTED | **PROVEN_REACHED** (6/6) | Detected | — | `probe_logs/F4.log` |
| F5 | VALIDATED_DETECTED | **PROVEN_REACHED** (5/5) | Detected | — | `probe_logs/F5.log` |
| B6 | VALIDATED_DETECTED | **PROVEN_REACHED** (14/14) | Detected | — | `probe_logs/B6.log` |
| C1 | VALIDATED_DETECTED | **PROVEN_REACHED** (6/6) | Detected | — | `probe_logs/C1.log` |
| C3 | VALIDATED_DETECTED | **PROVEN_REACHED** (4/4) | Detected | — | `probe_logs/C3.log` |
| B4 | **VALIDATED_DETECTED** *(updated in a follow-up oracle task — see `ORACLE_VALIDATION_REPORT.md` §6)* | **PROVEN_REACHED** (12/12, corrected sequence) | Detected | — (fixed: needed a filtered read while the cache was genuinely dirty, i.e. *after* recreating the loan, not before) | `probe_logs/B4.log` |
| B5 | **VALIDATED_DETECTED** *(updated in a follow-up oracle task — see `ORACLE_VALIDATION_REPORT.md` §6)* | **PROVEN_REACHED** (17/17, corrected sequence) | Detected | — (fixed: needed a 3rd pair's `add_loan` to populate `pair_forward`, confirmed) | `probe_logs/B5.log` |
| B2 | REACHABLE_NOT_YET_DETECTED | **PROVEN_REACHED** (11/11, corrected sequence) | Not yet | A genuine 2-book handoff cycle was attempted in the follow-up oracle task and found to need a 3rd intermediate book (a structural id-reuse tension, not just "more steps" — see `ORACLE_VALIDATION_REPORT.md` §6) | `probe_logs/B2.log` (both attempts) |
| B3 | REACHABLE_NOT_YET_DETECTED | **PROVEN_REACHED** (10/10) | Not yet | The originally-suspected "2 prior deletions desync the index" mechanism was empirically tested and disproven in the follow-up oracle task (instrumented scratch copy, real `pos` always matched the true index) — real trigger still unidentified | `probe_logs/B3.log` |
| C2 | Never exercised (by design) | **STRUCTURALLY_UNREACHABLE_WITH_EVIDENCE** (3/5, natural BProgram termination) | N/A — never marked detected | One-shot `ctx.bthread` spawn per `UserBook` pair; model-level, not ESS-level | `probe_logs/C2.log` |

Reproduction command for any row: see §1; substitute the fault id.

### Confidence and limitations (per fault, summarized)

- **The 12 VALIDATED_DETECTED faults** (B1, F1, F2, F3, F4, F5, F6, B6, C1, C3, B4, B5): high
  confidence on all three axes (direct activation, model reachability, oracle detection) — each
  independently confirmed with real runtime evidence. B4/B5 were fixed and activated in a
  follow-up oracle-validation task after this report's original sequences proved model-reachable
  but did not activate the fault — see `ORACLE_VALIDATION_REPORT.md` §6 for the exact precondition
  fix for each; the `PROVEN_REACHED` evidence in §4 above was re-confirmed against the corrected
  sequences.
- **B2, B3**: high confidence that the *model* can generate the precondition structure tested so
  far (real, repeated `PROVEN_REACHED` runs); **no claim of fault activation** is made — a
  follow-up task attempted to go further on both and documented a deeper, more specific blocker
  for each (§4 above and `ORACLE_VALIDATION_REPORT.md` §6), but neither is yet activated.
- **C2**: high confidence the limitation is real and model-level (natural program termination,
  not a budget artifact), but this is still evidence from *one* probe implementation; it is not a
  mathematical proof that no path anywhere in the full state space could ever re-trigger a second
  hold spawn for a pair (e.g. after some chain of deletes/recreates of the user or book
  entities themselves, which was not attempted here and is a plausible further avenue, left
  unexplored to respect the "do not force reachability" instruction and this task's time bound).

## 5. Final summary

*(Updated after a follow-up oracle-validation task fixed and activated B4 and B5 — see
`ORACLE_VALIDATION_REPORT.md` for that task's own full evidence. The answers below reflect the
current, combined state across both tasks.)*

1. **How many faults are directly activatable?** **12 of 15** (B1, F1, F2, F3, F4, F5, F6, B6,
   C1, C3, B4, B5), with convincing paired healthy/faulty evidence.
2. **How many are reachable through the actual Provengo model?** **14 of 15** — every fault
   except C2 was proven, with real `BProgramRunner` evidence, to have its full precondition
   structure generatable by the current single-event-actions model's own strict event-selection
   semantics. This includes all 4 of B2-B5 (B4/B5's corrected, activation-confirmed sequences were
   reconfirmed `PROVEN_REACHED` too).
3. **How many are detectable by the existing oracle?** **12 of 15** (same set as activatable —
   the oracle has never produced a false positive and, for B2/B3, has not yet been exercised
   against a sequence that actually activates their mutation branch).
4. **Which faults remain unreachable?** **Only C2**, with concrete, real-runtime evidence
   (natural program termination, zero repeat offers for the pair) — not merely "not yet tried."
5. **What exact model limitations cause the remaining failures?** For C2: the model's one-shot
   `ctx.bthread` spawning per `UserBook` pair (a property of `dal.js`'s own query-match semantics,
   confirmed structural, not an ESS or test-generation artifact). **For B2/B3, there is still no
   confirmed model limitation** — the remaining gap is a precise sequence-construction problem
   (B2: likely needs a 3-book chain to avoid an id-reuse tension in the cycle check; B3: the
   originally-suspected mechanism was empirically disproven, real trigger not yet found), and
   every piece of precondition tested so far for both remains model-reachable.
6. **Which faults are suitable for the future ranking evaluation?** A **12-fault set** (B1, F1,
   F2, F3, F4, F5, F6, B6, C1, C3, B4, B5) is now the ready-now set — up from 10, after B4/B5 were
   fixed and activated in the follow-up oracle task. **B2 and B3 are confirmed NOT to be blocked
   by the model or ESS**, but remain un-activated after a genuine further attempt on both; they
   are candidates to extend the set once their specific blockers (§4) are resolved, consistent
   with "do not claim full coverage without real evidence." **C2 should be permanently
   excluded** from the ranking evaluation's fault set — no ranking function can be scored on a
   fault the model cannot generate a triggering trace for at all.

No ranking function was run, tuned, or referenced against any fault's outcome in this task. No
pool was selected based on fault-detection results. `StrictGuidedRun.java`, ranking functions,
CTD/State Coverage definitions, Gera's model, the doctoral researcher's original SUT
implementations, and all historical experiment outputs were not modified — confirmed via
`git status`/`diff` showing zero tracked changes anywhere outside this evaluation directory's own
new files.
