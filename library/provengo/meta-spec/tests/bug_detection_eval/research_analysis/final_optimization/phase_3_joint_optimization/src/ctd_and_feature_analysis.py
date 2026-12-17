"""Phase 3 Experiment C (CTD unit-level) + feature-level support for Experiment A.

Pure data analysis over the 11 pools' already-extracted perTrace stateHits/ctdUnitsHit
(*_extraction.json, written by Phase 4/5's extract_pool_features.js, which itself calls the real
unmodified ensemble-code.js + the research-owned seven_feature_evaluator.js -- nothing here
reclassifies anything, it only aggregates). No new replay. No SUT contact.
"""
from __future__ import annotations
import json
import math
from pathlib import Path
from itertools import combinations

EVAL_DIR = Path(__file__).resolve().parents[4]  # .../bug_detection_eval
POOLS = {
    "v4_pool_0": EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_0_extraction.json",
    "v4_pool_1": EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_1_extraction.json",
    "v4_pool_2": EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_2_extraction.json",
    "v5_pool_0": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_0_extraction.json",
    "v5_pool_1": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_1_extraction.json",
    "v5_pool_2": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_2_extraction.json",
    "v5_pool_3": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_3_extraction.json",
    "v5_pool_4": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_4_extraction.json",
    "v5_pool_5": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_5_extraction.json",
    "v5_pool_6": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_6_extraction.json",
    "v5_pool_7": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5/pool_7_extraction.json",
}


def load_all():
    data = {}
    for key, path in POOLS.items():
        data[key] = json.loads(path.read_text(encoding="utf-8"))
    return data


def pearson(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return None  # constant series -- correlation undefined, not zero
    return sxy / math.sqrt(sxx * syy)


def main():
    data = load_all()
    all_traces = []  # each: {pool, idx, stateHits(dict), ctdUnitsHit(list)}
    for pool_key, d in data.items():
        for t in d["perTrace"]:
            all_traces.append({"pool": pool_key, "idx": t["traceIndex"], "stateHits": t["stateHits"], "ctd": set(t["ctdUnitsHit"])})
    n_total = len(all_traces)

    # --- CTD unit-level stats (26 units) ---
    sample_universe_size = next(iter(data.values()))["ctdUniverseSize"]
    all_units = set()
    for t in all_traces:
        all_units.update(t["ctd"])
    unit_stats = {}
    for u in sorted(all_units):
        occ = [1 if u in t["ctd"] else 0 for t in all_traces]
        trace_occ = sum(occ)
        pool_occ = len({t["pool"] for t in all_traces if u in t["ctd"]})
        unit_stats[u] = {
            "trace_level_occurrence": trace_occ,
            "trace_level_fraction": round(trace_occ / n_total, 4),
            "pool_level_occurrence": pool_occ,
            "pools_total": len(POOLS),
            "binary_saturated_near_1": trace_occ / n_total > 0.95,
            "binary_saturated_near_0": trace_occ / n_total < 0.05,
        }
    missing_units = sample_universe_size - len(all_units)  # units in the 26-universe never hit at all, anywhere

    # --- CTD unit pairwise correlation (co-occurrence across traces), for redundancy ---
    unit_list = sorted(all_units)
    unit_vectors = {u: [1 if u in t["ctd"] else 0 for t in all_traces] for u in unit_list}
    redundant_pairs = []
    for i in range(len(unit_list)):
        for j in range(i + 1, len(unit_list)):
            u1, u2 = unit_list[i], unit_list[j]
            r = pearson(unit_vectors[u1], unit_vectors[u2])
            if r is not None and r > 0.9:
                redundant_pairs.append({"unit_a": u1, "unit_b": u2, "pearson_r": round(r, 4)})

    # --- Feature-level stats (7 features: 5 original + 2 new) ---
    feature_names = data["v4_pool_0"]["originalFeatures"] + data["v4_pool_0"]["newFeatures"]
    feature_stats = {}
    feature_vectors = {}
    for f in feature_names:
        vec = [1 if t["stateHits"].get(f) else 0 for t in all_traces]
        feature_vectors[f] = vec
        occ = sum(vec)
        pool_occ = len({t["pool"] for t in all_traces if t["stateHits"].get(f)})
        feature_stats[f] = {
            "trace_level_occurrence": occ,
            "trace_level_fraction": round(occ / n_total, 4),
            "pool_level_occurrence": pool_occ,
            "pools_total": len(POOLS),
            "binary_saturated_near_1": occ / n_total > 0.95,
            "binary_saturated_near_0": occ / n_total < 0.05,
            "is_original": f in data["v4_pool_0"]["originalFeatures"],
        }

    # --- Feature-feature correlation matrix (redundancy among the 7) ---
    feature_corr = {}
    for i in range(len(feature_names)):
        for j in range(i + 1, len(feature_names)):
            f1, f2 = feature_names[i], feature_names[j]
            r = pearson(feature_vectors[f1], feature_vectors[f2])
            feature_corr[f"{f1}|{f2}"] = None if r is None else round(r, 4)

    # --- Feature vs CTD-union correlation (does CTD add info beyond state, at the trace level) ---
    ctd_count_vec = [len(t["ctd"]) for t in all_traces]
    feature_vs_ctd_count_corr = {}
    for f in feature_names:
        r = pearson(feature_vectors[f], ctd_count_vec)
        feature_vs_ctd_count_corr[f] = None if r is None else round(r, 4)

    out = {
        "n_pools": len(POOLS),
        "n_traces_total": n_total,
        "ctd_universe_size": sample_universe_size,
        "ctd_units_ever_hit": len(all_units),
        "ctd_units_never_hit_anywhere": missing_units,
        "ctd_unit_stats": unit_stats,
        "ctd_redundant_pairs_pearson_gt_0.9": redundant_pairs,
        "feature_stats": feature_stats,
        "feature_pairwise_correlation": feature_corr,
        "feature_vs_ctd_unit_count_correlation": feature_vs_ctd_count_corr,
    }
    out_path = Path(__file__).resolve().parent.parent / "data" / "ctd_feature_analysis.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"wrote {out_path}")
    print(f"CTD units ever hit: {len(all_units)}/{sample_universe_size}; never hit: {missing_units}")
    print(f"Redundant CTD pairs (r>0.9): {len(redundant_pairs)}")
    for f, s in feature_stats.items():
        print(f"  {f}: frac={s['trace_level_fraction']}, sat1={s['binary_saturated_near_1']}, sat0={s['binary_saturated_near_0']}")


if __name__ == "__main__":
    main()
