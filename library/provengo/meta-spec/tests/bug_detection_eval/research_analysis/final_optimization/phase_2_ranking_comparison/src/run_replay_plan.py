"""Phase 2 (final-optimization campaign): replays exactly the 14 (pool, ensemble) pairs in
data/replay_plan.json["to_replay"] that are not already covered by an existing Phase 4/5
eval_A.json / eval_hy3_A.json result (data/reuse_index.json), reusing Phase 4's
evaluate_ensemble_full UNMODIFIED (imported, not reimplemented) -- same 10-fault frozen inventory,
same 6-status vocabulary, same adapters.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V4_SRC = HERE.parents[2] / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V4_SRC))
from evaluate_selected_ensemble import evaluate_ensemble_full  # noqa: E402

EVAL_DIR = HERE.parents[2]  # .../bug_detection_eval
POOL_PATHS = {
    "v4_pool_0": EVAL_DIR / "ranking_framework_v4" / "data" / "pools_v4" / "pool_0.json",
    "v4_pool_1": EVAL_DIR / "ranking_framework_v4" / "data" / "pools_v4" / "pool_1.json",
    "v4_pool_2": EVAL_DIR / "ranking_framework_v4" / "data" / "pools_v4" / "pool_2.json",
    "v5_pool_0": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_0.json",
    "v5_pool_3": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_3.json",
    "v5_pool_6": EVAL_DIR / "ranking_framework_v5" / "data" / "pools_v5" / "pool_6.json",
}


def main():
    plan_path = HERE.parent / "data" / "replay_plan.json"
    out_dir = HERE.parent / "data" / "replays"
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    to_replay = plan["to_replay"]
    print(f"Replaying {len(to_replay)} (pool, ensemble) pairs...", flush=True)
    for i, (pool_key, indices, fns) in enumerate(to_replay):
        pool = json.loads(POOL_PATHS[pool_key].read_text(encoding="utf-8"))
        label = f"{pool_key}_{'_'.join(map(str, indices))}"
        out_path = out_dir / f"{label}.json"
        if out_path.exists():
            print(f"[{i+1}/{len(to_replay)}] {label} already replayed, skipping", flush=True)
            continue
        result = evaluate_ensemble_full(pool, indices, label=label)
        result["pool_key"] = pool_key
        result["functions_using_this_ensemble"] = fns
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"[{i+1}/{len(to_replay)}] wrote {out_path}", flush=True)
    print("DONE")


if __name__ == "__main__":
    main()
