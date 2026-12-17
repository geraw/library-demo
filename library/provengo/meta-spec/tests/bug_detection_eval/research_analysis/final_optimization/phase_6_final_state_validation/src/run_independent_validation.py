"""Phase 6 section 8: independent validation of the frozen challenger vs. Config A (original
five) on the 15 genuinely fresh Phase-6 pools. Must only be run AFTER data/frozen_config_p6.json
exists (written by make_frozen_config.py from development evidence alone). Computes selection via
select_challenger_vs_A.js (node) for every fresh pool, dedupes identical (pool, ensemble) pairs
against the master cache and against each other, replays only what's missing via
evaluate_ensemble_full (imported unmodified), and writes data/independent_validation_results.json.
"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE6 = HERE.parent
EVAL_DIR = PHASE6.parents[2]
V4_SRC = PHASE6.parents[1] / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V4_SRC))
from evaluate_selected_ensemble import evaluate_ensemble_full  # noqa: E402

POOLS_P6 = PHASE6 / "data" / "pools_p6"
N_FRESH = 15


def main():
    frozen = json.loads((PHASE6 / "data" / "frozen_config_p6.json").read_text(encoding="utf-8"))
    mask_a = frozen["baseline_A"]["mask"]
    mask_ch = frozen["challenger"]["mask"]
    size = frozen["ensemble_size"]
    weight = frozen["state_ctd_weight"]

    sel_dir = PHASE6 / "data" / "p6_selections"
    sel_dir.mkdir(parents=True, exist_ok=True)
    selections = {}
    for i in range(N_FRESH):
        pool_path = POOLS_P6 / f"pool_{i}.json"
        out_path = sel_dir / f"pool_{i}_selection.json"
        if not out_path.exists():
            subprocess.run([
                "node", str(HERE / "select_challenger_vs_A.js"),
                str(pool_path), str(out_path), str(mask_a), str(mask_ch), str(size), str(weight),
            ], check=True, cwd=str(HERE))
        selections[f"p6_pool_{i}"] = json.loads(out_path.read_text(encoding="utf-8"))

    cache = json.loads((PHASE6 / "data" / "master_replay_cache.json").read_text(encoding="utf-8"))["cache"]
    new_dir = PHASE6 / "data" / "new_replays_p6"
    new_dir.mkdir(parents=True, exist_ok=True)

    results = {}
    replay_log = []
    for pool_key, sel in selections.items():
        idx = int(pool_key.split("_")[-1])
        pool_path = POOLS_P6 / f"pool_{idx}.json"
        pool = json.loads(pool_path.read_text(encoding="utf-8"))
        out_pair = {}
        for role, entry in (("A", sel["A"]), ("challenger", sel["challenger"])):
            indices = sorted(entry["selected_indices"])
            cache_key = f"{pool_key}|{json.dumps(indices)}"
            local_label = f"{pool_key}_{role}_{'_'.join(map(str, indices))}"
            local_path = new_dir / f"{local_label}.json"
            if cache_key in cache:
                status_by_fault = cache[cache_key]
                source = "master_cache"
            elif local_path.exists():
                status_by_fault = json.loads(local_path.read_text(encoding="utf-8"))["status_by_fault"]
                source = "already_replayed_this_run"
            else:
                res = evaluate_ensemble_full(pool, indices, label=local_label)
                local_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
                status_by_fault = res["status_by_fault"]
                source = "new_replay"
                replay_log.append(local_label)
            out_pair[role] = {"indices": indices, "status_by_fault": status_by_fault, "source": source}
        results[pool_key] = out_pair

    out = {
        "mask_a": mask_a, "mask_challenger": mask_ch, "n_pools": N_FRESH,
        "new_replays_this_run": replay_log, "results": results,
    }
    (PHASE6 / "data" / "independent_validation_raw.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Independent validation raw results written. New replays this run: {len(replay_log)}")
    for pk, pair in results.items():
        a_det = sorted(f for f, v in pair["A"]["status_by_fault"].items() if v == "DETECTED")
        c_det = sorted(f for f, v in pair["challenger"]["status_by_fault"].items() if v == "DETECTED")
        print(f"  {pk}: A={a_det} challenger={c_det} identical_selection={selections[pk]['identical_selection']}")


if __name__ == "__main__":
    main()
