"""Phase 6: consolidates every (pool, ensemble-indices)->status_by_fault result already computed
by Phase 2, Phase 4 and Phase 5 of this campaign into one lookup, so Phase 6 never re-replays an
ensemble selection that was already evaluated under the identical frozen pipeline. Read-only over
prior phases' data; writes only into phase_6's own data/ directory.
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]  # final_optimization


def key(pool, indices):
    return f"{pool}|{json.dumps(sorted(indices))}"


def main():
    cache = {}
    provenance = {}

    def add(pool, indices, status_by_fault, source):
        k = key(pool, indices)
        if k in cache:
            return
        cache[k] = status_by_fault
        provenance[k] = source

    # Phase 2 consolidated_results.json (list of {pool, selected_indices, status_by_fault, ...})
    p2 = FO / "phase_2_ranking_comparison" / "data" / "consolidated_results.json"
    if p2.exists():
        for row in json.loads(p2.read_text(encoding="utf-8")):
            if "selected_indices" in row and "status_by_fault" in row:
                add(row["pool"], row["selected_indices"], row["status_by_fault"], "phase2_consolidated")

    # Phase 5 replay_cache_from_phase2.json (dict "pool|[i,..]" -> status_by_fault)
    p5cache = FO / "phase_5_state_ablation" / "data" / "replay_cache_from_phase2.json"
    if p5cache.exists():
        for k, v in json.loads(p5cache.read_text(encoding="utf-8")).items():
            pool, idxs = k.split("|", 1)
            add(pool, json.loads(idxs), v, "phase5_cache_from_phase2")

    # Phase 5 full_five_baseline.json (dict pool -> {indices, status_by_fault})
    p5full = FO / "phase_5_state_ablation" / "data" / "full_five_baseline.json"
    if p5full.exists():
        for pool, v in json.loads(p5full.read_text(encoding="utf-8")).items():
            add(pool, v["indices"], v["status_by_fault"], "phase5_full_five_baseline")

    # Phase 5 loo_resolved.json (dict pool -> {...}) -- inspect structure defensively
    p5loo = FO / "phase_5_state_ablation" / "data" / "loo_resolved.json"
    if p5loo.exists():
        d = json.loads(p5loo.read_text(encoding="utf-8"))
        for pool, v in d.items():
            if isinstance(v, dict) and "indices" in v and "status_by_fault" in v:
                add(pool, v["indices"], v["status_by_fault"], "phase5_loo_resolved")
            elif isinstance(v, dict):
                for cfgname, cfgv in v.items():
                    if isinstance(cfgv, dict) and "indices" in cfgv and "status_by_fault" in cfgv:
                        add(pool, cfgv["indices"], cfgv["status_by_fault"], "phase5_loo_resolved")

    # Phase 5 new_replays/*.json (individual files with pool_key/indices/status_by_fault)
    p5new = FO / "phase_5_state_ablation" / "data" / "new_replays"
    if p5new.exists():
        for f in p5new.glob("*.json"):
            v = json.loads(f.read_text(encoding="utf-8"))
            pool = v.get("pool_key")
            idxs = v.get("indices")
            sbf = v.get("status_by_fault")
            if pool and idxs and sbf:
                add(pool, idxs, sbf, f"phase5_new_replays/{f.name}")

    # Phase 4 primary_results.json / size3_results.json / ctd_sensitivity_results.json
    for fname, tag in [("primary_results.json", "phase4_primary"),
                        ("size3_results.json", "phase4_size3"),
                        ("ctd_sensitivity_results.json", "phase4_ctd_sensitivity")]:
        fp = FO / "phase_4_final_validation" / "data" / fname
        if fp.exists():
            d = json.loads(fp.read_text(encoding="utf-8"))
            rows = d.get("results", d if isinstance(d, list) else [])
            for row in rows:
                pool = row.get("pool_id") or row.get("pool")
                idxs = row.get("indices")
                sbf = row.get("status_by_fault")
                if pool and idxs and sbf:
                    add(pool, idxs, sbf, tag)

    out = HERE.parent / "data" / "master_replay_cache.json"
    out.write_text(json.dumps({"provenance": provenance, "cache": cache}, indent=2), encoding="utf-8")
    print(f"Master cache: {len(cache)} unique (pool, ensemble) results consolidated -> {out}")
    from collections import Counter
    print(Counter(provenance.values()))


if __name__ == "__main__":
    main()
