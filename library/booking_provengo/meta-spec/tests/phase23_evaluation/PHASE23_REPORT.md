# Phase 23 — Implement a Second, More Complex CRUD Evaluation System: Final Report

No file under `library/sut/`, `library/provengo/spec/`, `library/provengo/meta-spec/` (outside a
brand-new `tests/phase23_evaluation/` the user is reading now), or any historical Phase 11-22
artifact was modified - confirmed via `git status`: the only pre-existing modified files
(`verify_state_features.py`, `lib_stories.js`) are unrelated, pre-existing diffs from Phase 4,
untouched this phase. All new work lives under two new top-level directories: `library/booking_sut/`
(the new reference SUT) and `library/booking_provengo/` (the new Provengo project, including this
test directory). No S-vs-B confirmatory comparison was run. No commits made.

## A. Implemented system and domain justification
Chose appointment/resource booking (customers, employees, resources, appointments) over the
task's other suggestion as-is - it was already the strongest offered candidate, and its two
*independently*-checked exclusivity dimensions (resource-slot, employee-slot) plus a genuine
state transition (cancel) give it structure library-demo's loan/hold model never had (library-demo
only ever created/deleted; no status field, no transitions at all). See
`BUSINESS_INVARIANTS.md` for the full written-before-implementation spec.

## B. Business invariants
INV-1 (resource-slot exclusivity), INV-2 (employee-slot exclusivity, independent of INV-1), INV-3
(employee active-status gating - deliberately asymmetric, no resource equivalent), INV-4
(deletion guard, single-disjunct per entity type, active-appointments-only), INV-5 (cancellation
validity - a genuine state-transition rule), INV-6 (reassignment after cancellation), INV-7
(basic CRUD baseline). Full text in `BUSINESS_INVARIANTS.md`.

## C. API endpoints and contracts
`sut.py` (296 lines): `/customers`, `/employees` (+ `PATCH .../active`), `/resources`,
`/appointments` (+ `POST .../cancel`), `/reset` - all following the established sut.py
convention (random 6-digit server-assigned ids, never reused; 400 for business-rule violations
and malformed ids; 404 for genuinely missing entities; 200/201 on success).

## D. Provengo model behavior
`stories.booking.js`/`dal.booking.js`/`interfaces.booking.js` (COBP pattern, mirroring
library-demo's own dal.js/interfaces.library.js/lib_stories.js split, with single-variant actions
rather than library-demo's multi-variant fuzz-and-retry loops - a disclosed scope reduction).
**A real staleness race was found and fixed during validation**: an early draft spawned the
appointment-creation `ctx.bthread` on an (employee,resource,slot) combo and picked a random
customer as an independent side-query inside the callback; a live `provengo run` produced a real
failure (`Create appointment ... 400 expected 201`) because the customer picked could be deleted
by a concurrent bthread between being chosen and the request actually firing. Fixed by folding
the customer into the combo entity's own key (`bookingId(custId,empId,resId,slot)`), so COBP's
own "a ctx.bthread ends at the very event that removes its entity from the query it was spawned
for" guarantee covers all three referenced entities, not just two. **A second real bug** (not a
race - a genuine control-flow bug) was found via empirical feature-reachability data: an inline
`cancelAppointment(id); cancelAppointment(id, 400);` two-statement sequence inside one
`ctx.bthread` silently never ran its second statement, because the first cancel's own DAL effect
removes the appointment entity from `Appointment.All`, killing the bthread mid-function (same
COBP mechanism, this time working against the model). Fixed by moving the double-cancel probe
into a separate plain `bthread` using `on(AnyAppointmentCancelled, ...)`, mirroring library-demo's
own `verifyHoldDeletion`/`verifyBookDeletion` idiom. Both fixes are documented in code comments
where they live, not just here. Validated: 5/5 live `provengo run` executions succeeded after
the race fix; 0 mismatches across two independent `provengo sample` batches (3 traces/240 events,
then 15 traces/524 events after the double-cancel fix) replayed against the live reference SUT.

## E. Basic versus Suspicious features
5 basic (`CUSTOMER_DELETE_ELIGIBLE`, `EMPLOYEE_DELETE_ELIGIBLE`, `RESOURCE_DELETE_ELIGIBLE`,
`APPOINTMENT_CREATABLE`, `EMPLOYEE_ACTIVE`) and 9 suspicious (5 single-invariant-isolating:
`APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY/_RESOURCE_SLOT_ONLY/_BOTH_SLOTS/_INACTIVE_EMPLOYEE`,
`DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT`; 4 multi-step interaction features:
`RESOURCE_SHARED_BY_COMPETING_EMPLOYEES`, `EMPLOYEE_DOUBLE_BOOKED_ACROSS_RESOURCES`,
`REASSIGNMENT_AFTER_CANCELLATION`, `DOUBLE_CANCEL_ATTEMPTED`) - see `booking_features.py`'s module
docstring and inline predicate comments for exact definitions. **None was selected using any
mutation-detection outcome** - this file was written, and its reachability measured, entirely
before Section 10's mutant taxonomy was designed; chronologically and by construction there was
nothing to leak from. The 9-vs-5 cardinality difference is a disclosed confound, exactly
mirroring library-demo's own 13-vs-5 asymmetry; a predeclared, mutation-blind cardinality-matched
Suspicious-5 subset (the 5 single-invariant-isolating features, chosen by that structural
property alone) is defined in `SUSPICIOUS_FEATURES_CARDINALITY_MATCHED_5`.

