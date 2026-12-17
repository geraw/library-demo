"""Phase 4 primary comparison driver: for each fresh pool, selects via winner/runner-up/production
(all three via select_all_functions.js, the REAL unmodified ensemble-code.js functions called in a
vm sandbox, reused unmodified from phase_2_ranking_comparison) plus a seeded random baseline, dedupes
identical ensembles across methods, and replays each UNIQUE ensemble exactly once via
evaluate_selected_ensemble.py's evaluate_ensemble_full (reused unmodified, imported not reimplemented).
"""
from __future__ import annotations
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]  # .../bug_detection_eval
SELECT_ALL_JS = EVAL_DIR / "research_analysis/final_optimization/phase_2_ranking_comparison/src/select_all_functions.js"
RANDOM_JS = HERE / "select_random_baseline.js"
V4_SRC = EVAL_DIR / "research_analysis/ranking_framework_v4/src"
sys.path.insert(0, str(V4_SRC))
from evaluate_selected_ensemble import evaluate_ensemble_full, FROZEN_FAULT_INVENTORY  # noqa: E402

PHASE4 = HERE.parent
POOLS_DIR = PHASE4 / "data" / "pools_p4"
OUT_DIR = PHASE4 / "data" / "primary"
OUT_DIR.mkdir(parents=True, exist_ok=True)

METHODS = {
    "winner": "hy3ProfileALogRankingFunction",
    "runner_up": "hy2ProfileBLinearRankingFunction",
    "production": "combinedCoverageFunctionV3",
}
NUM_POOLS = 10
SIZE = 5


def run_node_select_all(pool_path: Path, out_dir: Path, size: int):
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", str(SELECT_ALL_JS), str(pool_path), str(out_dir), str(size)],
                    check=True, capture_output=True, text=True)


def run_node_random(pool_path: Path, pool_id: str, out_path: Path, size: int):
    subprocess.run(["node", str(RANDOM_JS), str(pool_path), pool_id, str(out_path), str(size)],
                    check=True, capture_output=True, text=True)


def main():
    t_start = time.time()
    replay_cache: dict[tuple, dict] = {}  # (pool_id, indices_tuple) -> eval result
    replay_count = 0
    reuse_count = 0
    all_results = []

    for i in range(NUM_POOLS):
        pool_id = f"p4_pool_{i}"
        pool_path = POOLS_DIR / f"pool_{i}.json"
        pool = json.loads(pool_path.read_text(encoding="utf-8"))
        sel_out_dir = OUT_DIR / f"select_{pool_id}"
        run_node_select_all(pool_path, sel_out_dir, SIZE)
        random_out = sel_out_dir / "select_random.json"
        run_node_random(pool_path, pool_id, random_out, SIZE)

        method_indices = {}
        method_meta = {}
        for method, fn_name in METHODS.items():
            sel = json.loads((sel_out_dir / f"select_{fn_name}.json").read_text(encoding="utf-8"))
            method_indices[method] = tuple(sel["selected_indices"])
            method_meta[method] = {"score": sel["score"], "num_exact_ties": sel["num_exact_ties"],
                                    "total_combos_searched": sel["total_combos_searched"]}
        rnd = json.loads(random_out.read_text(encoding="utf-8"))
        method_indices["random"] = tuple(rnd["selected_indices"])
        method_meta["random"] = {}

        for method, indices in method_indices.items():
            key = (pool_id, indices)
            if key in replay_cache:
                result = replay_cache[key]
                reuse_count += 1
            else:
                result = evaluate_ensemble_full(pool, list(indices), label=f"{pool_id}_{method}")
                replay_cache[key] = result
                replay_count += 1
            entry = {
                "pool_id": pool_id, "method": method, "ranking_function": METHODS.get(method, "random"),
                "indices": list(indices), **method_meta[method],
                "status_by_fault": result["status_by_fault"],
                "detected": result["detected"], "applicable_evaluated": result["applicable_evaluated"],
                "notes": result["notes"],
            }
            all_results.append(entry)
            print(f"[{pool_id}] {method}: indices={list(indices)} detected={result['detected']} "
                  f"(cache_key_reused={key in replay_cache and replay_cache[key] is result and (pool_id, indices) in replay_cache})")

    elapsed = round(time.time() - t_start, 1)
    summary = {
        "num_pools": NUM_POOLS, "ensemble_size": SIZE,
        "total_method_evaluations_requested": NUM_POOLS * 4,
        "unique_replays_performed": replay_count,
        "reused_from_dedup": reuse_count,
        "elapsed_s": elapsed,
        "results": all_results,
    }
    out_path = PHASE4 / "data" / "primary_results.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nDONE: {replay_count} unique replays, {reuse_count} reused, {elapsed}s total")
    print(f"Fault inventory computed: {FROZEN_FAULT_INVENTORY}")


if __name__ == "__main__":
    main()
