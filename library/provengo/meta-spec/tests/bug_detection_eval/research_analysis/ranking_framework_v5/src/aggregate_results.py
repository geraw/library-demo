"""Phase 5: aggregates all pool_N_eval_{A,B,C}.json (+ hy3_eval_{A,B,C}.json for the subset) into
the paired comparison tables used by PRIMARY_ABC_VALIDATION_RESULTS.md / STATISTICAL_ANALYSIS.md.
Pure aggregation -- no new ranking or replay logic."""
from __future__ import annotations
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data" / "pools_v5"
POOLS = list(range(8))
SECOND_FN_SUBSET = [0, 1, 2]


def load(label):
    p = DATA / f"{label}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def detected_set(ev):
    return set(ev["detected"])


def main():
    out = {"primary_mink5": {}, "secondary_hy3": {}}
    for i in POOLS:
        row = {}
        for cfg in "ABC":
            ev = load(f"pool_{i}_eval_{cfg}")
            row[cfg] = {
                "indices": ev["indices"],
                "score": ev["rank_score"],
                "detected": sorted(ev["detected"]),
                "applicable_evaluated": sorted(ev["applicable_evaluated"]),
                "status_by_fault": ev["status_by_fault"],
                "n_distinct_detected": len(ev["detected"]),
                "elapsed_s": ev["elapsed_s"],
            }
        out["primary_mink5"][f"pool_{i}"] = row

    for i in SECOND_FN_SUBSET:
        row = {}
        for cfg in "ABC":
            ev = load(f"pool_{i}_eval_hy3_{cfg}")
            row[cfg] = {
                "indices": ev["indices"],
                "score": ev["rank_score"],
                "detected": sorted(ev["detected"]),
                "applicable_evaluated": sorted(ev["applicable_evaluated"]),
                "status_by_fault": ev["status_by_fault"],
                "n_distinct_detected": len(ev["detected"]),
                "elapsed_s": ev["elapsed_s"],
            }
        out["secondary_hy3"][f"pool_{i}"] = row

    def summarize(section, pools):
        A = [section[f"pool_{i}"]["A"]["n_distinct_detected"] for i in pools]
        B = [section[f"pool_{i}"]["B"]["n_distinct_detected"] for i in pools]
        C = [section[f"pool_{i}"]["C"]["n_distinct_detected"] for i in pools]
        diffs_CA = [c - a for c, a in zip(C, A)]
        diffs_BA = [b - a for b, a in zip(B, A)]
        diffs_CB = [c - b for c, b in zip(C, B)]
        return {
            "n_pools": len(pools), "A": A, "B": B, "C": C,
            "mean_A": statistics.mean(A), "mean_B": statistics.mean(B), "mean_C": statistics.mean(C),
            "median_A": statistics.median(A), "median_B": statistics.median(B), "median_C": statistics.median(C),
            "stdev_A": statistics.pstdev(A), "stdev_B": statistics.pstdev(B), "stdev_C": statistics.pstdev(C),
            "paired_diff_C_minus_A": diffs_CA, "mean_diff_C_minus_A": statistics.mean(diffs_CA),
            "paired_diff_B_minus_A": diffs_BA, "mean_diff_B_minus_A": statistics.mean(diffs_BA),
            "paired_diff_C_minus_B": diffs_CB, "mean_diff_C_minus_B": statistics.mean(diffs_CB),
            "win_tie_loss_C_vs_A": [sum(1 for d in diffs_CA if d > 0), sum(1 for d in diffs_CA if d == 0), sum(1 for d in diffs_CA if d < 0)],
            "win_tie_loss_B_vs_A": [sum(1 for d in diffs_BA if d > 0), sum(1 for d in diffs_BA if d == 0), sum(1 for d in diffs_BA if d < 0)],
        }

    out["summary_primary_all8"] = summarize(out["primary_mink5"], POOLS)
    out["summary_secondary_subset3"] = summarize(out["secondary_hy3"], SECOND_FN_SUBSET)
    out["summary_primary_matched_subset3"] = summarize(out["primary_mink5"], SECOND_FN_SUBSET)

    # Applicability-adjusted detection rate (raw detected / applicable_evaluated), per Phase 4's
    # own warning that this can diverge from the raw count ranking.
    def rate_summary(section, pools):
        rates = {"A": [], "B": [], "C": []}
        for i in pools:
            for cfg in "ABC":
                d = len(section[f"pool_{i}"][cfg]["detected"])
                ae = len(section[f"pool_{i}"][cfg]["applicable_evaluated"])
                rates[cfg].append(d / ae if ae else None)
        return {cfg: [r for r in vals if r is not None] for cfg, vals in rates.items()}

    out["applicability_adjusted_rates_primary_all8"] = {
        cfg: round(100 * statistics.mean(vals), 1) for cfg, vals in rate_summary(out["primary_mink5"], POOLS).items()
    }

    with open(HERE.parent / "data" / "aggregate_results.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print("wrote aggregate_results.json")
    print("primary (n=8):", {k: out["summary_primary_all8"][k] for k in ("mean_A", "mean_B", "mean_C", "win_tie_loss_C_vs_A", "win_tie_loss_B_vs_A")})


if __name__ == "__main__":
    main()