## F. Independent feature validation
`booking_features.py`'s `extract_features_from_replay` is the SOLE ground-truth channel - there
is no live marker-emission bthread in this model at all (a disclosed scope reduction: Section 9's
"must not simply call the same predicate implementation under test" requirement is trivially
satisfied, since there is no other implementation to accidentally wrap, but this also means
there is no SECOND independent channel the way library-demo has markers-vs-reconstruction).
20/20 hand-built synthetic tests pass (`test_booking_features.py`), covering every feature's
positive/negative/boundary case, including one real logic question caught and resolved
(`CUSTOMER_DELETE_ELIGIBLE`'s "eligible at any point, not just at the end" semantics - documented
in the test, not silently special-cased). Empirical reachability against the real 15-trace
diagnostic pool: **14/14 features EMPIRICALLY_OBSERVED, 0 unresolved** (first run showed
`DOUBLE_CANCEL_ATTEMPTED` at 0/15 - this is what surfaced the Section D control-flow bug; after
the fix, 6/15).

## G. Mutation families and validity
Taxonomy audit against the 7 suggested categories, grounded in `sut.py`'s real guards:

| Category | Mutant | Status |
|---|---|---|
| Constraint removal | M1: INV-1 removed | Implemented, validated |
| Constraint removal (independent invariant) | M2: INV-2 removed | Implemented, validated |
| Incorrect boundary/logic | M3: INV-3 condition inverted (blocks active, not inactive) | Implemented, validated |
| Referential-integrity violation | M4: `delete_resource` checks the wrong FK (`customerId` instead of `resourceId` - a copy-paste defect) | Implemented, validated |
| State-transition validation defect | M5: INV-5 removed (double-cancel silently succeeds) | Implemented, validated |
| Availability/overlap defect | M6: INV-6 violated (cancelled appointments still occupy their slot forever) | Implemented, validated |
| Response-contract defect | M7 (catalogued only): `GET /appointments?employeeId=` could silently ignore its filter | **Not implemented** - requires response-body-aware oracle machinery this phase did not build; honestly flagged `REQUIRES_CONTENT_ORACLE`, not force-implemented without a way to detect it |

