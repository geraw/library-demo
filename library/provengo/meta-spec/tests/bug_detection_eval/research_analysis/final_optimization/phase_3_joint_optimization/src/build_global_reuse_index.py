"""Scans every existing eval_*.json (Phase 2's data/replays/*.json + Phase 4/5's pool_N_eval_*.json
and pool_N_eval_hy3_*.json) to build a {pool_key: {indices_tuple_str: result}} index, then checks
Phase 3's own selection_matrix_summary.json against it to find which (pool, function, approach)
selections already have real fault-detection data available to reuse vs which need a new replay.
Pure indexing/lookup -- never replays anything, never invents a result."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]  # .../bug_detection_eval
P2_REPLAYS = EVAL_DIR / "research_analysis/final_optimization/phase_2_ranking_comparison/data/replays"
V4_POOLS = EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4"
V5_POOLS = EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5"

POOL_KEY_FOR_V4_V5_FILE = {
    "pool_0": {"v4": "v4_pool_0", "v5": "v5_pool_0"},
    "pool_1": {"v4": "v4_pool_1", "v5": "v5_pool_1"},
    "pool_2": {"v4": "v4_pool_2", "v5": "v5_pool_2"},
    "pool_3": {"v5": "v5_pool_3"}, "pool_4": {"v5": "v5_pool_4"}, "pool_5": {"v5": "v5_pool_5"},
    "pool_6": {"v5": "v5_pool_6"}, "pool_7": {"v5": "v5_pool_7"},
}


def key(pool, indices):
    return f"{pool}|{','.join(map(str, sorted(indices)))}"


def main():
    index = {}  # key(pool,indices) -> {source, status_by_fault, detected}

    # 1. Phase 2's fresh replays + its reused-from-phase4/5 entries (data/replays/*.json)
    if P2_REPLAYS.exists():
        for f in P2_REPLAYS.glob("*.json"):
            if f.name == "run.log":
                continue
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            pool_key = d.get("pool_key")
            indices = d.get("indices")
            if pool_key and indices is not None:
                index[key(pool_key, indices)] = {"source": f"phase2/{f.name}", "status_by_fault": d.get("status_by_fault"), "detected": d.get("detected")}

    # 2. Phase 4/5 pool_N_eval_{A,B,C}.json and pool_N_eval_hy3_{A,B,C}.json
    for pools_dir, prefix in ((V4_POOLS, "v4"), (V5_POOLS, "v5")):
        if not pools_dir.exists():
            continue
        for f in pools_dir.glob("pool_*_eval_*.json"):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            indices = d.get("indices")
            if indices is None:
                continue
            # derive pool_key from filename: pool_0_eval_A.json -> pool_0
            stem = f.stem  # pool_0_eval_A / pool_0_eval_hy3_A
            pool_num_part = stem.split("_eval_")[0]  # pool_0
            pool_key = POOL_KEY_FOR_V4_V5_FILE.get(pool_num_part, {}).get(prefix)
            if pool_key is None:
                continue
            k = key(pool_key, indices)
            if k not in index:  # don't overwrite phase2's (identical anyway, but phase2 is newest/most complete status vocab)
                index[k] = {"source": f"{prefix}/{f.name}", "status_by_fault": d.get("status_by_fault"), "detected": d.get("detected")}

    (HERE.parent / "data" / "global_reuse_index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(f"global reuse index: {len(index)} unique (pool,ensemble) results")

    # 3. Check Phase 3's selection matrix against this index.
    summary = json.loads((HERE.parent / "data" / "selection_matrix_summary.json").read_text(encoding="utf-8"))
    checked = []
    need_replay = []
    for row in summary:
        k = key(row["pool"], row["indices"])
        if k in index:
            row2 = dict(row)
            row2["reuse_source"] = index[k]["source"]
            row2["status_by_fault"] = index[k]["status_by_fault"]
            row2["detected"] = index[k]["detected"]
            checked.append(row2)
        else:
            need_replay.append(row)
    (HERE.parent / "data" / "selection_matrix_with_reuse.json").write_text(json.dumps(checked, indent=2), encoding="utf-8")
    (HERE.parent / "data" / "need_new_replay.json").write_text(json.dumps(need_replay, indent=2), encoding="utf-8")
    print(f"reused: {len(checked)} / {len(summary)}; need NEW replay: {len(need_replay)}")
    # dedup the need_replay list by (pool,indices) since hy2/hy3 or A/B/C can coincide
    uniq = {}
    for row in need_replay:
        k = key(row["pool"], row["indices"])
        uniq.setdefault(k, []).append(f"{row['function']}-{row['approach']}")
    print(f"unique NEW (pool,ensemble) pairs actually needing replay: {len(uniq)}")
    for k, users in uniq.items():
        print(f"  {k}  <- used by {users}")


if __name__ == "__main__":
    main()
