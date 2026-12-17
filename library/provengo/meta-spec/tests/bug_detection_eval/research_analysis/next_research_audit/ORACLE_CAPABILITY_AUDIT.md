# Fault Oracle Capability Audit — Per-Fault, Read Directly from `fault_oracles.py` and the Validation/Reachability Reports

**Headline correction to a common implicit assumption: every one of the 14 testable faults (all
except C2) already has a dedicated oracle function in `fault_oracles.py`.** The real limiting
factor is not "oracle doesn't exist" for most faults — it is whether that oracle's required
triggering sequence can be satisfied by a *generically-generated* Provengo trace, versus only by a
hand-crafted one. This distinction, which the brief explicitly asks to be kept separate, is made
precise per-fault below.

## 1. Four-level status (oracle existence × generic applicability), per fault

Source: `fault_oracles.py` function list (`check_B1`...`check_C3`, confirmed present for
B1-B6,F1-F6,C1,C3 — **no `check_C2` exists**), `ORACLE_VALIDATION_REPORT.md` §5-6, 
`ALL_FAULTS_REACHABILITY_REPORT.md` §4 (the `GuidedReachabilityProbe.java` / ESS-based reachability
table), and `RANKING_PILOT_3FAULT_REPORT.md` (the only report that actually ran faults against
*generic* candidates).

| Fault | Oracle exists? | Validated via dedicated/paired sequence? | Reachable via ESS-guided hand-written sequence? | Evaluated against generic/arbitrary candidates? | Classification |
|---|---|---|---|---|---|
| B1 | Yes (`check_B1`) | **Yes**, VALIDATED_DETECTED | Yes, PROVEN_REACHED 16/16 | **Yes — `ranking_pilot_3fault`, 0/132** | Oracle exists & validated, but its 16-step precondition essentially never occurs in generically-sampled or structurally-selected small ensembles |
| F1 | Yes (`check_F1`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 5/5 | **Yes — 98/132, 18/22** | Oracle exists, validated, AND generically applicable — the only two faults (with F6) this is true for |
| F6 | Yes (`check_F6`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 6/6 | **Yes — 91/132, 14/22** | Same as F1 |
| F2 | Yes (`check_F2`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 9/9 | **No** | Oracle exists & validated via dedicated sequence; never wired into the generic-candidate pipeline |
| F3 | Yes (`check_F3`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 9/9 | No | Same as F2 |
| F4 | Yes (`check_F4`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 6/6 | No | Same as F2 |
| F5 | Yes (`check_F5`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 5/5 | No | Same as F2 |
| B4 | Yes (`check_B4`) | Yes, VALIDATED_DETECTED (fixed in follow-up round — see §2) | Yes, PROVEN_REACHED 12/12 | No | Same as F2 |
| B5 | Yes (`check_B5`) | Yes, VALIDATED_DETECTED (fixed in follow-up round) | Yes, PROVEN_REACHED 17/17 | No | Same as F2 |
| B6 | Yes (`check_B6`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 14/14 | No | Same as F2 |
| C1 | Yes (`check_C1`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 6/6 | No | Same as F2 |
| C3 | Yes (`check_C3`) | Yes, VALIDATED_DETECTED | Yes, PROVEN_REACHED 4/4 | No | Same as F2 |
| B2 | Yes (`check_B2`) | **No** — REACHABLE_NOT_YET_DETECTED | Yes, PROVEN_REACHED 11/11 | No | Oracle + sequence both run successfully, but no divergence observed; genuine structural blocker found (needs a 3rd intermediate book — a real id-reuse tension, not "needs more steps") |
| B3 | Yes (`check_B3`) | **No** — REACHABLE_NOT_YET_DETECTED | Yes, PROVEN_REACHED 10/10 | No | Same shape as B2; the originally-suspected mechanism (index desync from prior deletions) was tested and **disproven** with an instrumented scratch copy; true trigger still unidentified |
| C2 | **No** `check_C2` written | N/A — deliberately never exercised | **No** — STRUCTURALLY_UNREACHABLE_WITH_EVIDENCE (3/5 steps, natural BProgram termination; 0 `createHold`-named events for any identity) | No | Not applicable by design; this is the one fault where "no oracle" is literally true, and it is because the precondition cannot occur under the current model, not an infrastructure gap |

**12/15 VALIDATED_DETECTED, 2/15 REACHABLE_NOT_YET_DETECTED (B2, B3), 1/15 UNREACHABLE (C2) —
re-confirmed directly from `ALL_FAULTS_REACHABILITY_REPORT.md:109-129,172-190` and
`ORACLE_VALIDATION_REPORT.md:16-26`.** CONFIRMED, not copied from a summary.

## 2. B4/B5 changelog, re-verified

Both were initially reachable-but-not-activated; both were root-caused in a documented follow-up
round to an **incomplete hand-written precondition sequence**, not a wrong assertion or a weak
oracle: B4 needed the second filtered cache read to happen *after* recreating the loan (so
`entry['refresh']` would be genuinely non-empty); B5 needed a third user-book pair's `add_loan`
call to populate `pair_forward['user_side']`/`['book_side']` before the rebound could occur
(`ORACLE_VALIDATION_REPORT.md:147-169`). **CONFIRMED** — this is a real example of "oracle exists
but needs a dedicated scenario," now resolved for these two specific faults.

## 3. B2/B3 — genuinely distinct blockers, not generic "not yet done"

- **B2** requires a real two-book handoff cycle; the follow-up found it specifically needs a
  **third intermediate book** to expose the bug, which the original two-book sequence structurally
  cannot produce (`ALL_FAULTS_REACHABILITY_REPORT.md:188`, `ORACLE_VALIDATION_REPORT.md` §6). This
  is a positive, falsifiable finding about *why* it hasn't worked, not an open todo.
- **B3**'s original hypothesis (index desync from prior deletions) was **actively disproven** with
  an instrumented scratch copy of the mutant (confirmed: `pos` always matched the true index) — the
  real trigger is genuinely unknown. **UNKNOWN**, correctly labeled as such by the source report
  itself, not glossed over.

## 4. What remains to reach a true 12-fault *generic* (natural-candidate) experiment

Per `RANKING_PILOT_3FAULT_REPORT.md` §10 recommendation 1 (independently re-confirmed as still
true): **the 9 faults beyond B1/F1/F6 have never been evaluated against generically-sampled
candidates at all** — not because their oracles don't exist (they do, and are validated), but
because no generic-candidate experiment has yet wired them in. Building that generic wiring for
F2-F5/B4-B6/C1/C3 is a well-scoped, feasible next step (the oracle logic already exists and is
validated); B1 should likely be *excluded* from any generic-candidate comparison rather than
included and expected to score zero again, per that same report's recommendation 2. B2/B3 cannot
be added to any generic experiment until their actual trigger is found. C2 cannot be added at all
under the current model.
