# Phase 23 — Frozen Protocol for the Future Booking-Domain Confirmatory Experiment

Written after the method-blind pilot (Section 12) validated the infrastructure, and BEFORE any
Suspicious-vs-Basic comparison has been run on this domain. This protocol is frozen; it is not
executed by Phase 23 itself (per the task's explicit boundary).

## Frozen components (hashes to be computed at execution time against these exact files)
- SUT: `library/booking_sut/sut.py`
- Suspicious feature set (9): `APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY`, `APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY`, `APPOINTMENT_BLOCKED_VIA_BOTH_SLOTS`, `APPOINTMENT_BLOCKED_VIA_INACTIVE_EMPLOYEE`, `DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT`, `RESOURCE_SHARED_BY_COMPETING_EMPLOYEES`, `EMPLOYEE_DOUBLE_BOOKED_ACROSS_RESOURCES`, `REASSIGNMENT_AFTER_CANCELLATION`, `DOUBLE_CANCEL_ATTEMPTED` (`booking_features.py:SUSPICIOUS_FEATURES`)
- Basic feature set (5): `CUSTOMER_DELETE_ELIGIBLE`, `EMPLOYEE_DELETE_ELIGIBLE`, `RESOURCE_DELETE_ELIGIBLE`, `APPOINTMENT_CREATABLE`, `EMPLOYEE_ACTIVE` (`booking_features.py:BASIC_FEATURES`)
- Cardinality-matched secondary suspicious-5 subset: `APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY`, `APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY`, `APPOINTMENT_BLOCKED_VIA_BOTH_SLOTS`, `APPOINTMENT_BLOCKED_VIA_INACTIVE_EMPLOYEE`, `DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT` (`booking_features.py:SUSPICIOUS_FEATURES_CARDINALITY_MATCHED_5`)
- Selector: library-demo's own frozen `phase14b_features/common_selection.py`, imported unmodified (duck-typed over any object exposing `.features_gt`/`.trace_index`) - NOT reimplemented for this domain.
- Mutant families (6 accepted, status-code-observable): M1-M6, `mutants/mutant_m{1..6}_*.py`. One additional family (response-contract: `GET /appointments?employeeId=` ignoring its filter) was identified during Section 10's audit but NOT implemented - it requires response-body-aware oracle machinery this phase did not build; catalogued in `PHASE23_REPORT.md` Section G as `REQUIRES_CONTENT_ORACLE`, out of scope for this protocol.
- Oracle: whole-trace reference-vs-mutant status-code diff (`run_method_blind_pilot.py`), HISTORICAL_STATUS_ONLY-equivalent - no contract-aware/body-comparison oracle exists for this domain yet.

## Generation configuration
- Provengo project: `library/booking_provengo`
- `--max-length 60`, `--size 10` per pool (not yet re-validated at a different size)
- Ensemble size: 5 (unchanged, matches library-demo's frozen convention)
- Pool count: to be decided before execution using a documented cost estimate, not fewer than
  library-demo's own Phase 15 precedent of 10 independent pools
- Fresh pools only - the 15-trace `pilot_traces/diagnostic_pool.json` used for this phase's own
  pilot/feature-reachability work must NOT be reused as confirmatory data (same rule library-demo's
  Phase 20/21 established for its own diagnostic corpus).

## Primary metric
`Delta(pool) = D_family(Suspicious-13-selected) - D_family(Basic-5-selected)`, summed over the 6
accepted mutant families, paired per independent pool - identical structure to library-demo's
Phase 15/22 primary metric.

## Secondary metric
Same paired `Delta` using the cardinality-matched Suspicious-5 vs Basic-5 subset.

## Explicitly NOT decided by outcome
Pool count, mutant acceptance, and feature-set membership were all fixed before this protocol was
written and before any comparative S-vs-B result exists for this domain (none has ever been
computed) - there is nothing to have been influenced by.

## Known limitations to disclose in any future execution
1. Feature extraction has only ONE measurement channel (replay reconstruction) - no live
   marker-bthread channel exists for this domain, unlike library-demo's two-channel design.
2. The method-blind pilot's non-degenerate 3-7/15 detection rates (Section I) were measured on
   the SAME 15-trace diagnostic pool used to build the oracle and feature logic - this is
   encouraging but not itself evidence that a fresh pool will show the same profile; re-measure
   on fresh pools before trusting any confirmatory Delta.
3. Only 6 of 7 candidate mutation-taxonomy categories have an implemented, oracle-detectable
   family; the response-contract category is catalogued but blocked on oracle capability.
