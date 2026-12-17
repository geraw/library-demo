"""Phase 6 sections 5-7: joins data/mandatory_plus_H_needed_replays.json's all_distinct_pairs
(one selected ensemble per (config, pool)) with status_by_fault from the master replay cache +
this phase's own data/new_replays/*.json, and produces the full per-config, per-pool real
fault-detection comparison table plus win/tie/loss vs A and vs B -- the actual evidence section 7
uses to pick the development challenger."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE6 = HERE.parent
APPLICABLE_FAULTS = {"B1", "F1", "F2", "F3", "F4", "F5", "F6", "C3", "B2"}  # excludes C1


def load_status(pool, indices, cache, new_replays_dir):
    key = f"{pool}|{json.dumps(sorted(indices))}"
    if key in cache:
        return cache[key], "cache"
    label = f"{pool}_{'_'.join(map(str, sorted(indices)))}"
    p = new_replays_dir / f"{label}.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))["status_by_fault"], "new_replay"
    return None, "MISSING"


def distinct_count(status_by_fault):
    return len(set(f for f, v in status_by_fault.items() if v == "DETECTED") & APPLICABLE_FAULTS)


def detected_set(status_by_fault):
    return sorted(set(f for f, v in status_by_fault.items() if v == "DETECTED") & APPLICABLE_FAULTS)


def main():
    plan = json.loads((PHASE6 / "data" / "mandatory_plus_H_needed_replays.json").read_text(encoding="utf-8"))
    cache = json.loads((PHASE6 / "data" / "master_replay_cache.json").read_text(encoding="utf-8"))["cache"]
    new_replays_dir = PHASE6 / "data" / "new_replays"

    by_config_pool = {}
    missing = []
    for entry in plan["all_distinct_pairs"]:
        cfg, pool, indices = entry["config"], entry["pool"], entry["indices"]
        sbf, source = load_status(pool, indices, cache, new_replays_dir)
        if sbf is None:
            missing.append((cfg, pool, indices))
            continue
        by_config_pool[(cfg, pool)] = {"indices": indices, "status_by_fault": sbf, "source": source,
                                        "distinct": distinct_count(sbf), "detected": detected_set(sbf)}

    configs = list(plan["all_needed_masks"].keys())
    pools = sorted({p for (_, p) in by_config_pool.keys()}, key=lambda s: (s.split("_")[0], int(s.split("_")[-1])))

    print(f"Missing results: {len(missing)} {missing}")
    print(f"\n{'pool':<12}" + "".join(f"{c:>10}" for c in configs))
    for pool in pools:
        row = f"{pool:<12}"
        for c in configs:
            v = by_config_pool.get((c, pool))
            row += f"{(v['distinct'] if v else '?'):>10}"
        print(row)

    means = {}
    for c in configs:
        vals = [by_config_pool[(c, p)]["distinct"] for p in pools if (c, p) in by_config_pool]
        means[c] = sum(vals) / len(vals) if vals else None
    print("\nMeans:", {c: round(m, 3) if m is not None else None for c, m in means.items()})

    def wtl(c1, c2):
        w = t = l = 0
        for p in pools:
            if (c1, p) not in by_config_pool or (c2, p) not in by_config_pool:
                continue
            d1, d2 = by_config_pool[(c1, p)]["distinct"], by_config_pool[(c2, p)]["distinct"]
            if d1 > d2:
                w += 1
            elif d1 < d2:
                l += 1
            else:
                t += 1
        return w, t, l

    print("\nWin/Tie/Loss vs A:")
    for c in configs:
        if c == "A":
            continue
        print(f"  {c} vs A: {wtl(c, 'A')}")
    print("\nWin/Tie/Loss vs B:")
    for c in configs:
        if c == "B":
            continue
        print(f"  {c} vs B: {wtl(c, 'B')}")

    out = {
        "configs": configs, "pools": pools,
        "by_config_pool": {f"{c}|{p}": v for (c, p), v in by_config_pool.items()},
        "means": means,
        "missing": missing,
    }
    (PHASE6 / "data" / "mandatory_results_summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\nWritten: data/mandatory_results_summary.json")


if __name__ == "__main__":
    main()
