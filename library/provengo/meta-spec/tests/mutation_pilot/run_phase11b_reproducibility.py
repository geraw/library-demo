"""
Phase 11B reproducibility check (Section 20): a small, explicitly-documented subset of
FRESH trace/mutant pairs, deliberately including both a DETECTED and a NOT_DETECTED
example for every one of the five mutants (M1-M5, M5 new), repeated 5 times each with
a fresh reset every time. Not cherry-picked to only show kills.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from run_phase10b_batch import run_one, classify, EXPERIMENTS_DIR  # noqa: E402
from run_phase11b_batch import REFERENCE_URL, MUTANTS  # noqa: E402
from replay_driver import load_trace  # noqa: E402

REPEATS = 5

# Real (file, trace_index, mutant, original_classification) entries pulled directly
# from reports/phase11b_detection_matrix.json -- one DETECTED + one NOT_DETECTED per
# mutant, not invented.
SUBSET = [
    ("phase11b_fresh_pool1.json", 1, "M1", "DETECTED"),
    ("phase11b_fresh_pool1.json", 0, "M1", "NOT_DETECTED"),
    ("phase11b_fresh_pool2.json", 9, "M2", "DETECTED"),
    ("phase11b_fresh_pool1.json", 0, "M2", "NOT_DETECTED"),
    ("phase11b_fresh_pool1.json", 6, "M3", "DETECTED"),
    ("phase11b_fresh_pool1.json", 0, "M3", "NOT_DETECTED"),
    ("phase11b_fresh_pool1.json", 0, "M4", "DETECTED"),
    ("phase11b_fresh_pool1.json", 1, "M4", "NOT_DETECTED"),
    ("phase11b_fresh_pool1.json", 3, "M5", "DETECTED"),
    ("phase11b_fresh_pool1.json", 0, "M5", "NOT_DETECTED"),
]


def main():
    results = {}
    for file_name, trace_index, mutant, original_classification in SUBSET:
        path = os.path.join(EXPERIMENTS_DIR, file_name)
        events = load_trace(path, trace_index)
        key = f"{file_name}#{trace_index}/{mutant}"
        outcomes = []
        for _ in range(REPEATS):
            ref = run_one(REFERENCE_URL, events)
            mut = run_one(MUTANTS[mutant], events)
            outcomes.append(classify(ref, mut))
        stable = len(set(outcomes)) == 1
        results[key] = {
            "original_classification": original_classification,
            "repeat_outcomes": outcomes,
            "stable": stable,
        }
        print(f"{key}: original={original_classification} repeats={outcomes} stable={stable}")

    out_path = os.path.join(os.path.dirname(__file__), "reports", "phase11b_reproducibility.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    all_stable = all(v["stable"] for v in results.values())
    print(f"\nAll {len(results)} entries stable: {all_stable}")
    print(f"Written to {out_path}")


if __name__ == "__main__":
    main()
