"""Phase 3 Experiments B (CTD contribution: State-Only / State+CTD / CTD-Only) and D (weight grid).

Both reuse the EXACT same state_term/ctd_term decomposition as select_ensemble_hy2.py /
select_ensemble_hy3.py (imported, not reimplemented), varying only the combination weight. Feature
set is held fixed at Approach A (5 original features) throughout, per the brief's instruction to
isolate the CTD axis from the feature-set axis (Experiment A already covers the feature-set axis).

Weight grid: {100,75,60,50,40,25,0} (% state). 100=State-Only, 0=CTD-Only, 50=state+ctd via hy3's
native split, 60=hy2's native split (also the only two "State+CTD" configs with a real production
formula behind them -- intermediate points are honest ablations with no CLI counterpart, labeled
as such).
"""
from __future__ import annotations
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "src"))
import select_ensemble_hy2 as hy2  # noqa: E402
import select_ensemble_hy3 as hy3  # noqa: E402

WEIGHT_GRID = [100, 75, 60, 50, 40, 25, 0]  # % state; rest is % ctd
NATIVE = {"hy2": 60, "hy3": 50}

EXTRACTIONS = {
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


def combos(n, k):
    return list(itertools.combinations(range(n), k))


def select_weighted(extraction, features, state_fn, ctd_fn_module, w_state_pct, size=5):
    n = extraction["poolSize"]
    w = w_state_pct / 100.0
    best_score, best_combo, tied = None, None, []
    for combo in combos(n, size):
        hits = [extraction["perTrace"][i]["stateHits"] for i in combo]
        ctds = [extraction["perTrace"][i]["ctdUnitsHit"] for i in combo]
        state = state_fn(hits, features, ctd_fn_module.EXTENDED_PROFILE_A if ctd_fn_module is hy3 else ctd_fn_module.EXTENDED_PROFILE_B)
        ctd = ctd_fn_module.ctd_term(ctds, extraction["ctdUniverseSize"])
        s = 100.0 * (w * state + (1 - w) * ctd)
        if best_score is None or s > best_score + 1e-12:
            best_score, best_combo, tied = s, combo, [combo]
        elif abs(s - best_score) <= 1e-12:
            tied.append(combo)
    tied.sort()
    chosen = tied[0]
    return {"selected_indices": list(chosen), "score": best_score, "num_exact_ties": len(tied),
            "state_component": state_fn([extraction["perTrace"][i]["stateHits"] for i in chosen], features,
                                         ctd_fn_module.EXTENDED_PROFILE_A if ctd_fn_module is hy3 else ctd_fn_module.EXTENDED_PROFILE_B),
            "ctd_component": ctd_fn_module.ctd_term([extraction["perTrace"][i]["ctdUnitsHit"] for i in chosen], extraction["ctdUniverseSize"])}


def main():
    results = []
    for pool_key, path in EXTRACTIONS.items():
        extraction = json.loads(path.read_text(encoding="utf-8"))
        features = extraction["originalFeatures"]  # Approach A fixed, per brief
        for fn_name, module, state_fn in (("hy2", hy2, hy2.hybrid_state), ("hy3", hy3, hy3.hybrid_state)):
            for w in WEIGHT_GRID:
                r = select_weighted(extraction, features, state_fn, module, w)
                r.update({"pool": pool_key, "function": fn_name, "state_weight_pct": w,
                           "is_native": w == NATIVE[fn_name],
                           "config_label": "State-Only" if w == 100 else ("CTD-Only" if w == 0 else
                                           ("State+CTD (native)" if w == NATIVE[fn_name] else "State+CTD (ablation point)"))})
                results.append(r)
    out = HERE.parent / "data" / "weight_grid_results.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"wrote {out} ({len(results)} rows)")


if __name__ == "__main__":
    main()
