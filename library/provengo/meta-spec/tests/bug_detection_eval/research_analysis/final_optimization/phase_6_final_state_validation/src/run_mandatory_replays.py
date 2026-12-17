"""Phase 6 sections 5/6: replays exactly the (pool, indices) pairs in
data/mandatory_plus_H_needed_replays.json's "uncached" list that are not already covered by the
Phase 6 master replay cache (which itself consolidates Phases 2/4/5), reusing Phase 4's
evaluate_ensemble_full UNMODIFIED (imported, not reimplemented) -- same frozen 10-fault inventory,
same 6-status vocabulary, same adapters as every prior phase this session."""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V4_SRC = HERE.parents[2] / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V4_SRC))
from evaluate_selected_ensemble import evaluate_ensemble_full  # noqa: E402

EVAL_DIR = HERE.parents[2]  # .../bug_detection_eval
FO = HERE.parents[1]
POOL_PATHS = {
    "v4_pool_0": EVAL_DIR / "ranking_framework_v4" / "data" / "pools_v4" / "pool_0.json",
    "v4_pool_1": EVAL_DIR / "ranking_framework_v4" / "data" / "pools_v4" / "pool_1.json",
    "v4_pool_2": EVAL_DIR / "ranking_framework_v4" / "data" / "pools_v4" / "pool_2.json",
    "v5_pool_0": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_0.json",
    "v5_pool_1": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_1.json",
    "v5_pool_2": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_2.json",
    "v5_pool_3": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_3.json",
    "v5_pool_4": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_4.json",
    "v5_pool_5": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_5.json",
    "v5_pool_6": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_6.json",
    "v5_pool_7": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_7.json",
}


def main():
    plan_path = Path(sys.argv[1]) if len(sys.argv) > 1 else FO / "phase_6_final_state_validation" / "data" / "mandatory_plus_H_needed_replays.json"
    out_dir = FO / "phase_6_final_state_validation" / "data" / "new_replays"
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    todo = plan["uncached"]
    print(f"Replaying {len(todo)} uncached (pool, ensemble) pairs (of {len(plan['all_distinct_pairs'])} distinct pairs total)...", flush=True)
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
        result["config_hint"] = item["config"]
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"[{i+1}/{len(todo)}] wrote {out_path} detected={result.get('detected')}", flush=True)
    print("DONE")


if __name__ == "__main__":
    main()
