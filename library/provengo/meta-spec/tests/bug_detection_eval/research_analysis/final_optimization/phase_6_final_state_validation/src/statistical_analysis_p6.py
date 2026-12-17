"""Phase 6 section 10/STATISTICAL_ANALYSIS.md: paired comparison of the frozen challenger vs.
Config A (original five) across the 15 fresh independent pools, same convention as Phase 4's
statistical_analysis.py (Wilcoxon signed-rank on paired differences, sign-test fallback)."""
from __future__ import annotations
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE6 = HERE.parent
APPLICABLE_FAULTS = {"B1", "F1", "F2", "F3", "F4", "F5", "F6", "C3", "B2"}


def distinct_count(sbf):
    return len(set(f for f, v in sbf.items() if v == "DETECTED") & APPLICABLE_FAULTS)


def wilcoxon_or_sign(diffs):
    nz = [d for d in diffs if d != 0]
    n = len(nz)
    if n == 0:
        return {"test": "none (all differences zero)", "n_nonzero": 0, "p_value": 1.0}
    try:
        from scipy.stats import wilcoxon
        stat, p = wilcoxon(nz)
        return {"test": "wilcoxon_signed_rank", "n_nonzero": n, "statistic": float(stat), "p_value": float(p)}
    except Exception:
        pos = sum(1 for d in nz if d > 0)
        neg = n - pos
        k = min(pos, neg)
        p = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
        return {"test": "sign_test_fallback", "n_nonzero": n, "n_pos": pos, "n_neg": neg, "p_value": min(1.0, 2 * p)}


def main():
    raw = json.loads((PHASE6 / "data" / "independent_validation_raw.json").read_text(encoding="utf-8"))
    frozen = json.loads((PHASE6 / "data" / "frozen_config_p6.json").read_text(encoding="utf-8"))
    margin = frozen["non_inferiority_margin"]["value"]

    pools = sorted(raw["results"].keys(), key=lambda s: int(s.split("_")[-1]))
    a_counts, c_counts = {}, {}
    a_detected, c_detected = {}, {}
    for p in pools:
        pair = raw["results"][p]
        a_counts[p] = distinct_count(pair["A"]["status_by_fault"])
        c_counts[p] = distinct_count(pair["challenger"]["status_by_fault"])
        a_detected[p] = sorted(set(f for f, v in pair["A"]["status_by_fault"].items() if v == "DETECTED") & APPLICABLE_FAULTS)
        c_detected[p] = sorted(set(f for f, v in pair["challenger"]["status_by_fault"].items() if v == "DETECTED") & APPLICABLE_FAULTS)

    diffs = [c_counts[p] - a_counts[p] for p in pools]
    wins = sum(1 for d in diffs if d > 0)
    ties = sum(1 for d in diffs if d == 0)
    losses = sum(1 for d in diffs if d < 0)
    mean_diff = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((d - mean_diff) ** 2 for d in diffs) / (len(diffs) - 1)) if len(diffs) > 1 else 0.0
    test = wilcoxon_or_sign(diffs)

    mean_a = sum(a_counts.values()) / len(pools)
    mean_c = sum(c_counts.values()) / len(pools)

    # Non-inferiority check: one-sided, is mean_diff's lower bound above -margin?
    # Using a simple normal approximation CI on the mean difference (n=15) since this is a
    # pre-registered, documented check, not a formal replacement for the paired test above.
    se = sd / math.sqrt(len(pools)) if len(pools) > 1 else 0.0
    ci_lower_95 = mean_diff - 1.645 * se  # one-sided 95% lower bound
    non_inferior = ci_lower_95 >= -margin

    summary = {
        "n_pools": len(pools), "applicable_fault_set": sorted(APPLICABLE_FAULTS),
        "mean_A": mean_a, "mean_challenger": mean_c,
        "per_pool_counts": {"A": a_counts, "challenger": c_counts},
        "per_pool_detected": {"A": a_detected, "challenger": c_detected},
        "wins_challenger_over_A": wins, "ties": ties, "losses_challenger_under_A": losses,
        "mean_diff": mean_diff, "sd_diff": sd, "statistical_test": test,
        "non_inferiority_margin": margin,
        "one_sided_95_lower_bound_on_mean_diff": ci_lower_95,
        "non_inferiority_established": non_inferior,
    }
    (PHASE6 / "data" / "statistical_analysis_p6.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
