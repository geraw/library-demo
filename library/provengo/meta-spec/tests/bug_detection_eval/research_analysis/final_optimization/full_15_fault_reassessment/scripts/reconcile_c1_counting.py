"""Stage 3, Task 2: C1 counting reconciliation.

Does NOT modify any Phase 6 file (preserves historical results exactly as-is). Reads Phase 6's
own raw per-cell data (`phase_6_final_state_validation/data/mandatory_results_summary_v2.json`),
confirms C1's status IS recorded in every cell (it is -- 110/110), and recomputes the primary
"distinct faults detected" metric with a CORRECTED 10-fault APPLICABLE_FAULTS set (the original
9-fault set used by `compute_mandatory_results_v2.py`/`statistical_analysis_p6.py`, plus C1),
reporting both numbers side by side so Phase 6's original numbers remain traceable and nothing
is silently overwritten.
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
P6_DATA = HERE.parents[1] / "phase_6_final_state_validation" / "data" / "mandatory_results_summary_v2.json"

ORIGINAL_APPLICABLE_FAULTS = {"B1", "F1", "F2", "F3", "F4", "F5", "F6", "C3", "B2"}  # Phase 6's own, excludes C1
CORRECTED_APPLICABLE_FAULTS = ORIGINAL_APPLICABLE_FAULTS | {"C1"}


def count(status_by_fault, fault_set):
    return len(set(f for f, v in status_by_fault.items() if v == "DETECTED") & fault_set)


def main():
    d = json.loads(P6_DATA.read_text(encoding="utf-8"))
    by_config_pool = d["by_config_pool"]
    configs, pools = d["configs"], d["pools"]

    c1_present = sum(1 for v in by_config_pool.values() if "C1" in v.get("status_by_fault", {}))
    c1_detected_cells = [k for k, v in by_config_pool.items() if v.get("status_by_fault", {}).get("C1") == "DETECTED"]

    original_means, corrected_means, deltas = {}, {}, {}
    per_cell_deltas = []
    for cfg in configs:
        orig_counts = [count(by_config_pool[f"{cfg}|{p}"]["status_by_fault"], ORIGINAL_APPLICABLE_FAULTS) for p in pools]
        corr_counts = [count(by_config_pool[f"{cfg}|{p}"]["status_by_fault"], CORRECTED_APPLICABLE_FAULTS) for p in pools]
        original_means[cfg] = round(sum(orig_counts) / len(orig_counts), 3)
        corrected_means[cfg] = round(sum(corr_counts) / len(corr_counts), 3)
        deltas[cfg] = round(corrected_means[cfg] - original_means[cfg], 3)
        for p, oc, cc in zip(pools, orig_counts, corr_counts):
            if oc != cc:
                per_cell_deltas.append({"config": cfg, "pool": p, "original_count": oc, "corrected_count": cc})

    out = {
        "source_file": str(P6_DATA),
        "c1_field_present_in_cells": f"{c1_present}/{len(by_config_pool)}",
        "cells_where_c1_detected": c1_detected_cells,
        "num_cells_where_c1_detected": len(c1_detected_cells),
        "original_applicable_faults_9": sorted(ORIGINAL_APPLICABLE_FAULTS),
        "corrected_applicable_faults_10": sorted(CORRECTED_APPLICABLE_FAULTS),
        "original_means_9fault": original_means,
        "corrected_means_10fault": corrected_means,
        "mean_deltas": deltas,
        "per_cell_count_deltas": per_cell_deltas,
        "conclusion": (
            "Including C1 changes the per-cell DETECTED count only in cells listed in "
            "per_cell_count_deltas; it never changes which configuration (A vs B vs others) is "
            "ranked relative to another UNLESS a delta is config-specific and uneven across "
            "configs -- see mean_deltas to check whether Phase 6's original configuration "
            "comparison (A ties B exactly, etc.) still holds once C1 is counted."
        ),
    }
    print(json.dumps({k: v for k, v in out.items() if k != "per_cell_count_deltas"}, indent=2))
    out_path = HERE.parent / "data" / "c1_reconciliation_result.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("wrote", out_path)


if __name__ == "__main__":
    main()
