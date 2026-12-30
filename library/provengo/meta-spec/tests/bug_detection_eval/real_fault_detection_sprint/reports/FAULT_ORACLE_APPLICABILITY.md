# Fault Oracle Applicability

Source of truth: `fault_oracles.py`'s `ORACLES` dict (14 registered oracles — B1-B6, F1-F6,
C1, C3; no entry for B2/B3's "not yet detected" status being different from "not registered" —
B2 and B3 ARE registered, see below; C2 has no entry at all), `ORACLE_VALIDATION_REPORT.md`, and
`ALL_FAULTS_REACHABILITY_REPORT.md`.

## Classification used throughout this sprint

| Status | Meaning |
|---|---|
| Generically evaluable | A fixed, trace-content-agnostic detector exists that can be run against ANY candidate ensemble (arbitrary trace content) — currently only `evaluate_candidate_3fault.py`'s status-mismatch method, for B1/F1/F6 |
| Precondition-specific, validated | A fixed hand-crafted sequence (not derived from arbitrary candidate content) reliably triggers and detects the fault, confirmed by real paired healthy/faulty replay | 
| Reachable, not yet detected | Confirmed reachable via `GuidedReachabilityProbe.java`, but no sequence has yet produced the predicted faulty/healthy divergence |
| Structurally unreachable | Confirmed, with evidence, that the model's current rules make the precondition impossible to reach at all |

## Per-fault table

| ID | Status this sprint | Why |
|---|---|---|
| **B1** | Generically evaluable (+ precondition-specific, validated) | `evaluate_candidate_3fault.py` reused directly on fresh natural candidates (primary track); also has its own fixed-sequence oracle (diagnostic track, cited not re-run — see `INFRASTRUCTURE_REUSE_REPORT.md`) |
| **F1** | Generically evaluable (+ validated) | Same as B1 |
| **F6** | Generically evaluable (+ validated) | Same as B1 |
| **B4** | Precondition-specific, validated | Requires a filtered read while a specific cache is dirty (`ORACLE_VALIDATION_REPORT.md` §6) — not a condition the generic status-mismatch detector can recognize in an arbitrary trace; evaluated only via the diagnostic track, never against the fresh natural candidates |
| **B5** | Precondition-specific, validated | Requires a 3rd pair's `add_loan` to populate internal state (`pair_forward`) — same reasoning as B4 |
| **B6** | Precondition-specific, validated | Requires one holder with holds on a book later deleted — same reasoning |
| **F2** | Precondition-specific, validated | Requires a user's SECOND hold on a different, also-borrowed book — same reasoning |
| **F3** | Precondition-specific, validated | Requires a loan returned while 2 holds are still present — same reasoning |
| **F4** | Precondition-specific, validated | Requires a different user borrowing a previously-returned book, then a filtered query — same reasoning |
| **F5** | Precondition-specific, validated | Requires a specific 2-hold ordering on the same book — same reasoning |
| **C1** | Precondition-specific, validated | Requires a filtered GET that triggers a shared-list compaction bug — same reasoning |
| **C3** | Precondition-specific, validated | Requires delete-then-recreate on the first of two books (id-slot reuse) — this sprint's own `research_analysis` work independently confirms this exact "entity id reused after delete" condition is **0/132 observed** in natural sampling (`STATE_FEATURE_CATALOG.md` P6), so a natural fresh pool is not expected to contain it either, and this fresh pool was not separately checked for it (out of this sprint's time budget; flagged as an evidence gap, not asserted either way) |
| **B2** | Reachable, not yet detected | `ALL_FAULTS_REACHABILITY_REPORT.md`: a genuine 2-book handoff cycle needs a 3rd intermediate book — a structural tension, not solved. **Excluded from both tracks this sprint** — there is no validated oracle to apply |
| **B3** | Reachable, not yet detected | Real trigger mechanism still unidentified (the originally-suspected cause was tested and disproven). **Excluded from both tracks this sprint** |
| **C2** | Structurally unreachable | One-shot `ctx.bthread` spawn per `UserBook` pair makes a same-user duplicate-pair hold impossible under the current model. **Deliberately never exercised**, consistent with all prior reports; the model was not touched to change this |

## What this means for the two experimental tracks this sprint actually ran

- **Primary (natural-candidate, ranking-comparison) track**: B1, F1, F6 only — the three faults
  for which a generic, trace-content-agnostic detector exists. This is a hard constraint of the
  existing infrastructure, not a sprint-specific simplification; it is the same constraint
  `ranking_pilot_3fault/RANKING_PILOT_3FAULT_REPORT.md` operated under. The other 9 validated
  faults (B4,B5,B6,F2,F3,F4,F5,C1,C3) are reported as **NOT_EVALUATED** for every natural-candidate
  ensemble in this track — not NOT_APPLICABLE (that would imply we checked the precondition and
  found it absent; we did not check, because no generic checker for these 9 exists yet).
- **Diagnostic (fixed-sequence) track**: all 12 validated faults, using each one's own proven
  sequence — explicitly separate, never mixed into ranking-method comparison, per the brief.
  **Cited from the existing `paired_validation_results.json`, not re-executed this sprint** (see
  `INFRASTRUCTURE_REUSE_REPORT.md` for why).
- B2, B3, C2 appear in neither track. No sequence was invented for them.
