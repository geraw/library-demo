"""One-off: rewrites 02_FAULT_INVENTORY_15.csv via csv.writer (correct quoting guaranteed),
fixing the Stage-2-era unescaped-comma bug and reflecting Stage 3's findings for B2/B3/B4/B5/B6/C1."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "02_FAULT_INVENTORY_15.csv"

header = ["fault_id", "family", "description", "original_sut_verified", "oracle_exists",
          "oracle_semantic_correctness", "positive_control", "negative_control", "applicability_control",
          "fault_activation", "generic_pipeline_integration", "replay_compatibility", "known_blockers",
          "evidence_references", "readiness_classification"]

rows = [
["B1", "Literature v003", "Stale reservation ticket owner field blocks a fresh user's valid loan with 400", "YES", "YES",
 "CORRECT (traced from mutants.py add_loan/ticket logic)", "YES (faulty SUT run detected=True)", "YES (healthy SUT run detected=False)",
 "NOT_SEPARATELY_TESTED", "ACTIVATED (real divergence observed)", "YES (3fault generic STATUS detector)", "YES", "None",
 "fault_oracles.py check_B1; ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4 (PROVEN_REACHED 16/16)",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["B2", "Literature v003", "Deleting a book silently drops the original retired-owner's current loan on an unrelated book via a mis-cascaded hand-off cycle", "YES", "YES",
 "CORRECT (traced from mutants.py delete_book/handoffs cycle logic); REAL ACTIVATION NOW CONFIRMED this Stage via a hand-derived 3-book chain sequence (see B2_ACTIVATION_INVESTIGATION.md) -- real divergence observed on the live faulty SUT",
 "YES (corrected 3-book-chain sequence, faulty SUT run: U1's loan silently dropped)", "YES (same sequence, healthy SUT run: loan survives)",
 "NOT_SEPARATELY_TESTED", "ACTIVATED (Stage 3 finding -- the original 2-book cross sequence never activated it, per Stage 2; a new 3-book chain does)",
 "PARTIAL/BROKEN: present in state_fault_adapters.py/evaluate_selected_ensemble.py's FROZEN_FAULT_INVENTORY, but that adapter's finder scans for the ORIGINAL 2-book cross shape, which this Stage proved can never activate the fault (an id-reuse tension in add_loan's not-equal-u guard) -- the existing generic adapter will never fire in practice",
 "YES (PROVEN_REACHED 11/11)",
 "Activation is now proven via a direct scripted 3-book sequence, but the generic per-trace FINDER still checks the wrong (unreachable) shape -- rewriting find_b2_candidates/_b2_detected to the real 3-book shape is the clear next step, not done in this Stage (out of this task's scope: investigate, not re-engineer)",
 "fault_oracles.py check_B2; ORACLE_VALIDATION_REPORT.md Sec6; ALL_FAULTS_REACHABILITY_REPORT.md Sec3/4; B2_ACTIVATION_INVESTIGATION.md (this Stage); scripts/b2_three_book_chain.py; data/b2_three_book_chain_result.json",
 "D. ORACLE_VALIDATED_BUT_INTEGRATION_INCOMPLETE"],

["B3", "Literature v003", "Deferred hold-position bookkeeping deletes/targets the wrong hold by stale index", "YES", "YES",
 "CORRECT (traced from mutants.py rebuild_positions/delete_hold pos logic)", "NO (sequence runs but never produces divergence)", "YES (healthy run detected=False)",
 "NOT_SEPARATELY_TESTED",
 "NOT ACTIVATED; originally-suspected 2-prior-deletions-desync-pos mechanism EMPIRICALLY DISPROVEN (Stage 2); Stage 3's limited source review finds a likely structural reason -- rebuild_positions() refreshes a user's hold positions unconditionally at the exact moment they become non-pinned, which is also the ONLY state the B3 guard (u not in pins) requires, making stale-position-while-non-pinned look mutually exclusive by construction (see B3_INVESTIGATION_DECISION.md)",
 "NO (absent from state_fault_adapters.py / evaluate_selected_ensemble.py entirely)", "YES (PROVEN_REACHED 10/10)",
 "Decision this Stage: do NOT invest further engineering effort without a concrete path that bypasses rebuild_positions()'s self-healing invariant (e.g. a handler that reorders m.holds without ending in a rebuild_positions() call) -- none identified; not wired into the generic pipeline regardless",
 "fault_oracles.py check_B3; ORACLE_VALIDATION_REPORT.md Sec6/10; ALL_FAULTS_REACHABILITY_REPORT.md Sec3/4; B3_INVESTIGATION_DECISION.md (this Stage)",
 "C. ORACLE_VALIDATED_BUT_ACTIVATION_UNRESOLVED"],

["B4", "Literature v003", "Cache-refresh merge bug returns an obsolete loan id from a filtered query after delete+recreate", "YES", "YES",
 "CORRECT (fixed and re-confirmed in an earlier round; traced from mutants.py search_loans cache logic)",
 "YES (faulty SUT run detected=True, corrected sequence; re-confirmed this Stage via a generalized generic-adapter positive control)",
 "YES (healthy SUT run detected=False; re-confirmed this Stage)", "NOT_SEPARATELY_TESTED", "ACTIVATED (real divergence observed after precondition fix)",
 "YES -- wired this Stage via scripts/b456_fault_adapters.py (find_b4_candidates/_b4_detected) and scripts/evaluate_selected_ensemble_v2.py's FULL_FAULT_INVENTORY; regression-confirmed to leave the original 10 faults' results byte-identical",
 "YES (PROVEN_REACHED 12/12)",
 "RESOLVED this Stage -- was oracle-validated and model-reachable but never exercised by the generic pipeline; now wired in, controls-validated, regression-clean. Not yet observed to occur in any existing development pool (NOT_APPLICABLE on the 2 ensembles tested), which is expected for a narrow 8-step shape and remains an open question for a future fault-detection experiment.",
 "fault_oracles.py check_B4; ORACLE_VALIDATION_REPORT.md Sec6; ALL_FAULTS_REACHABILITY_REPORT.md Sec4; B4_B5_B6_INTEGRATION_REPORT.md (this Stage); scripts/b456_fault_adapters.py; data/b456_control_validation.json; data/regression_check_*.json",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["B5", "Literature v003", "A return (delete-loan) targets an obsolete loan record via stale pair_forward snapshot, leaving the current loan listed as still active", "YES", "YES",
 "CORRECT (fixed and re-confirmed in an earlier round; traced from mutants.py add_loan/pair_forward/rebound logic)",
 "YES (faulty SUT run detected=True, corrected sequence; re-confirmed this Stage via a generalized generic-adapter positive control)",
 "YES (healthy SUT run detected=False; re-confirmed this Stage)", "NOT_SEPARATELY_TESTED", "ACTIVATED (real divergence observed after precondition fix)",
 "YES -- wired this Stage via scripts/b456_fault_adapters.py (find_b5_candidates/_b5_detected) and scripts/evaluate_selected_ensemble_v2.py's FULL_FAULT_INVENTORY; regression-confirmed to leave the original 10 faults' results byte-identical",
 "YES (PROVEN_REACHED 17/17)",
 "RESOLVED this Stage -- same gap class as B4, now closed. Not yet observed to occur in any existing development pool (NOT_APPLICABLE on the 2 ensembles tested); this is a narrow 12-step shape, so that is expected.",
 "fault_oracles.py check_B5; ORACLE_VALIDATION_REPORT.md Sec6; ALL_FAULTS_REACHABILITY_REPORT.md Sec4; B4_B5_B6_INTEGRATION_REPORT.md (this Stage); scripts/b456_fault_adapters.py; data/b456_control_validation.json; data/regression_check_*.json",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["B6", "Literature v003", "A catalog read resurrects an already-deleted book via deferred, lease-gated snapshot restoration", "YES", "YES",
 "CORRECT (corrected after an initial false-positive bug in the test's own precondition -- see Sec6)",
 "YES (faulty SUT run detected=True; re-confirmed this Stage via a generalized generic-adapter positive control)",
 "YES (healthy SUT run detected=False; original version had a false positive here, since fixed; re-confirmed this Stage)", "NOT_SEPARATELY_TESTED", "ACTIVATED (real divergence observed)",
 "YES -- wired this Stage via scripts/b456_fault_adapters.py (find_b6_candidates/_b6_detected) and scripts/evaluate_selected_ensemble_v2.py's FULL_FAULT_INVENTORY; regression-confirmed to leave the original 10 faults' results byte-identical",
 "YES (PROVEN_REACHED 14/14)",
 "RESOLVED this Stage -- same gap class as B4/B5, now closed. Not yet observed to occur in any existing development pool (NOT_APPLICABLE on the 2 ensembles tested); this is an 11-step shape across 2 borrowers + 1 holder, so that is expected.",
 "fault_oracles.py check_B6; ORACLE_VALIDATION_REPORT.md Sec6/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4; B4_B5_B6_INTEGRATION_REPORT.md (this Stage); scripts/b456_fault_adapters.py; data/b456_control_validation.json; data/regression_check_*.json",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["F1", "NetBox/Gitea", "A user with a hold on book A gets wrongly rejected (400) requesting a valid loan on a different, available book B", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED", "YES (3fault generic STATUS detector)", "YES (PROVEN_REACHED 5/5)", "None",
 "fault_oracles.py check_F1; ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4", "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["F2", "NetBox/Gitea", "A user's second hold on a different, also-borrowed book is stored against the first book instead", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED", "YES (fault_pipeline_adapter.py BODY_FAULTS)", "YES (PROVEN_REACHED 9/9)", "None",
 "fault_oracles.py check_F2; test_fault_oracles.py (2 scripted controls); ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["F3", "NetBox/Gitea", "After a loan returns with 2 holds present, cancelling one hold reports success (200) but leaves it listed", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED", "YES (state_fault_adapters.py STATE_FAULTS)", "YES (PROVEN_REACHED 9/9)", "None",
 "fault_oracles.py check_F3; test_fault_oracles.py (3 scripted controls incl. missing-field-raises); ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["F4", "NetBox/Gitea", "After a different user borrows a previously-returned book, a stale-pair filtered query returns the current borrower's loan instead of []", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED",
 "YES (state_fault_adapters.py STATE_FAULTS); historically affected by a separate UnmappedIdError trace-generation defect (RTV placeholder referenced before creation; confirmed in 7/11 pools per Phase 10) that produces spurious REPLAY_ERROR on some generated traces -- a trace-generation bug, not an oracle or activation problem",
 "YES (PROVEN_REACHED 6/6)",
 "UnmappedIdError trace-generation defect (not an oracle defect) inflates REPLAY_ERROR rate on some generated ensembles -- flagged for future trace-generation repair, not re-litigated here",
 "fault_oracles.py check_F4; test_fault_oracles.py (healthy-accepted control); ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4; final_optimization/phase_3_joint_optimization and phase_10_fault_level_analysis reports (UnmappedIdError)",
 "A. ORACLE_VALIDATED_AND_EVALUABLE (with a known, separately-tracked trace-generation data-quality issue)"],

["F5", "NetBox/Gitea", "A second hold's creation response reports the first holder's userId instead of the requester's", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED", "YES (fault_pipeline_adapter.py BODY_FAULTS)", "YES (PROVEN_REACHED 5/5)", "None",
 "fault_oracles.py check_F5; test_fault_oracles.py (3 scripted controls); ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["F6", "NetBox/Gitea", "Returning a book with another user waiting removes the loan but reports HTTP 500 instead of 200", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED", "YES (3fault generic STATUS detector)", "YES (PROVEN_REACHED 6/6)", "None",
 "fault_oracles.py check_F6; ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4", "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["C1", "FeatureFuzz", "A filtered GET /loans read silently compacts the shared backing list, losing an unrelated loan from later unfiltered reads", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED",
 "YES: wired into state_fault_adapters.py / evaluate_selected_ensemble.py STATE_FAULTS. RECONCILED this Stage -- was excluded from Phase 6's APPLICABLE_FAULTS counting set despite the adapter working; confirmed via scripts/reconcile_c1_counting.py that C1 was never actually DETECTED in any of Phase 6's 110 result cells, so this had zero effect on any reported mean (see C1_COUNTING_RECONCILIATION.md). The corrected 10-fault APPLICABLE_FAULTS set should be used going forward.",
 "YES (PROVEN_REACHED 6/6)",
 "RESOLVED this Stage (bookkeeping only, no code defect) -- see C1_COUNTING_RECONCILIATION.md",
 "fault_oracles.py check_C1; ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4; ranking_framework_v4/src/evaluate_selected_ensemble.py (FROZEN_FAULT_INVENTORY includes C1); C1_COUNTING_RECONCILIATION.md (this Stage); scripts/reconcile_c1_counting.py",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],

["C2", "FeatureFuzz", "Cancelling a hold by id also removes a second hold for the same user and book", "YES",
 "NO (deliberately never implemented -- see fault_oracles.py comment)", "N/A", "N/A", "N/A", "N/A", "NEVER EXERCISED (by design)", "NO (and must not be)",
 "N/A -- STRUCTURALLY_UNREACHABLE_WITH_EVIDENCE (3/5 steps, natural BProgram termination; zero repeat createHold offers for an already-held identical pair)",
 "Model-level structural limit: dal.js's UserBook.CanCreateHold one-shot ctx.bthread spawn per pair means a second createHold for an identical (user,book) pair can never be offered by the model's own event-selection, confirmed via direct BProgramRunner evidence, not inferred from code reading alone. Gera's model was not modified to investigate or work around this. Not revisited this Stage (not in scope).",
 "fault_oracles.py (explicit no-entry comment); test_fault_oracles.py test_c2_has_no_oracle_entry; ALL_FAULTS_REACHABILITY_REPORT.md Sec3 (C2 reassessed from scratch) and Sec4 (STRUCTURALLY_UNREACHABLE_WITH_EVIDENCE)",
 "F. NOT_EVALUABLE_WITH_CURRENT_INFRASTRUCTURE"],

["C3", "FeatureFuzz", "After deleting the first of two books, the next book creation reuses the surviving book's id; a read by that id returns the older (surviving) book", "YES", "YES", "CORRECT",
 "YES", "YES", "NOT_SEPARATELY_TESTED", "ACTIVATED", "YES (state_fault_adapters.py STATE_FAULTS)", "YES (PROVEN_REACHED 4/4)", "None",
 "fault_oracles.py check_C3; test_fault_oracles.py (2 scripted controls); ORACLE_VALIDATION_REPORT.md Sec5/7; ALL_FAULTS_REACHABILITY_REPORT.md Sec4",
 "A. ORACLE_VALIDATED_AND_EVALUABLE"],
]

with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(header)
    for r in rows:
        assert len(r) == len(header), (r[0], len(r), len(header))
        w.writerow(r)

print("wrote", len(rows), "rows to", OUT)
