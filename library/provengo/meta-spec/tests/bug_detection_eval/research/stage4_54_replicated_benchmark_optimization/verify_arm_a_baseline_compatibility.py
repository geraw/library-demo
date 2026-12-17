"""Stage 4.54 Part 3: verify the 22 historical Arm A (Stage 4.45, R50 Log blind, natural-trace)
ensembles are compatible with the CURRENT production evaluator. Their stamped
fault_inventory_version ("v4_14fault_plus_b3_evidence_2") predates Stage 4.52.1's B2
success-gating fix (current: "v4_14fault_plus_b3_evidence_2_b2_success_gated"). Stage 4.52.1's
own structural scan already found 0 B2/B3 candidates across the entire Arm A/B natural/
motif-guided pool corpus (50+50 traces) -- the ONLY code path the fix touches -- so these 22
historical results should be exactly reproducible under the current evaluator. This script
re-runs a SAMPLE (not all 22, to bound real-SUT cost) with the CURRENT evaluator and compares
against the frozen historical "detected" set, rather than assuming compatibility.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "stage1_4_cache_infrastructure" / "scripts"))

from evaluate_selected_ensemble_v4 import evaluate_ensemble_full_v4  # noqa: E402

RESULTS_DIR = EVAL_DIR / "research" / "stage4_45_real_detection_eval" / "data" / "pool_results"

POOL_FILE_MAP = {
    "stage1_6_13_natural_pool_00": EVAL_DIR / "research_analysis" / "final_optimization" / "stage1_6_13" / "data" / "pools" / "stage1_6_13_natural_pool_00.json",
    "stage1_6_13_natural_pool_05": EVAL_DIR / "research_analysis" / "final_optimization" / "stage1_6_13" / "data" / "pools" / "stage1_6_13_natural_pool_05.json",
    "stage2_9_batch_01_d80": EVAL_DIR / "research_analysis" / "final_optimization" / "stage2_9" / "data" / "batch_01_d80.lean.json",
}


def main():
    samples = []
    for pool_id, pool_path in POOL_FILE_MAP.items():
        sel_path = RESULTS_DIR / f"_sel_{pool_id}.json"
        hist_result_path = RESULTS_DIR / f"{pool_id}_result.json"
        if not (pool_path.exists() and sel_path.exists() and hist_result_path.exists()):
            print(f"SKIP {pool_id}: missing file(s) ({pool_path.exists()=}, {sel_path.exists()=}, {hist_result_path.exists()=})")
            continue
        sel = json.loads(sel_path.read_text())
        hist = json.loads(hist_result_path.read_text())
        pool = json.loads(pool_path.read_text())
        indices = sel["selected_indices"]

        print(f"\n=== {pool_id} === indices={indices}")
        print("historical fault_inventory_version:", hist.get("fault_inventory_version"))
        print("historical detected:", hist.get("detected"))

        result = evaluate_ensemble_full_v4(pool, indices, label=f"stage4_54_rebaseline_{pool_id}")
        print("current  fault_inventory_version:", result["fault_inventory_version"])
        print("current  detected:                ", result["detected"])

        match = result["detected"] == hist.get("detected")
        print("MATCH:", match)
        samples.append({
            "pool_id": pool_id, "indices": indices,
            "historical_version": hist.get("fault_inventory_version"),
            "historical_detected": hist.get("detected"),
            "current_version": result["fault_inventory_version"],
            "current_detected": result["detected"],
            "match": match,
        })

    out = {
        "samples": samples,
        "all_match": all(s["match"] for s in samples) if samples else None,
        "note": "Only a SAMPLE of the 22 historical Arm A ensembles was re-run (real-SUT cost "
                "bound). Stage 4.52.1's structural scan already found 0 B2/B3 candidates across "
                "the full Arm A/B natural+motif-guided corpus (100 traces) -- the only code path "
                "the version-bumping fix touches -- so the remaining 19 historical results are "
                "treated as compatible by that independent structural evidence, not re-run here.",
    }
    out_path = HERE / "data" / "arm_a_baseline_compatibility_sample.json"
    out_path.write_text(json.dumps(out, indent=2, default=str))
    print("\n\nWrote", out_path)
    print(json.dumps({k: v for k, v in out.items() if k != "samples"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
