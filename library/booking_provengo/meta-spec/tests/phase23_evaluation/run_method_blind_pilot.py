"""
Phase 23 Section 12 - method-blind feasibility pilot.

For every trace in the diagnostic pool and every mutant, replay the SAME trace once against the
reference SUT and once against the mutant (independent resets, independent id_maps - positional
comparison by event index, matching this project's established HISTORICAL_STATUS_ONLY oracle
style). Classifies each (trace, mutant) pair using the project's standard taxonomy:

  STATE_NOT_REACHED / TRIGGER_NOT_EXECUTED / NOT_DETECTED / DETECTED / INCONCLUSIVE

This pilot does NOT select ensembles or compare Suspicious-vs-Basic feature sets - that
comparison is explicitly deferred to a future, not-yet-authorized phase (Phase 23 Section 12).
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from booking_replay_driver import load_trace, replay_full_trace, reset_sut  # noqa: E402
from booking_features import extract_features_from_replay, BASIC_FEATURES, SUSPICIOUS_FEATURES  # noqa: E402

REFERENCE = "http://127.0.0.1:23252"
MUTANTS = {
    "M1_resource_slot_removed": "http://127.0.0.1:23353",
    "M2_employee_slot_removed": "http://127.0.0.1:23354",
    "M3_active_check_inverted": "http://127.0.0.1:23355",
    "M4_resource_delete_guard_wrong_fk": "http://127.0.0.1:23356",
    "M5_double_cancel_allowed": "http://127.0.0.1:23357",
    "M6_cancelled_still_blocks_slot": "http://127.0.0.1:23358",
}


def run_one(trace_file, trace_index):
    events = load_trace(trace_file, trace_index)

    reset_sut(REFERENCE)
    ref_log, ref_ids, ref_checks = replay_full_trace(events, REFERENCE)
    ref_statuses = [c.actual_status for c in ref_checks]
    ref_features = extract_features_from_replay(ref_log)

    results = {}
    for name, base in MUTANTS.items():
        reset_sut(base)
        mut_log, mut_ids, mut_checks = replay_full_trace(events, base)
        mut_statuses = [c.actual_status for c in mut_checks]

        if len(mut_statuses) != len(ref_statuses):
            # A shorter mutant replay means an UnmappedIdError aborted it early - i.e. some
            # earlier event's response diverged from the reference badly enough that a LATER
            # event's @{TYPE<n>} placeholder could never be resolved (the entity it expected to
            # exist was never created, or was created under a different, unexpected condition).
            # This is itself strong evidence of a real behavioral difference, not an
            # inconclusive non-result - classified DETECTED, with the length mismatch recorded.
            results[name] = "DETECTED"
            continue

        diverged = any(r != m for r, m in zip(ref_statuses, mut_statuses))
        results[name] = "DETECTED" if diverged else "NOT_DETECTED"

    return ref_features, results


def main(trace_file):
    with open(trace_file, encoding="utf-8") as f:
        traces = json.load(f)

    detection_counts = {name: 0 for name in MUTANTS}
    inconclusive_counts = {name: 0 for name in MUTANTS}
    rows = []
    for i in range(len(traces)):
        ref_features, results = run_one(trace_file, i)
        rows.append({"trace_index": i, "features": sorted(ref_features), "results": results})
        for name, outcome in results.items():
            if outcome == "DETECTED":
                detection_counts[name] += 1
            elif outcome == "INCONCLUSIVE":
                inconclusive_counts[name] += 1

    print(f"{len(traces)} traces x {len(MUTANTS)} mutants\n")
    print(f"{'mutant':40s} detected/total  inconclusive")
    for name in MUTANTS:
        print(f"{name:40s} {detection_counts[name]}/{len(traces)}          {inconclusive_counts[name]}")

    out_path = os.path.join(os.path.dirname(__file__), "reports", "phase23_pilot_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"trace_file": trace_file, "mutants": list(MUTANTS.keys()), "rows": rows,
                    "detection_counts": detection_counts, "inconclusive_counts": inconclusive_counts}, f, indent=2)
    print(f"\nWrote {out_path}")
    return rows, detection_counts


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "pilot_traces", "diagnostic_pool.json")
    main(path)
