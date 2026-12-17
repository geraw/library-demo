"""Phase 4 statistical analysis: paired comparisons across the 10 fresh pools (the experimental
unit), primary metric = count of distinct faults in the 9-fault applicable set (excludes C1).
Uses scipy if available; falls back to a manual sign test if not.
"""
from __future__ import annotations
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE4 = HERE.parent
APPLICABLE_FAULTS = {"B1", "F1", "F2", "F3", "F4", "F5", "F6", "C3", "B2"}


def distinct_applicable_count(detected: list[str]) -> int:
    return len(set(detected) & APPLICABLE_FAULTS)


def wilcoxon_or_sign(diffs: list[float]) -> dict:
    nz = [d for d in diffs if d != 0]
    n = len(nz)
    if n == 0:
        return {"test": "none (all differences zero)", "n_nonzero": 0, "p_value": 1.0, "statistic": None}
    try:
        from scipy.stats import wilcoxon
        stat, p = wilcoxon(nz)
        return {"test": "wilcoxon_signed_rank", "n_nonzero": n, "statistic": float(stat), "p_value": float(p)}
    except Exception:
        pos = sum(1 for d in nz if d > 0)
        neg = n - pos
        k = min(pos, neg)
        p = 0.0
        for i in range(k + 1):
            p += math.comb(n, i) / (2 ** n)
        p = min(1.0, 2 * p)
        return {"test": "sign_test_fallback", "n_nonzero": n, "n_pos": pos, "n_neg": neg, "p_value": p}


def paired_summary(a_vals: dict, b_vals: dict, pools: list[str]) -> dict:
    diffs = [a_vals[p] - b_vals[p] for p in pools]
    wins = sum(1 for d in diffs if d > 0)
    ties = sum(1 for d in diffs if d == 0)
    losses = sum(1 for d in diffs if d < 0)
    mean_diff = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((d - mean_diff) ** 2 for d in diffs) / (len(diffs) - 1)) if len(diffs) > 1 else 0.0
    test = wilcoxon_or_sign(diffs)
    return {
        "per_pool_diff": dict(zip(pools, diffs)),
        "mean_diff": mean_diff, "sd_diff": sd,
        "wins": wins, "ties": ties, "losses": losses,
        "statistical_test": test,
    }


def main():
    primary = json.loads((PHASE4 / "data" / "primary_results.json").read_text(encoding="utf-8"))
    by_pool_method = {}
    for r in primary["results"]:
        by_pool_method[(r["pool_id"], r["method"])] = r

    pools = sorted({r["pool_id"] for r in primary["results"]}, key=lambda s: int(s.split("_")[-1]))
    methods = ["winner", "runner_up", "production", "random"]
    counts = {m: {} for m in methods}
    detected_sets = {m: {} for m in methods}
    for m in methods:
        for p in pools:
            entry = by_pool_method[(p, m)]
            counts[m][p] = distinct_applicable_count(entry["detected"])
            detected_sets[m][p] = sorted(set(entry["detected"]) & APPLICABLE_FAULTS)

    summary = {
        "n_pools": len(pools),
        "applicable_fault_set": sorted(APPLICABLE_FAULTS),
        "mean_distinct_faults": {m: sum(counts[m].values()) / len(pools) for m in methods},
        "median_distinct_faults": {m: sorted(counts[m].values())[len(pools) // 2] for m in methods},
        "per_pool_counts": counts,
        "per_pool_detected_sets": detected_sets,
        "comparisons": {
            "winner_vs_runner_up": paired_summary(counts["winner"], counts["runner_up"], pools),
            "winner_vs_production": paired_summary(counts["winner"], counts["production"], pools),
            "winner_vs_random": paired_summary(counts["winner"], counts["random"], pools),
        },
    }

    # Per-fault detection rate across all 4 methods x 10 pools = 40 evaluations per fault
    per_fault = {f: {"DETECTED": 0, "NOT_DETECTED": 0, "NOT_APPLICABLE": 0, "NOT_EVALUATED": 0,
                      "REPLAY_ERROR": 0, "ORACLE_ERROR": 0} for f in
                 ["B1", "F1", "F6", "F2", "F5", "F3", "F4", "C1", "C3", "B2"]}
    for r in primary["results"]:
        for f, status in r["status_by_fault"].items():
            per_fault[f][status] += 1
    summary["per_fault_status_counts_all_methods_all_pools"] = per_fault

    # Leave-one-fault-out sensitivity on winner vs runner-up (does removing any single fault flip the result?)
    loo = {}
    for excluded in sorted(APPLICABLE_FAULTS):
        remaining = APPLICABLE_FAULTS - {excluded}
        w = {p: len(set(by_pool_method[(p, "winner")]["detected"]) & remaining) for p in pools}
        r_ = {p: len(set(by_pool_method[(p, "runner_up")]["detected"]) & remaining) for p in pools}
        diffs = [w[p] - r_[p] for p in pools]
        loo[excluded] = {"mean_diff_excluding_this_fault": sum(diffs) / len(diffs),
                          "wins": sum(1 for d in diffs if d > 0), "losses": sum(1 for d in diffs if d < 0)}
    summary["leave_one_fault_out_winner_vs_runner_up"] = loo

    out_path = PHASE4 / "data" / "statistical_analysis.json"
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("per_pool_detected_sets",)}, indent=2))


if __name__ == "__main__":
    main()
