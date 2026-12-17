"""Stage 4.54 Part 7: evaluate the 3 leave-one-family-out ablation ensembles through the
REAL, unmodified production evaluator (evaluate_ensemble_full_v4)."""
from __future__ import annotations
import json
import shutil
import sys
import time
from pathlib import Path

MIN_FREE_GB = 5.0

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "stage1_4_cache_infrastructure" / "scripts"))

from evaluate_selected_ensemble_v4 import evaluate_ensemble_full_v4  # noqa: E402

ENSEMBLE_DIR = HERE / "data" / "ablation_ensembles"
RESULTS_DIR = HERE / "data" / "ablation_results"

NAMES = ["drop_literature", "drop_netbox", "drop_featurefuzz"]


def main():
    RESULTS_DIR.mkdir(exist_ok=True, parents=True)
    summary = []
    for name in NAMES:
        result_path = RESULTS_DIR / f"{name}_result.json"
        if result_path.exists():
            print(f"SKIP {name}: already evaluated")
            existing = json.loads(result_path.read_text())
            summary.append(existing)
            continue

        free_gb = shutil.disk_usage(str(HERE)).free / 1e9
        if free_gb < MIN_FREE_GB:
            print(f"ABORTING before {name}: only {free_gb:.1f}GB free (< {MIN_FREE_GB}GB floor)")
            break
        print(f"[preflight] {free_gb:.1f}GB free before {name}")

        ens = json.loads((ENSEMBLE_DIR / f"{name}.json").read_text())
        t0 = time.time()
        result = evaluate_ensemble_full_v4(ens["pool"], [0, 1, 2, 3, 4], label=f"stage4_54_ablation_{name}")
        result["ensemble_name"] = name
        result["provenance"] = ens["provenance"]
        result["trace_hashes"] = ens["trace_hashes"]
        result["expect_missing"] = ens["expect_missing"]
        result["wall_time_s"] = round(time.time() - t0, 1)
        missing_detected = set(ens["expect_missing"]) & set(result["detected"])
        result["expect_missing_actually_detected"] = sorted(missing_detected)
        result_path.write_text(json.dumps(result, indent=2, default=str))
        print(f"{name}: detected={result['detected']} n={len(result['detected'])} "
              f"notes={result['notes']} expect_missing={ens['expect_missing']} "
              f"actually_still_detected_from_dropped_family={sorted(missing_detected)} "
              f"time={result['wall_time_s']}s")
        summary.append(result)

    (RESULTS_DIR / "_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