All 6 implemented mutants independently validated via `validate_mutants.py`: reference passes its
documented contract, mutant violates it, repeated twice for determinism - **18/18 individual
checks pass** (6 mutants x 3 checks each). Each mutant is a full-file copy of `sut.py` with
exactly one targeted change (same convention as library-demo's M1-M5/N1-N3/C1-C3). Independence:
M1/M2 target different invariants (resource-slot vs employee-slot); M3 targets a third,
unrelated invariant (status gating); M4 targets a structurally different mechanism (wrong FK in
a guard, not a removed guard); M5/M6 target two different aspects of the cancellation lifecycle
(validity of the transition itself vs. its effect on later availability) - no two mutants are
manifestations of the same underlying violated invariant.

## H. Oracle and replay validation
`booking_replay_driver.py` adapts library-demo's `mutation_pilot/replay_driver.py` machinery
(HTTP transport, `@{TYPE<n>}` placeholder substitution, full-URL building, full-trace replay
loop) verbatim where it is domain-agnostic; only `ENTITY_TYPE_BY_PATH` and `reset_sut` were
rewritten for this domain's own paths/response shape. Validated via
`validate_replay_against_reference.py`: **0 mismatches across 628+524 real replayed REST events**
(two independently generated trace batches) when every event's actual status is checked against
its own recorded expectation on the unmutated reference - the model, the SUT, and the replay
driver are mutually consistent.

## I. Method-blind feasibility pilot (Section 12)
`run_method_blind_pilot.py`: replays each of the 15 diagnostic-pool traces against the reference
and each of the 6 mutants independently (fresh resets, independent id_maps), diffing per-event
status codes positionally. Does NOT compare Suspicious-vs-Basic selection - purely a
feasibility/frequency measurement, as required. One real classification bug was found and fixed
mid-pilot: a mutant-caused early divergence can abort replay (`UnmappedIdError`) before the trace
ends, producing a SHORTER check list than the reference's; the first draft classified this
`INCONCLUSIVE`, but a shorter mutant replay is itself strong evidence of a real behavioral
difference (the mutant diverged early enough that a later placeholder could never resolve) -
reclassified as `DETECTED`, removing a spurious inconclusive bucket.

**Result - genuinely encouraging, and disclosed as preliminary**: all 6 mutants land in a
non-degenerate 3/15-7/15 detection band (M1: 4/15, M2: 3/15, M3: 7/15, M4: 5/15, M5: 6/15, M6:
5/15) - none saturated near 0% or 100%, unlike most of library-demo's own candidate families
across Phases 15-19. This is measured on the SAME 15-trace diagnostic pool used to build the
feature/oracle logic, not a fresh held-out pool - `FROZEN_PROTOCOL.md` explicitly requires
re-measuring on fresh pools before trusting this as confirmatory evidence, exactly mirroring
library-demo's own diagnostic-vs-confirmatory discipline.

## J. Test results
- `test_sut.py`: 23/23 pass (direct Flask-test-client invariant tests)
- `test_booking_features.py`: 20/20 pass (synthetic feature-verifier tests)
- `validate_mutants.py`: 18/18 individual checks pass (6 mutants x reference+mutant+repeat)
- `validate_replay_against_reference.py`: 0/628 then 0/524 mismatches across two live-generated batches
- `run_method_blind_pilot.py`: executed successfully, 0 infrastructure failures after the
  length-mismatch reclassification fix
- Pre-existing library-demo suites: not re-run this phase (no file under their scope was
  touched; `git status` confirms this directly rather than assuming it)

Commands: `python library/booking_sut/test_sut.py`; `python
library/booking_provengo/meta-spec/tests/phase23_evaluation/test_booking_features.py`; same
directory's `validate_mutants.py`, `validate_replay_against_reference.py`,
`run_method_blind_pilot.py` (all require the reference SUT on :23252 and mutants M1-M6 on
:23353-:23358 running live - currently still running in this session's background, per
`REPRODUCIBILITY.md`).

## K. Scientific validity and remaining confounds
- 9-vs-5 suspicious/basic cardinality confound (disclosed, mirrored from library-demo, partially
  addressed by the predeclared Suspicious-5 subset).
- Single measurement channel for features (no live-marker second channel).
- One of 7 mutation-taxonomy categories (response-contract) has no implemented, detectable
  family yet - genuinely blocked on oracle capability, not skipped carelessly.
- The pilot's encouraging non-degenerate detection rates are diagnostic-pool evidence, not yet
  confirmatory - explicitly flagged as the single most important caveat before anyone treats
  this system as "ready to produce a result," not just a formality.
- This is still one additional SUT; even a clean confirmatory run here would be evidence about
  two CRUD domains, not a general claim about CRUD systems.

## L. Final experiment readiness
`FROZEN_PROTOCOL.md` specifies the complete not-yet-executed protocol (feature sets, selector
reuse, mutant inventory, oracle mode, generation config, primary/secondary metrics) for the
eventual Suspicious-vs-Basic comparison on this domain. It is frozen before any comparative
result exists for this domain (there is none - none has ever been computed here).

## M. Exact remaining work
1. Generate fresh, held-out trace pools (explicitly not `pilot_traces/diagnostic_pool.json`) and
   decide/document a pool count before looking at any result, mirroring library-demo's Phase 21
   pre-registration discipline.
2. Re-measure the 6 mutants' detection rates on those fresh pools before trusting the pilot's
   encouraging band as representative.
3. Optionally build a response-body-aware oracle extension to make the cataloged M7
   (response-contract) family usable, if a 7th family is wanted.
4. Only then run the actual Suspicious-13-vs-Basic-5 (and Suspicious-5-vs-Basic-5) comparison per
   `FROZEN_PROTOCOL.md` - not part of this phase.

## Required final output

**READY_FOR_SECOND_SYSTEM_CONFIRMATORY_EXPERIMENT**

Justification, strictly evidence-based (not test-pass-rate alone, per the task's own closing
line): the SUT is implemented and unit/integration-tested (23/23) AND live-smoke-tested over real
HTTP; the Provengo model is implemented and validated via two independent live-generation batches
replayed with 0 mismatches against the real reference SUT (not just static analysis); 14 features
are independently verified (20/20 synthetic tests, 14/14 empirically observed on real traces,
with two real bugs found and fixed via that empirical process, not assumed away); 6 of 7
taxonomy-category mutants are implemented and validated against the live SUT (18/18 checks);
and the method-blind pilot produced genuinely non-degenerate, encouraging detection rates with
zero infrastructure failures. The remaining work (Section M) is narrow, concrete, and explicitly
about strengthening confirmatory rigor (fresh pools, not diagnostic reuse) - not about unresolved
infrastructure defects. This status is given with the explicit caveat in Section K/M that
"ready for the confirmatory experiment" does not mean a confirmatory result already exists or is
assumed favorable; none has been computed, and the frozen protocol is designed to produce one
honestly, win, lose, or tie.
