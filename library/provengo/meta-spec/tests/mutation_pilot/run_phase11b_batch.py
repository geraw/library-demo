"""
Phase 11B batch runner: full-trace replay of 5 FRESH, independently-generated trace
pools (phase11b_fresh_pool{1..5}.json, 10 traces each, none reused from any historical
Phase 4/4.2/10B file) against the reference SUT and all FIVE mutants (M1-M5, M5 new
this phase). Reuses Phase 10B's `run_one`/`classify` logic unmodified (imported, not
copy-pasted-and-diverged) and Phase 4-9A's validated `verify_state_features.py` ground-
truth reconstruction, unmodified.

Output: library/provengo/meta-spec/tests/mutation_pilot/reports/phase11b_detection_matrix.json
(new file; does not touch phase10b_detection_matrix.json or any historical experiment file).
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from replay_driver import load_trace  # noqa: E402
from run_phase10b_batch import run_one, classify  # noqa: E402  (reused unmodified)
import verify_state_features as vsf  # noqa: E402

EXPERIMENTS_DIR = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "products", "coverage-experiments"
))

POOLS = [f"phase11b_fresh_pool{i}.json" for i in range(1, 6)]
TRACES_PER_FILE = 10

REFERENCE_URL = "http://localhost:23250"
MUTANTS = {
    "M1": "http://localhost:23251",
    "M2": "http://localhost:23252",
    "M3": "http://localhost:23253",
    "M4": "http://localhost:23254",
    "M5": "http://localhost:23255",
}


def main():
    matrix = []
    t_start = time.time()
    total_pairs = 0

    for file_name in POOLS:
        path = os.path.join(EXPERIMENTS_DIR, file_name)
        for trace_index in range(TRACES_PER_FILE):
            events = load_trace(path, trace_index)

            gt_observed, gt_marker_fired = vsf.replay_trace(events)

            reference_result = run_one(REFERENCE_URL, events)

            row = {
                "dataset": "phase11b_fresh",
                "trace_file": file_name,
                "trace_index": trace_index,
                "reference": reference_result,
                "mutants": {},
                "ground_truth_state_features_observed": [k for k, v in gt_observed.items() if v],
                "ground_truth_markers_fired": [k for k, v in gt_marker_fired.items() if v],
            }

            for mutant_name, mutant_url in MUTANTS.items():
                mutant_result = run_one(mutant_url, events)
                classification = classify(reference_result, mutant_result)
                row["mutants"][mutant_name] = {
                    "classification": classification,
                    "violation_count": len(mutant_result.get("mismatches", [])),
                    "first_violation_event_index": (
                        mutant_result["mismatches"][0]["index"] if mutant_result.get("mismatches") else None
                    ),
                    "infra_failure_count": len(mutant_result.get("infra_failures", [])),
                }
                total_pairs += 1

            matrix.append(row)
            elapsed = time.time() - t_start
            print(
                f"[{file_name}#{trace_index}] "
                f"ref={'VALID' if reference_result['ok'] and not reference_result['mismatches'] and not reference_result['infra_failures'] else 'INVALID'} "
                + " ".join(f"{m}={row['mutants'][m]['classification']}" for m in MUTANTS)
                + f" elapsed={elapsed:.1f}s",
                flush=True,
            )

    out_path = os.path.join(os.path.dirname(__file__), "reports", "phase11b_detection_matrix.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "generated_by": "run_phase11b_batch.py",
            "pools": POOLS,
            "reference_url": REFERENCE_URL,
            "mutant_urls": MUTANTS,
            "total_traces": len(matrix),
            "total_trace_mutant_pairs": total_pairs,
            "total_elapsed_seconds": time.time() - t_start,
            "rows": matrix,
        }, f, indent=2)

    print(f"\nWrote detection matrix ({len(matrix)} traces, {total_pairs} trace-mutant pairs) to {out_path}")
    print(f"Total elapsed: {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
