"""Stage 4.53: real paired healthy/faulty SUT replay of the single merged netbox_gitea trace
(F1+F2+F3+F4+F5+F6), using REAL production replay+detector functions, never reimplemented.

Frozen execution plan (documented before launch, per Part 7's pre-batch-checks requirement):
  - F1, F6: generic whole-trace replay_full (evaluate_candidate_3fault.py) -- 1 healthy + 2 faulty
    (F1-mode, F6-mode) = 3 launches. Detection = faulty mismatch_indices - healthy mismatch_indices
    containing the fault's own probe index.
  - F2, F5: evaluate_candidate_body_faults (fault_pipeline_adapter.py) on the combined trace as a
    1-trace ensemble -- 2 healthy + 2 faulty = 4 launches (this function manages its own replay).
  - F3, F4: evaluate_candidate_state_faults (state_fault_adapters.py) on the combined trace as a
    1-trace ensemble -- 2 healthy + 2 faulty = 4 launches (this function manages its own replay).
  Total: 11 real SUT launches.
Pre-flight: disk space and lingering java/node process checks must be done by the caller shell
before running this script (done manually before every invocation in this session).
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(Path(__file__).parents[2] / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(Path(__file__).parents[2] / "ranking_pilot_3fault" / "scripts"))

from build_and_verify_netbox_offline import build_merged  # noqa: E402

import evaluate_candidate_3fault as e3f  # noqa: E402
from fault_pipeline_adapter import evaluate_candidate_body_faults  # noqa: E402
from state_fault_adapters import evaluate_candidate_state_faults  # noqa: E402


def main():
    combined, starts, metas, lens = build_merged()
    print(f"Merged netbox_gitea trace: {len(combined)} events")

    detected = set()

    # --- F1, F6: generic replay_full, shared healthy baseline ---
    print("\nLaunch 1/11: healthy baseline (netbox_gitea, generic replay_full)...")
    healthy = e3f.replay_full(e3f.HEALTHY_STARTERS["netbox_gitea"], combined)
    print("  ok=", healthy["ok"], "infra_error=", healthy["infra_error"])

    print("Launch 2/11: faulty F1 (generic replay_full)...")
    faulty_f1 = e3f.replay_full(lambda: e3f.FAULTY_STARTERS["netbox_gitea"]("F1"), combined)
    print("  ok=", faulty_f1["ok"], "infra_error=", faulty_f1["infra_error"])

    print("Launch 3/11: faulty F6 (generic replay_full)...")
    faulty_f6 = e3f.replay_full(lambda: e3f.FAULTY_STARTERS["netbox_gitea"]("F6"), combined)
    print("  ok=", faulty_f6["ok"], "infra_error=", faulty_f6["infra_error"])

    if healthy["ok"] and faulty_f1["ok"]:
        new_mismatches_f1 = set(faulty_f1["mismatch_indices"]) - set(healthy["mismatch_indices"])
        f1_probe = starts["F1"] + metas["F1"]["probe_idx"]
        print(f"  F1 new_mismatches={sorted(new_mismatches_f1)} probe_idx={f1_probe}")
        if f1_probe in new_mismatches_f1:
            detected.add("F1")
    if healthy["ok"] and faulty_f6["ok"]:
        new_mismatches_f6 = set(faulty_f6["mismatch_indices"]) - set(healthy["mismatch_indices"])
        f6_probe = starts["F6"] + metas["F6"]["probe_idx"]
        print(f"  F6 new_mismatches={sorted(new_mismatches_f6)} probe_idx={f6_probe}")
        if f6_probe in new_mismatches_f6:
            detected.add("F6")

    # --- F2, F5: real production body-fault evaluator ---
    print("\nLaunches 4-7/11: F2+F5 via evaluate_candidate_body_faults (manages its own replay)...")
    body_result = evaluate_candidate_body_faults([combined], fault_ids=("F2", "F5"))
    print("  fault_detected:", body_result["fault_detected"])
    print("  infra_errors:", body_result["infra_errors"])
    for fid, was_detected in body_result["fault_detected"].items():
        if was_detected:
            detected.add(fid)

    # --- F3, F4: real production state-fault evaluator ---
    print("\nLaunches 8-11/11: F3+F4 via evaluate_candidate_state_faults (manages its own replay)...")
    state_result = evaluate_candidate_state_faults([combined], fault_ids=("F3", "F4"))
    print("  fault_detected:", state_result["fault_detected"])
    print("  infra_errors:", state_result["infra_errors"])
    for fid, was_detected in state_result["fault_detected"].items():
        if was_detected:
            detected.add(fid)

    print("\n=== REAL-SUT CONFIRMED DETECTIONS (merged netbox_gitea trace) ===")
    order = ["F1", "F2", "F3", "F4", "F5", "F6"]
    confirmed = [f for f in order if f in detected]
    print(confirmed, f"-- {len(confirmed)}/6 netbox_gitea faults confirmed in this single trace")

    out = {
        "n_events": len(combined),
        "confirmed_detections": confirmed,
        "f1_f6_detail": {
            "healthy_ok": healthy["ok"], "faulty_f1_ok": faulty_f1["ok"], "faulty_f6_ok": faulty_f6["ok"],
            "healthy_mismatches": healthy.get("mismatch_indices"),
            "faulty_f1_mismatches": faulty_f1.get("mismatch_indices"),
            "faulty_f6_mismatches": faulty_f6.get("mismatch_indices"),
        },
        "body_faults_result": {"fault_detected": body_result["fault_detected"], "infra_errors": body_result["infra_errors"]},
        "state_faults_result": {"fault_detected": state_result["fault_detected"], "infra_errors": state_result["infra_errors"]},
    }
    out_path = Path(__file__).parent / "data" / "merged_netbox_gitea_real_sut_results.json"
    out_path.write_text(json.dumps(out, indent=2))
    print("Wrote", out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
