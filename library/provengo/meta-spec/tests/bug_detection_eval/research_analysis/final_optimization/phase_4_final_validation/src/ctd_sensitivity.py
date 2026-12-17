"""Phase 4 section 6: narrow, explicitly-secondary CTD-weight sensitivity check. Winner
(hy3ProfileALog) only, Approach A only, on the predefined subset (pools 0-4), at state weight in
{25%, 100%} (50%/native is already covered by the primary comparison -- reused, not rerun).
Reuses select_ensemble_hy3.py's hybrid_state/ctd_term/EXTENDED_PROFILE_A unmodified.
"""
from __future__ import annotations
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
sys.path.insert(0, str(EVAL_DIR / "research_analysis/ranking_framework_v5/src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis/ranking_framework_v4/src"))
import select_ensemble_hy3 as hy3  # noqa: E402
from evaluate_selected_ensemble import evaluate_ensemble_full  # noqa: E402

PHASE4 = HERE.parent
POOLS_DIR = PHASE4 / "data" / "pools_p4"
EXTRACT_DIR = PHASE4 / "data" / "extractions"
OUT_PATH = PHASE4 / "data" / "ctd_sensitivity_results.json"
SUBSET = [0, 1, 2, 3, 4]
WEIGHTS_PCT = [25, 100]  # 50 (native) already in primary_results.json
SIZE = 5


def select_weighted(extraction, w_state_pct, size=5):
    n = extraction["poolSize"]
    features = extraction["originalFeatures"]
    w = w_state_pct / 100.0
    best_score, best_combo, tied = None, None, []
    for combo in itertools.combinations(range(n), size):
        hits = [extraction["perTrace"][i]["stateHits"] for i in combo]
        ctds = [extraction["perTrace"][i]["ctdUnitsHit"] for i in combo]
        state = hy3.hybrid_state(hits, features, hy3.EXTENDED_PROFILE_A)
        ctd = hy3.ctd_term(ctds, extraction["ctdUniverseSize"])
        s = 100.0 * (w * state + (1 - w) * ctd)
        if best_score is None or s > best_score + 1e-12:
            best_score, best_combo, tied = s, combo, [combo]
        elif abs(s - best_score) <= 1e-12:
            tied.append(combo)
    tied.sort()
    chosen = tied[0]
    return {"selected_indices": list(chosen), "score": best_score, "num_exact_ties": len(tied)}


def main():
    results = []
    for i in SUBSET:
        pool_id = f"p4_pool_{i}"
        extraction_path = EXTRACT_DIR / f"pool_{i}_extraction.json"
        extraction = json.loads(extraction_path.read_text(encoding="utf-8"))
        pool = json.loads((POOLS_DIR / f"pool_{i}.json").read_text(encoding="utf-8"))
        for w in WEIGHTS_PCT:
            sel = select_weighted(extraction, w, SIZE)
            result = evaluate_ensemble_full(pool, sel["selected_indices"], label=f"{pool_id}_ctd{w}")
            results.append({
                "pool_id": pool_id, "state_weight_pct": w, "indices": sel["selected_indices"],
                "score": sel["score"], "num_exact_ties": sel["num_exact_ties"],
                "detected": result["detected"], "status_by_fault": result["status_by_fault"],
            })
            print(f"[{pool_id}] weight={w}%: indices={sel['selected_indices']} detected={result['detected']}")
    OUT_PATH.write_text(json.dumps({"subset_pools": SUBSET, "weights_tested_pct": WEIGHTS_PCT, "results": results}, indent=2), encoding="utf-8")
    print(f"\nWrote {OUT_PATH}")


if __name__ == "__main__":
    main()
