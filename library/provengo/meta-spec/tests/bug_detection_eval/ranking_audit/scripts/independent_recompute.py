"""
Independent recomputation of ranking-function statistics and fault-detection correlations
directly from the raw CSV, for the ranking_audit task. Read-only: never writes outside
ranking_audit/data/. Does not modify or re-run any experiment; purely recomputes summary
statistics from already-collected data to cross-check RANKING_FUNCTION_COMPARISON.md's claims.
"""
import csv
import json
import statistics
from collections import defaultdict
from itertools import combinations
import numpy as np
from scipy.stats import spearmanr

RAW_CSV = r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval\ranking_pilot_3fault\raw_results\pilot3fault_raw.csv"
OUT_DIR = r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval\ranking_audit\data"

FUNCS = [
    "ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction",
    "mink5RankingFunction", "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction",
    "hy3ProfileALogRankingFunction", "combinedCoverageFunctionV3",
]

rows = []
with open(RAW_CSV, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for r in reader:
        rows.append(r)

print(f"Loaded {len(rows)} rows from {RAW_CSV}")

# --- 1. Exact-identity check: ws1BalancedRankingFunction vs combinedCoverageFunctionV3 ---
max_abs_diff = 0.0
mismatches = 0
for r in rows:
    a = float(r["ws1BalancedRankingFunction"])
    b = float(r["combinedCoverageFunctionV3"])
    d = abs(a - b)
    max_abs_diff = max(max_abs_diff, d)
    if d > 1e-9:
        mismatches += 1
identity_result = {
    "rows_checked": len(rows),
    "max_abs_diff": max_abs_diff,
    "mismatches_over_1e-9": mismatches,
    "verdict": "EXACT_MATCH" if mismatches == 0 else "MISMATCH_FOUND",
}
print("ws1 vs V3 identity check:", identity_result)

# --- 2. Per-function score distribution stats ---
dist_stats = {}
for fn in FUNCS:
    vals = [float(r[fn]) for r in rows]
    dist_stats[fn] = {
        "min": min(vals), "max": max(vals),
        "mean": statistics.fmean(vals),
        "stdev": statistics.pstdev(vals),
        "distinct_values": len(set(round(v, 6) for v in vals)),
        "n": len(vals),
    }

# --- 3. Spearman correlation of each function's score vs num_detected_of_3, per (track,size) cell ---
cells = sorted(set((r["track"], r["size"]) for r in rows))
corr_table = {}
for fn in FUNCS:
    corr_table[fn] = {}
    for track, size in cells:
        cell_rows = [r for r in rows if r["track"] == track and r["size"] == size]
        scores = [float(r[fn]) for r in cell_rows]
        detected = [int(r["num_detected_of_3"]) for r in cell_rows]
        if len(set(scores)) < 2 or len(set(detected)) < 2:
            rho = None  # saturated / constant -- undefined, not zero
        else:
            rho, _p = spearmanr(scores, detected)
            rho = round(float(rho), 3)
        corr_table[fn][f"{track}_size{size}"] = rho

# --- 4. Pairwise Spearman correlation between all 8 functions' raw scores, across ALL rows ---
pairwise = {}
for fn1, fn2 in combinations(FUNCS, 2):
    v1 = [float(r[fn1]) for r in rows]
    v2 = [float(r[fn2]) for r in rows]
    rho, _p = spearmanr(v1, v2)
    pairwise[f"{fn1}__{fn2}"] = round(float(rho), 4)

# --- 5. detected_B1 sanity check: is it really always 0 (never detected on this corpus)? ---
b1_vals = set(int(r["detected_B1"]) for r in rows)
f1_count = sum(int(r["detected_F1"]) for r in rows)
f6_count = sum(int(r["detected_F6"]) for r in rows)
infra_err_count = sum(int(r["infra_errors"]) for r in rows)

detection_sanity = {
    "distinct_detected_B1_values": sorted(b1_vals),
    "B1_never_detected": (b1_vals == {0}),
    "F1_detected_count_of_133": f1_count,
    "F6_detected_count_of_133": f6_count,
    "rows_with_infra_errors": infra_err_count,
}

# --- 6. Random vs ranking-selected mean num_detected_of_3, per (track,size) cell ---
random_vs_ranking = {}
for track, size in cells:
    cell_rows = [r for r in rows if r["track"] == track and r["size"] == size]
    random_rows = [r for r in cell_rows if "random" in r["method"].lower()]
    ranking_rows = [r for r in cell_rows if "random" not in r["method"].lower()]
    random_mean = statistics.fmean(int(r["num_detected_of_3"]) for r in random_rows) if random_rows else None
    ranking_mean = statistics.fmean(int(r["num_detected_of_3"]) for r in ranking_rows) if ranking_rows else None
    random_vs_ranking[f"{track}_size{size}"] = {
        "n_random": len(random_rows), "n_ranking": len(ranking_rows),
        "random_mean_detected": random_mean, "ranking_mean_detected": ranking_mean,
        "diff_ranking_minus_random": (ranking_mean - random_mean) if (random_mean is not None and ranking_mean is not None) else None,
    }

output = {
    "source_csv": RAW_CSV,
    "identity_check_ws1_vs_V3": identity_result,
    "distribution_stats": dist_stats,
    "spearman_score_vs_detection_by_cell": corr_table,
    "pairwise_spearman_all_functions": pairwise,
    "detection_sanity_checks": detection_sanity,
    "random_vs_ranking_mean_detected": random_vs_ranking,
}

with open(OUT_DIR + r"\independent_recompute_results.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

print(json.dumps(output, indent=2))
