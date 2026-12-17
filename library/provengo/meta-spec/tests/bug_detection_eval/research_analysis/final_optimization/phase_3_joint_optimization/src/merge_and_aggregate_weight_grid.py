"""Merges weight_grid_with_reuse.json (146 rows reused from existing cache) with the 4 freshly-
replayed (pool,ensemble) pairs under data/new_replays/, producing the final weight_grid_full.json
and a per-function/per-weight aggregate table. Rows whose new replay hasn't completed yet are kept
as status 'PENDING' rather than silently dropped or guessed."""
from __future__ import annotations
import json
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"


def key(pool, indices):
    return f"{pool}|{','.join(map(str, sorted(indices)))}"


def main():
    reused = json.loads((DATA / "weight_grid_with_reuse.json").read_text(encoding="utf-8"))
    need = json.loads((DATA / "weight_grid_need_replay.json").read_text(encoding="utf-8"))
    new_replays = {}
    new_dir = DATA / "new_replays"
    if new_dir.exists():
        for f in new_dir.glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            new_replays[key(d["pool_key"], d["indices"])] = d

    full = list(reused)
    pending = 0
    for r in need:
        k = key(r["pool"], r["selected_indices"])
        if k in new_replays:
            d = new_replays[k]
            r2 = dict(r)
            r2["reuse_source"] = "phase3_fresh_replay"
            r2["status_by_fault"] = d["status_by_fault"]
            r2["detected"] = d["detected"]
            full.append(r2)
        else:
            r2 = dict(r)
            r2["status_by_fault"] = "PENDING"
            r2["detected"] = None
            full.append(r2)
            pending += 1

    (DATA / "weight_grid_full.json").write_text(json.dumps(full, indent=2), encoding="utf-8")
    print(f"total rows {len(full)}, pending {pending}")

    # Aggregate: function -> weight -> mean detected (over rows with real data)
    table = defaultdict(lambda: defaultdict(list))
    for r in full:
        if r["detected"] is None:
            continue
        table[r["function"]][r["state_weight_pct"]].append(len(r["detected"]))

    agg = {}
    for fn, by_w in table.items():
        agg[fn] = {}
        for w, vals in sorted(by_w.items(), reverse=True):
            agg[fn][w] = {"n": len(vals), "mean": round(sum(vals) / len(vals), 4), "values": vals}
    (DATA / "weight_grid_aggregate.json").write_text(json.dumps(agg, indent=2), encoding="utf-8")
    for fn, by_w in agg.items():
        print(fn)
        for w, s in by_w.items():
            print(f"  w={w:3d}% state: n={s['n']:2d} mean={s['mean']:.3f}  {s['values']}")


if __name__ == "__main__":
    main()
