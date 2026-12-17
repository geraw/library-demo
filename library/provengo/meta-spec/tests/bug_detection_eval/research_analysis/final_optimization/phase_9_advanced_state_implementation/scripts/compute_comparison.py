"""Phase 9: assembles the final A/B(x5)/C/D fault-detection comparison from the master cache
(Phase 2/4/5/6, 14 of 21 pairs) plus this phase's own new replays (7 pairs), using the frozen
9-fault primary metric (excludes C1, which every prior phase has found NOT_APPLICABLE on every
ensemble examined -- same convention Phase 4/6 used, re-verified fresh below before being relied
upon)."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
P9 = HERE.parent
FO = P9.parent

PRIMARY_FAULTS = ["B1", "F1", "F6", "F2", "F5", "F3", "F4", "C3", "B2"]  # excludes C1
ALL_FAULTS = PRIMARY_FAULTS + ["C1"]


def py_key(pool, indices):
    return f"{pool}|[{', '.join(str(i) for i in sorted(indices))}]"


def load_master_cache():
    p = FO / "phase_6_final_state_validation" / "data" / "master_replay_cache.json"
    return json.loads(p.read_text(encoding="utf-8"))["cache"]


def load_new_replays():
    out = {}
    d = P9 / "data" / "new_replays"
    for f in d.glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        out[py_key(r["pool_key"], r["indices"])] = r["status_by_fault"]
    return out


def main():
    sel = json.loads((P9 / "data" / "subset_select_9_results.json").read_text(encoding="utf-8"))
    master = load_master_cache()
    new = load_new_replays()

    # C1 re-verification across every status we touch this phase
    c1_statuses = set()

    rows = []
    for pool, cfgs in sel["results"].items():
        for cfg, r in cfgs.items():
            k = py_key(pool, r["selected_indices"])
            status = master.get(k) or new.get(k)
            source = "master_cache" if k in master else ("new_replay" if k in new else "MISSING")
            if status is None:
                rows.append({"pool": pool, "config": cfg, "indices": r["selected_indices"], "source": "MISSING", "status_by_fault": None})
                continue
            c1_statuses.add(status.get("C1"))
            detected_primary = sorted(f for f in PRIMARY_FAULTS if status.get(f) == "DETECTED")
            applicable_primary = sorted(f for f in PRIMARY_FAULTS if status.get(f) in ("DETECTED", "NOT_DETECTED"))
            rows.append({
                "pool": pool, "config": cfg, "indices": r["selected_indices"], "source": source,
                "status_by_fault": status, "detected_primary": detected_primary,
                "n_detected_primary": len(detected_primary), "applicable_primary": applicable_primary,
            })

    missing = [r for r in rows if r["source"] == "MISSING"]
    out = {
        "primary_faults": PRIMARY_FAULTS,
        "c1_statuses_observed_this_phase": sorted(str(s) for s in c1_statuses),
        "c1_all_not_applicable": c1_statuses == {"NOT_APPLICABLE"},
        "missing_count": len(missing),
        "missing": missing,
        "rows": rows,
    }
    (P9 / "data" / "comparison_result.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # console summary: mean n_detected_primary per config, win/tie/loss vs A per pool
    configs = sel["configs"]
    by_pool_cfg = {}
    for r in rows:
        if r["source"] == "MISSING":
            continue
        by_pool_cfg.setdefault(r["pool"], {})[r["config"]] = r["n_detected_primary"]

    print("C1 statuses observed:", sorted(str(s) for s in c1_statuses), "(all NOT_APPLICABLE:", c1_statuses == {"NOT_APPLICABLE"}, ")")
    print(f"missing results: {len(missing)}")
    print()
    for cfg in configs:
        if cfg == "A":
            continue
        wins = ties = losses = 0
        vals = []
        for pool, d in by_pool_cfg.items():
            a = d.get("A")
            c = d.get(cfg)
            if a is None or c is None:
                continue
            vals.append(c)
            if c > a:
                wins += 1
            elif c < a:
                losses += 1
            else:
                ties += 1
        mean_a = sum(d.get("A", 0) for d in by_pool_cfg.values() if "A" in d) / max(1, len([d for d in by_pool_cfg.values() if "A" in d]))
        mean_c = sum(vals) / max(1, len(vals))
        print(f"{cfg}: {wins}W/{ties}T/{losses}L vs A (n={wins+ties+losses})  mean={mean_c:.3f} (A mean={mean_a:.3f})")


if __name__ == "__main__":
    main()
