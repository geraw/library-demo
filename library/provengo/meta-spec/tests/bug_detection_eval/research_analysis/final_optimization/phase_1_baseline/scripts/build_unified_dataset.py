#!/usr/bin/env python
"""Builds UNIFIED_EXPERIMENTAL_DATASET.csv from the real Phase 4 (v4) and Phase 5 (v5) raw
per-pool/per-approach select+eval JSON files. Read-only: opens existing data, writes only the
new CSV under phase_1_baseline/data/. No SUT replay, no new experiments.
"""
import csv
import json
import sys
from pathlib import Path

EVAL_ROOT = Path(__file__).resolve().parents[4]  # .../bug_detection_eval
OUT = Path(__file__).resolve().parents[1] / "data" / "unified_experimental_dataset.csv"

FIELDS = [
    "experiment_id", "phase", "dataset_type", "pool_id", "ranking_function", "feature_config",
    "ensemble_size", "tie_breaking_policy", "selected_trace_indices", "rank_score",
    "num_exact_ties", "fault_inventory_size", "detected_faults", "applicable_faults",
    "distinct_faults_detected", "elapsed_s", "source_file",
]


def rows_from_v4():
    base = EVAL_ROOT / "research_analysis" / "ranking_framework_v4" / "data" / "pools_v4"
    rows = []
    for approach in ("A", "B", "C"):
        for pool_idx in range(3):
            eval_f = base / f"pool_{pool_idx}_eval_{approach}.json"
            if not eval_f.exists():
                continue
            d = json.loads(eval_f.read_text())
            rows.append({
                "experiment_id": f"phase4_pool{pool_idx}_{approach}",
                "phase": "4",
                "dataset_type": "development",  # Phase 4's own 3 pools, per Phase 5's framing
                "pool_id": f"pool_{pool_idx}",
                "ranking_function": "mink5RankingFunction",
                "feature_config": approach,
                "ensemble_size": 5,
                "tie_breaking_policy": "deterministic_lex_min",
                "selected_trace_indices": json.dumps(d.get("indices")),
                "rank_score": d.get("rank_score"),
                "num_exact_ties": d.get("num_exact_ties"),
                "fault_inventory_size": 10,
                "detected_faults": ";".join(d.get("detected", [])),
                "applicable_faults": ";".join(d.get("applicable_evaluated", [])),
                "distinct_faults_detected": len(d.get("detected", [])),
                "elapsed_s": d.get("elapsed_s"),
                "source_file": str(eval_f.relative_to(EVAL_ROOT)),
            })
    return rows


def rows_from_v5():
    base = EVAL_ROOT / "research_analysis" / "ranking_framework_v5" / "data" / "pools_v5"
    rows = []
    if not base.exists():
        return rows
    for f in sorted(base.glob("*_eval_*.json")):
        d = json.loads(f.read_text())
        name = f.stem  # e.g. pool_0_eval_A or pool_0_eval_hy3_A
        parts = name.split("_eval_")
        pool_id = parts[0]
        rest = parts[1]
        is_hy3 = rest.startswith("hy3")
        approach = rest.split("_")[-1]
        ranking_fn = "hy3ProfileALogRankingFunction" if is_hy3 else "mink5RankingFunction"
        rows.append({
            "experiment_id": f"phase5_{pool_id}_{approach}_{'hy3' if is_hy3 else 'mink5'}",
            "phase": "5",
            "dataset_type": "independent_exploratory_subset" if is_hy3 else "independent",
            "pool_id": pool_id,
            "ranking_function": ranking_fn,
            "feature_config": approach,
            "ensemble_size": 5,
            "tie_breaking_policy": "deterministic_lex_min",
            "selected_trace_indices": json.dumps(d.get("indices")),
            "rank_score": d.get("rank_score"),
            "num_exact_ties": d.get("num_exact_ties"),
            "fault_inventory_size": 10,
            "detected_faults": ";".join(d.get("detected", [])),
            "applicable_faults": ";".join(d.get("applicable_evaluated", [])),
            "distinct_faults_detected": len(d.get("detected", [])),
            "elapsed_s": d.get("elapsed_s"),
            "source_file": str(f.relative_to(EVAL_ROOT)),
        })
    return rows


def main():
    rows = rows_from_v4() + rows_from_v5()
    if not rows:
        print("ERROR: no rows extracted - check paths", file=sys.stderr)
        sys.exit(1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
