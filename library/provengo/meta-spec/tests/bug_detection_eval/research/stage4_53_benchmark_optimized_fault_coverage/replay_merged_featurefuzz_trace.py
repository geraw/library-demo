"""Stage 4.53: real paired healthy/faulty SUT replay of the merged featurefuzz trace (C1+C3),
via the real production evaluate_candidate_state_faults (state_fault_adapters.py) -- 2 healthy +
2 faulty = 4 launches."""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "research_analysis" / "ranking_framework_v3" / "src"))

from build_and_verify_featurefuzz_offline import build_merged  # noqa: E402
from state_fault_adapters import evaluate_candidate_state_faults  # noqa: E402


def main():
    combined, starts, metas, lens = build_merged()
    print(f"Merged featurefuzz trace: {len(combined)} events")

    print("\nLaunches 1-4/4: C1+C3 via evaluate_candidate_state_faults (manages its own replay)...")
    result = evaluate_candidate_state_faults([combined], fault_ids=("C1", "C3"))
    print("  fault_detected:", result["fault_detected"])
    print("  infra_errors:", result["infra_errors"])

    detected = [f for f, v in result["fault_detected"].items() if v]
    print("\n=== REAL-SUT CONFIRMED DETECTIONS (merged featurefuzz trace) ===")
    print(detected, f"-- {len(detected)}/2 featurefuzz faults confirmed in this single trace")

    out = {
        "n_events": len(combined),
        "confirmed_detections": detected,
        "fault_detected": result["fault_detected"],
        "infra_errors": result["infra_errors"],
    }
    out_path = Path(__file__).parent / "data" / "merged_featurefuzz_real_sut_results.json"
    out_path.write_text(json.dumps(out, indent=2))
    print("Wrote", out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
