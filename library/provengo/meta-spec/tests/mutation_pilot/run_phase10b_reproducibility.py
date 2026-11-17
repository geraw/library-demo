"""
Phase 10B Section 13: reproducibility check on a small, EXPLICITLY documented subset
of traces -- deliberately including BOTH a detecting and a non-detecting example per
mutant (per the task's explicit instruction not to cherry-pick only successful kills).
Repeats each (trace, mutant) pair 5 times with a fresh reset each time and reports
whether the classification is stable.

The subset below is chosen from the real Phase 10B detection matrix
(reports/phase10b_detection_matrix.json), not invented -- see SUBSET's own comments
for exactly which real trace/classification each entry reproduces.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from run_phase10b_batch import run_one, classify, REFERENCE_URL, MUTANTS, EXPERIMENTS_DIR  # noqa: E402
from replay_driver import load_trace  # noqa: E402

REPEATS = 5


def main(subset):
    results = {}
    for entry in subset:
        file_name, trace_index, mutant, original_classification = entry
        path = os.path.join(EXPERIMENTS_DIR, file_name)
        events = load_trace(path, trace_index)
        key = f"{file_name}#{trace_index}/{mutant}"
        outcomes = []
        for attempt in range(REPEATS):
            ref = run_one(REFERENCE_URL, events)
            mut = run_one(MUTANTS[mutant], events)
            c = classify(ref, mut)
            outcomes.append(c)
        stable = len(set(outcomes)) == 1
        results[key] = {
            "original_classification": original_classification,
            "repeat_outcomes": outcomes,
            "stable": stable,
            "matches_original": stable and outcomes[0] == original_classification,
        }
        print(f"{key}: original={original_classification} repeats={outcomes} stable={stable}")

    out_path = os.path.join(os.path.dirname(__file__), "reports", "phase10b_reproducibility.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"repeats_per_entry": REPEATS, "results": results}, f, indent=2)
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    # Populated by the orchestrating script after the final detection matrix is read,
    # so this file's SUBSET always reflects the real, current matrix -- see
    # finalize_reproducibility_subset.py.
    import finalize_reproducibility_subset as sel  # noqa: E402
    main(sel.build_subset())
