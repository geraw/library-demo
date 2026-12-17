"""Phase 6 sections 5-7, corrected: looks up each (config, pool)'s selected_indices DIRECTLY from
data/all128/<pool>_all128.json (authoritative for every one of the 128 masks), then resolves
status_by_fault by (pool, indices) against the UNION of master_replay_cache.json and this phase's
own data/new_replays/*.json -- never relying on which config name a prior dedup step happened to
tag a shared replay under. This fixes compute_mandatory_results.py's bug where configs whose
selection was fully absorbed into an earlier-processed config (e.g. ALL_SEVEN == A on 11/11 pools,
C == B on 11/11 pools) showed as entirely missing.
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE6 = HERE.parent
APPLICABLE_FAULTS = {"B1", "F1", "F2", "F3", "F4", "F5", "F6", "C3", "B2"}

POOLS = ["v4_pool_0", "v4_pool_1", "v4_pool_2", "v5_pool_0", "v5_pool_1", "v5_pool_2",
         "v5_pool_3", "v5_pool_4", "v5_pool_5", "v5_pool_6", "v5_pool_7"]

CONFIG_MASKS = {"A": 31, "B": 24, "C": 56, "D": 88, "E": 120, "F": 8, "G": 16, "H": 32,
                "EMPTY_CTD_ONLY": 0, "ALL_SEVEN": 127}


def build_result_index():
    cache = json.loads((PHASE6 / "data" / "master_replay_cache.json").read_text(encoding="utf-8"))["cache"]
    idx = dict(cache)
    nr = PHASE6 / "data" / "new_replays"
    for f in nr.glob("*.json"):
        v = json.loads(f.read_text(encoding="utf-8"))
        pool, indices = v.get("pool_key"), v.get("indices")
        if pool and indices:
            idx[f"{pool}|{json.dumps(sorted(indices))}"] = v["status_by_fault"]
    return idx


def distinct_count(sbf):
    return len(set(f for f, v in sbf.items() if v == "DETECTED") & APPLICABLE_FAULTS)


def detected_set(sbf):
    return sorted(set(f for f, v in sbf.items() if v == "DETECTED") & APPLICABLE_FAULTS)


def main():
    idx = build_result_index()
    by_config_pool = {}
    missing = []
    for pool in POOLS:
        all128 = json.loads((PHASE6 / "data" / "all128" / f"{pool}_all128.json").read_text(encoding="utf-8"))
        by_mask = {r["mask"]: r for r in all128["results"]}
        for cfg, mask in CONFIG_MASKS.items():
            indices = sorted(by_mask[mask]["selected_indices"])
            key = f"{pool}|{json.dumps(indices)}"
            sbf = idx.get(key)
            if sbf is None:
                missing.append((cfg, pool, indices))
                continue
            by_config_pool[(cfg, pool)] = {
                "indices": indices, "status_by_fault": sbf,
                "distinct": distinct_count(sbf), "detected": detected_set(sbf),
            }

    configs = list(CONFIG_MASKS.keys())
    print(f"Missing results: {len(missing)}")
    for m in missing:
        print(" ", m)

    print(f"\n{'pool':<12}" + "".join(f"{c:>10}" for c in configs))
    for pool in POOLS:
        row = f"{pool:<12}"
        for c in configs:
            v = by_config_pool.get((c, pool))
            row += f"{(v['distinct'] if v else '?'):>10}"
        print(row)

    means = {}
    for c in configs:
        vals = [by_config_pool[(c, p)]["distinct"] for p in POOLS if (c, p) in by_config_pool]
        means[c] = round(sum(vals) / len(vals), 3) if vals else None
    print("\nMeans (n=pools with data):", means)
    for c in configs:
        n = sum(1 for p in POOLS if (c, p) in by_config_pool)
        print(f"  {c}: n={n}/11")

    def wtl(c1, c2):
        w = t = l = 0
        pools_used = 0
        for p in POOLS:
            if (c1, p) not in by_config_pool or (c2, p) not in by_config_pool:
                continue
            pools_used += 1
            d1, d2 = by_config_pool[(c1, p)]["distinct"], by_config_pool[(c2, p)]["distinct"]
            if d1 > d2:
                w += 1
            elif d1 < d2:
                l += 1
            else:
                t += 1
        return w, t, l, pools_used

    print("\nWin/Tie/Loss vs A (n pools compared):")
    for c in configs:
        if c == "A":
            continue
        print(f"  {c} vs A: {wtl(c, 'A')}")
    print("\nWin/Tie/Loss vs B (n pools compared):")
    for c in configs:
        if c == "B":
            continue
        print(f"  {c} vs B: {wtl(c, 'B')}")

    out = {
        "configs": configs, "pools": POOLS, "config_masks": CONFIG_MASKS,
        "by_config_pool": {f"{c}|{p}": v for (c, p), v in by_config_pool.items()},
        "means": means, "missing": missing,
    }
    (PHASE6 / "data" / "mandatory_results_summary_v2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\nWritten: data/mandatory_results_summary_v2.json")


if __name__ == "__main__":
    main()
