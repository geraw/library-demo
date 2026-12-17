# 05 — Fault Activation Analysis (Stage 2)

Distinguishing, for every fault, the three questions Part 2.2 of the master brief requires kept
separate: (1) is the faulty implementation present, (2) does some scenario activate it, (3) does
the Oracle detect that activation. A fault not activated must never be reported as an Oracle
failure, and (new emphasis added by this audit) a fault whose Oracle IS validated must never be
silently left out of the pipeline that scores real experiments without that being disclosed.

## 1. Faults where all three are true and the pipeline uses them (10)

B1, F1, F2, F3, F4, F5, F6, C1, C3, and — with the caveat below — B2 are each: implementation
present (confirmed in `mutants.py` / doctoral SUT copies), activatable (real divergence observed
on a live faulty SUT, `ORACLE_VALIDATION_REPORT.md` §7), detected by their Oracle (same evidence),
and wired into the generic per-trace pipeline actually used by Phase 2-9's experiments
(`evaluate_selected_ensemble.py`'s `FROZEN_FAULT_INVENTORY`).

**B2's inclusion in that list is literal, not functional**: B2 IS present in
`FROZEN_FAULT_INVENTORY` and `state_fault_adapters.py`'s `FINDERS`/`DETECTORS`, so the pipeline
*will* run the B2 check against generated traces — but since B2's own dedicated oracle has never
once produced a real activation (see below), every real experiment's B2 column should be expected
to read `NOT_DETECTED` or `NOT_APPLICABLE` on essentially every ensemble, not because the pipeline
is broken but because the fault itself has not been shown to activate under any sequence tried so
far, scripted or generated. This nuance (wired in, but not yet capable of firing) matters for
Stage 2's own counting: B2 should not be read as contributing real detection evidence in any of
Phase 2-9's historical "B2: DETECTED" claims without checking whether any actual run ever recorded
`DETECTED` for it — that check is deferred to Stage 10 (historical conclusion reassessment), not
repeated here since it requires searching raw per-pool JSON, which is a Stage-10-scale task.

## 2. Faults validated by direct oracle but never activated (B2, B3)

**B2**: implementation present; **not yet activated**. `ORACLE_VALIDATION_REPORT.md` §6 traces the
exact blocker directly in `mutants.py`'s `delete_book` cascade logic: the cycle-closing check
compares `active['id']` (a loan id that must currently be live) against
`cursor['successor']['id']` (an id frozen into a handoff record at the moment it was retired) —
and the *only* way to populate a second book's handoff with a `retired` id matching the first
book's `successor` id is to delete that exact loan, which structurally prevents it from also being
"currently active" at the final check. This is a genuine **id-reuse tension in the 2-book cycle
shape itself**, not merely "the sequence needs to be longer." `ALL_FAULTS_REACHABILITY_REPORT.md`
§3 independently re-confirmed, at the real Provengo-model level (not code reading), that every
precondition piece tested so far — the symmetric 2-user cross, correct release ordering before
delete — is `PROVEN_REACHED`; the untested piece is specifically the 3-book chain needed to break
the id-reuse tension, which was explicitly out of scope for the prior task's time budget, not
attempted and failed.

**B3**: implementation present; **not yet activated**, and the *originally hypothesized* mechanism
has been **empirically disproven**, not merely unconfirmed. `ORACLE_VALIDATION_REPORT.md` §6/§8
describes a real instrumented-scratch-copy diagnostic (a throwaway copy of `mutants.py` in a temp
directory, outside the repo, deleted after use — confirmed via `git status` that nothing in the
repo was touched): printing `pos` vs. the hold's true index at each `delete_hold` call showed the
recorded position **always matched** the true index across both attempted desync sequences.
Re-deriving `rebuild_positions()`'s code by hand confirms why: it runs unconditionally at the end
of every hold-touching request and immediately re-synchronizes position, and any pin/unpin
transition self-heals within the same request. So "two prior deletions desync the index," the
mechanism this campaign's earlier phases assumed, is now known to be wrong. The real trigger (if
one exists through ordinary business operations at all) requires fresh source analysis this audit
did not have the scope to perform.

## 3. Faults validated by direct oracle, model-reachable, but never wired into the generic pipeline (B4, B5, B6)

All three: implementation present, **activated** (real, reproducible divergence observed on a live
faulty SUT after a documented precondition fix — see `ORACLE_VALIDATION_REPORT.md` §6), **detected**
by their Oracle (same evidence, zero false positives on the paired healthy run), and **confirmed
model-reachable** (`PROVEN_REACHED` 12/12, 17/17, 14/14 respectively, `ALL_FAULTS_REACHABILITY_REPORT.md`
§4). The only thing missing is pipeline wiring — `evaluate_selected_ensemble.py` simply never
imports or calls a B4/B5/B6 check. This is a pure engineering gap (Stage 3's job to close), not a
reachability or oracle-correctness gap. Re-stating the master brief's own framing precisely: this
audit found the historical "B4/B5/B6 require additional precondition-matching and integration
work" diagnosis to be **half right and half stale** — the precondition-matching half was already
resolved in a prior round of this same campaign (visible directly in `fault_oracles.py`'s current
code and `ORACLE_VALIDATION_REPORT.md`'s "fixed this round" annotations); only the integration half
remains open.

## 4. Fault confirmed structurally unreachable (C2)

See `02_FAULT_INVENTORY_15.md`'s dedicated C2 section. Not re-derived here; the evidence
(`ALL_FAULTS_REACHABILITY_REPORT.md` §3) already distinguishes a real model-level dead end from a
budget artifact, and this audit's own reading of `dal.js`'s `UserBook.CanCreateHold` confirms the
one-shot `ctx.bthread` spawn semantics cited as the cause.

## 5. Faults requiring targeted trace generation (none found)

No fault in this inventory currently needs Category B (`ORACLE_VALIDATED_BUT_REQUIRES_TARGETED_GENERATION`).
The 10 generically-evaluable faults are all confirmed naturally reachable through the existing
`provengo sample`-generated pools (every one of them was actually detected at least once across
Phase 2-9's real replay history — this claim is carried forward from those phases' own reports,
not re-verified bit-for-bit in this audit). F4 carries a separate, already-diagnosed
trace-generation defect (`UnmappedIdError`) that produces spurious `REPLAY_ERROR` on some
generated traces, which is a data-quality issue distinct from "requires targeted generation
because it doesn't occur naturally."
