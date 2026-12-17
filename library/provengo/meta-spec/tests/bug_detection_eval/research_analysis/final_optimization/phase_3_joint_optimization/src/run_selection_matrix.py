"""Phase 3 Experiment A: runs select_ensemble_hy2 / select_ensemble_hy3 for configs A/B/C across
all 11 pools (reusing each pool's *_extraction.json -- no new feature extraction, no SUT contact).
Skips hy3 pools already computed by Phase 5 (v5_pool_0/1/2) by copying their existing results
rather than recomputing (same math, would just waste time)."""
from __future__ import annotations
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v5" / "src"))
import select_ensemble_hy2 as hy2  # noqa: E402
import select_ensemble_hy3 as hy3  # noqa: E402 (reused unmodified from Phase 5)
OUT_DIR = HERE.parent / "data" / "selections"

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

# Pools Phase 5 already computed hy3 A/B/C for (select+eval, real replay) -- reuse, don't recompute.
PHASE5_HY3_DONE = {"v5_pool_0", "v5_pool_1", "v5_pool_2"}
PHASE5_HY3_SRC = {
    "v5_pool_0": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5",
    "v5_pool_1": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5",
    "v5_pool_2": EVAL_DIR / "research_analysis/ranking_framework_v5/data/pools_v5",
}
POOL_NUM = {"v5_pool_0": "0", "v5_pool_1": "1", "v5_pool_2": "2"}


def main():
    summary = []
    for pool_key, extraction_path in EXTRACTIONS.items():
        extraction = json.loads(extraction_path.read_text(encoding="utf-8"))
        out_dir = OUT_DIR / pool_key
        out_dir.mkdir(parents=True, exist_ok=True)
        for cfg in ("A", "B", "C"):
            # hy2: always compute fresh (nobody has done this before).
            hy2_out = out_dir / f"select_hy2_{cfg}.json"
            r2 = hy2.select(extraction, {"A": extraction["originalFeatures"], "B": extraction["newFeatures"],
                                          "C": extraction["originalFeatures"] + extraction["newFeatures"]}[cfg], size=5)
            r2.update({"approach": cfg, "pool_key": pool_key, "function": "hy2ProfileBLinearRankingFunction"})
            hy2_out.write_text(json.dumps(r2, indent=2), encoding="utf-8")
            summary.append({"pool": pool_key, "function": "hy2", "approach": cfg,
                             "indices": r2["selected_indices"], "score": r2["score"], "ties": r2["num_exact_ties"]})

            # hy3: reuse Phase 5's result if this pool was already done.
            hy3_out = out_dir / f"select_hy3_{cfg}.json"
            if pool_key in PHASE5_HY3_DONE:
                src = PHASE5_HY3_SRC[pool_key] / f"pool_{POOL_NUM[pool_key]}_select_hy3_{cfg}.json"
                shutil.copy(src, hy3_out)
                r3 = json.loads(hy3_out.read_text(encoding="utf-8"))
                r3["_source"] = "reused_from_phase5_unmodified"
            else:
                r3 = hy3.select(extraction, {"A": extraction["originalFeatures"], "B": extraction["newFeatures"],
                                              "C": extraction["originalFeatures"] + extraction["newFeatures"]}[cfg], size=5)
                r3.update({"approach": cfg, "pool_key": pool_key, "function": "hy3ProfileALogRankingFunction"})
                hy3_out.write_text(json.dumps(r3, indent=2), encoding="utf-8")
            summary.append({"pool": pool_key, "function": "hy3", "approach": cfg,
                             "indices": r3["selected_indices"], "score": r3["score"], "ties": r3["num_exact_ties"],
                             "reused": pool_key in PHASE5_HY3_DONE})
        print(f"done {pool_key}")

    (HERE.parent / "data" / "selection_matrix_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"wrote selection_matrix_summary.json ({len(summary)} rows)")


if __name__ == "__main__":
    main()
