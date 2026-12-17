"""Phase 4 section 7: ensemble-size-3 sensitivity check, winner/runner-up/production, on the
predefined subset (pools 0-4), run and reported SEPARATELY from the primary size-5 comparison
(never combined). Size-10 is declared degenerate in frozen_config.json and not run at all."""
from __future__ import annotations
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
SELECT_ALL_JS = EVAL_DIR / "research_analysis/final_optimization/phase_2_ranking_comparison/src/select_all_functions.js"
V4_SRC = EVAL_DIR / "research_analysis/ranking_framework_v4/src"
sys.path.insert(0, str(V4_SRC))
from evaluate_selected_ensemble import evaluate_ensemble_full  # noqa: E402

PHASE4 = HERE.parent
POOLS_DIR = PHASE4 / "data" / "pools_p4"
OUT_DIR = PHASE4 / "data" / "size3"
OUT_DIR.mkdir(parents=True, exist_ok=True)

METHODS = {
    "winner": "hy3ProfileALogRankingFunction",
    "runner_up": "hy2ProfileBLinearRankingFunction",
    "production": "combinedCoverageFunctionV3",
}
SUBSET = [0, 1, 2, 3, 4]
SIZE = 3


def main():
    t_start = time.time()
    replay_cache = {}
    replay_count = 0
    reuse_count = 0
    all_results = []

    for i in SUBSET:
        pool_id = f"p4_pool_{i}"
        pool_path = POOLS_DIR / f"pool_{i}.json"
        pool = json.loads(pool_path.read_text(encoding="utf-8"))
        sel_out_dir = OUT_DIR / f"select_{pool_id}"
        sel_out_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["node", str(SELECT_ALL_JS), str(pool_path), str(sel_out_dir), str(SIZE)],
                        check=True, capture_output=True, text=True)

        method_indices = {}
        method_meta = {}
        for method, fn_name in METHODS.items():
            sel = json.loads((sel_out_dir / f"select_{fn_name}.json").read_text(encoding="utf-8"))
            method_indices[method] = tuple(sel["selected_indices"])
            method_meta[method] = {"score": sel["score"], "num_exact_ties": sel["num_exact_ties"]}

        for method, indices in method_indices.items():
            key = (pool_id, indices)
            if key in replay_cache:
                result = replay_cache[key]
                reuse_count += 1
            else:
                result = evaluate_ensemble_full(pool, list(indices), label=f"{pool_id}_{method}_size3")
                replay_cache[key] = result
                replay_count += 1
            entry = {
                "pool_id": pool_id, "method": method, "ranking_function": METHODS[method],
                "indices": list(indices), **method_meta[method],
                "detected": result["detected"], "status_by_fault": result["status_by_fault"],
                "notes": result["notes"],
            }
            all_results.append(entry)
            print(f"[size3][{pool_id}] {method}: indices={list(indices)} detected={result['detected']}")

    elapsed = round(time.time() - t_start, 1)
    out = {"ensemble_size": SIZE, "subset_pools": SUBSET, "unique_replays": replay_count,
           "reused_from_dedup": reuse_count, "elapsed_s": elapsed, "results": all_results}
    (PHASE4 / "data" / "size3_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nDONE size3: {replay_count} unique replays, {reuse_count} reused, {elapsed}s")


if __name__ == "__main__":
    main()
