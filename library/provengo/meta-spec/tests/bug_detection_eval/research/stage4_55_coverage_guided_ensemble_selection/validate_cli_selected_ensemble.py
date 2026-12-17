"""Stage 4.55 Part 10: real-SUT validation of an ensemble that was AUTOMATICALLY selected by the
real `provengo ensemble` CLI (genetic algorithm, restR50RankingFunction, over the 58-trace mixed
candidate population). No fault outcomes were used at selection time -- this script only measures
what the automatic selection achieved, after the fact.
"""
from __future__ import annotations
import json
import sys
import time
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


def main(ensemble_file, label):
    ensemble = json.loads((HERE / "data" / ensemble_file).read_text())
    t0 = time.time()
    result = evaluate_ensemble_full_v4(ensemble, list(range(len(ensemble))), label=label)
    result["wall_time_s"] = round(time.time() - t0, 1)
    out_path = HERE / "data" / f"{label}_real_sut_result.json"
    out_path.write_text(json.dumps(result, indent=2, default=str))
    print(f"{label}: detected={result['detected']} n={len(result['detected'])} notes={result['notes']} time={result['wall_time_s']}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
