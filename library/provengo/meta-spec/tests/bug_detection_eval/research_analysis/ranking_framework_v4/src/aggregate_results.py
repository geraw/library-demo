"""Phase 4 section 9/10: aggregates the per-pool, per-approach selection + fault-evaluation JSON
files into the paired comparison the brief requires. The POOL is the unit of analysis (3
independent pools here -- see FRESH_CANDIDATE_REPORT note on scope reduction from the suggested
10), not individual ensembles or seeds, since A/B/C share the same pool/size/ranking-formula/
tie-break policy and only the feature set varies within each pool.
"""
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "pools_v4"
APPROACHES = ["A", "B", "C"]
POOLS = [0, 1, 2]
FAULT_INVENTORY = ["B1", "F1", "F6", "F2", "F5", "F3", "F4", "C1", "C3", "B2"]


def load(pool, approach, kind):
    path = DATA / f"pool_{pool}_{kind}_{approach}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    rows = []
    for pool in POOLS:
        for approach in APPROACHES:
            sel = load(pool, approach, "select")
            ev = load(pool, approach, "eval")
            rows.append({
                "pool": pool, "approach": approach,
                "selected_indices": sel["selected_indices"],
                "score": sel["score"], "num_exact_ties": sel["num_exact_ties"],
                "detected": ev["detected"], "num_detected": len(ev["detected"]),
                "applicable_evaluated": ev["applicable_evaluated"],
                "status_by_fault": ev["status_by_fault"],
                "infra_notes": ev["notes"],
            })

    # Discrimination: distinct selected ensembles and tie-frequency per approach, across pools.
    discrimination = {}
    for approach in APPROACHES:
        approach_rows = [r for r in rows if r["approach"] == approach]
        discrimination[approach] = {
            "distinct_selections_across_pools": len({tuple(r["selected_indices"]) for r in approach_rows}),
            "mean_exact_ties": statistics.mean(r["num_exact_ties"] for r in approach_rows),
            "scores": [r["score"] for r in approach_rows],
        }

    # A vs C selection identity per pool -- does adding the new features change the optimum at all?
    ac_identical = {p: load(p, "A", "select")["selected_indices"] == load(p, "C", "select")["selected_indices"] for p in POOLS}

    # Paired fault-detection comparison (primary metric: distinct DETECTED faults per ensemble).
    paired = {p: {a: next(r["num_detected"] for r in rows if r["pool"] == p and r["approach"] == a) for a in APPROACHES} for p in POOLS}
    paired_diff_B_minus_A = [paired[p]["B"] - paired[p]["A"] for p in POOLS]
    paired_diff_C_minus_A = [paired[p]["C"] - paired[p]["A"] for p in POOLS]

    # Per-fault detection matrix, with the full status vocabulary preserved (never collapsed).
    per_fault_matrix = {}
    for fault in FAULT_INVENTORY:
        per_fault_matrix[fault] = {f"pool{p}_{a}": next(r["status_by_fault"][fault] for r in rows if r["pool"] == p and r["approach"] == a)
                                    for p in POOLS for a in APPROACHES}

    out = {
        "rows": rows,
        "discrimination": discrimination,
        "approach_A_C_selection_identical_per_pool": ac_identical,
        "paired_num_detected": paired,
        "paired_diff_B_minus_A": paired_diff_B_minus_A,
        "paired_diff_C_minus_A": paired_diff_C_minus_A,
        "per_fault_status_matrix": per_fault_matrix,
        "n_pools": len(POOLS),
        "note_on_sample_size": "n=3 independent pools; any difference reported here is PRELIMINARY, not statistically confirmed -- see STATISTICAL_ANALYSIS.md.",
    }
    out_path = HERE.parent / "data" / "aggregate_results.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("wrote", out_path)
    print("paired_num_detected:", paired)
    print("paired_diff_B_minus_A:", paired_diff_B_minus_A)
    print("paired_diff_C_minus_A:", paired_diff_C_minus_A)
    print("A==C selection per pool:", ac_identical)
    print("discrimination:", json.dumps(discrimination, indent=2))


if __name__ == "__main__":
    main()
