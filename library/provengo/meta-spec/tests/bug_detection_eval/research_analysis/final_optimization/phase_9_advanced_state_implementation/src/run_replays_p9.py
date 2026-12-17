"""Phase 9 section 7: replays exactly the uncached (pool, indices) pairs from
data/replay_plan.json's "uncached_pairs" list, reusing Phase 4's evaluate_ensemble_full UNMODIFIED
(imported, not reimplemented) -- same frozen 10-fault inventory, same 6-status vocabulary, same
adapters as every prior phase this session. Writes one result file per pair into data/new_replays/.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]  # final_optimization
EVAL_DIR = HERE.parents[3]  # bug_detection_eval
V4_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V4_SRC))
from evaluate_selected_ensemble import evaluate_ensemble_full  # noqa: E402

POOL_PATHS = {
    "v4_pool_0": EVAL_DIR / "research_analysis" / "ranking_framework_v4" / "data" / "pools_v4" / "pool_0.json",
    "v4_pool_1": EVAL_DIR / "research_analysis" / "ranking_framework_v4" / "data" / "pools_v4" / "pool_1.json",
    "v4_pool_2": EVAL_DIR / "research_analysis" / "ranking_framework_v4" / "data" / "pools_v4" / "pool_2.json",
    "v5_pool_0": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_0.json",
    "v5_pool_1": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_1.json",
    "v5_pool_2": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_2.json",
    "v5_pool_3": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_3.json",
    "v5_pool_4": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_4.json",
    "v5_pool_5": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_5.json",
    "v5_pool_6": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_6.json",
    "v5_pool_7": EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5" / "pool_7.json",
}


def main():
    plan_path = FO / "phase_9_advanced_state_implementation" / "data" / "replay_plan.json"
    out_dir = FO / "phase_9_advanced_state_implementation" / "data" / "new_replays"
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    todo = plan["uncached_pairs"]
    print(f"Replaying {len(todo)} uncached (pool, ensemble) pairs (of {plan['total_distinct_pairs']} distinct pairs total)...", flush=True)
    for i, item in enumerate(todo):
        pool_key, indices = item["pool"], item["indices"]
        pool = json.loads(POOL_PATHS[pool_key].read_text(encoding="utf-8"))
        label = f"{pool_key}_{'_'.join(map(str, indices))}"
        out_path = out_dir / f"{label}.json"
        if out_path.exists():
            print(f"[{i+1}/{len(todo)}] {label} already replayed, skipping", flush=True)
            continue
        result = evaluate_ensemble_full(pool, indices, label=label)
        result["pool_key"] = pool_key
        result["configs"] = item["configs"]
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"[{i+1}/{len(todo)}] wrote {out_path.name} status={result.get('status_by_fault')}", flush=True)
    print("DONE")


if __name__ == "__main__":
    main()
