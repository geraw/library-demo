"""Ensemble-size sensitivity analysis (Section 2 of the robustness study). Reuses the same 40-trace
pool for all three sizes (3, 4, 5) - isolates the effect of ensemble size alone, separate from the
dataset-subset question handled by analyze_dataset_stability.py.

Run with: python analyze_size_sensitivity.py   (from this directory)
"""
import os
import itertools
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = [3, 4, 5]

dist_rows = []
cov_summary_rows = []
near_dup_rows = []
func_ids = None

for size in SIZES:
    scores = pd.read_csv(os.path.join(HERE, "data", f"size{size}_scores.csv"), index_col="ensembleId")
    cov = pd.read_csv(os.path.join(HERE, "data", f"size{size}_coverage.csv"))
    if func_ids is None:
        func_ids = list(scores.columns)
    assert list(scores.columns) == func_ids, f"function set mismatch at size {size}"

    cov_summary_rows.append({
        "ensembleSize": size, "n_ensembles": len(cov),
        "state_min": cov.stateCoveragePct.min(), "state_max": cov.stateCoveragePct.max(),
        "state_mean": cov.stateCoveragePct.mean(), "state_std": cov.stateCoveragePct.std(),
        "ctd_min": cov.ctdCoveragePct.min(), "ctd_max": cov.ctdCoveragePct.max(),
        "ctd_mean": cov.ctdCoveragePct.mean(), "ctd_std": cov.ctdCoveragePct.std(),
    })

    for f in func_ids:
        col = scores[f]
        dist_rows.append({
            "ensembleSize": size, "function": f,
            "min": col.min(), "max": col.max(), "mean": col.mean(), "std": col.std(),
            "n_distinct_scores": col.round(6).nunique()
        })

    sp = scores.corr(method="spearman")
    sp.to_csv(os.path.join(HERE, "data", f"size{size}_spearman.csv"))

    def top10(col):
        idx = sorted(scores.index, key=lambda i: (-col[i], i))
        return set(idx[:10])
    tops = {f: top10(scores[f]) for f in func_ids}
    overlap = pd.DataFrame(index=func_ids, columns=func_ids, dtype=int)
    for a, b in itertools.product(func_ids, func_ids):
        overlap.loc[a, b] = len(tops[a] & tops[b])
    overlap.to_csv(os.path.join(HERE, "data", f"size{size}_top10overlap.csv"))

    for a, b in itertools.combinations(func_ids, 2):
        rho = sp.loc[a, b]
        if rho > 0.98:
            near_dup_rows.append({"ensembleSize": size, "function_a": a, "function_b": b,
                                   "spearman_rho": rho, "top10_overlap": int(overlap.loc[a, b])})

cov_df = pd.DataFrame(cov_summary_rows)
cov_df.to_csv(os.path.join(HERE, "coverage_by_size.csv"), index=False)
pd.DataFrame(dist_rows).to_csv(os.path.join(HERE, "score_distributions_by_size.csv"), index=False)
near_dup_df = pd.DataFrame(near_dup_rows)
near_dup_df.to_csv(os.path.join(HERE, "near_duplicates_by_size.csv"), index=False)

# Does the original pilot's "8-function degenerate cluster" (WS1-4, IW1/IW3/IW4, NL1-3) replicate
# at every size? Check pairwise rho for the 7 SELECTED functions vs. WS1_balanced at each size.
SELECTED = ["WS1_balanced", "MINK2", "MINK5", "IW2_profileB", "HY2_profileB_linear", "HY3_profileA_log", "NL2_harmonic"]
sel_rows = []
for size in SIZES:
    sp = pd.read_csv(os.path.join(HERE, "data", f"size{size}_spearman.csv"), index_col=0)
    ov = pd.read_csv(os.path.join(HERE, "data", f"size{size}_top10overlap.csv"), index_col=0)
    for f in SELECTED:
        if f == "WS1_balanced":
            continue
        sel_rows.append({
            "ensembleSize": size, "function": f,
            "spearman_vs_WS1_balanced": sp.loc[f, "WS1_balanced"],
            "top10_overlap_vs_WS1_balanced": int(ov.loc[f, "WS1_balanced"])
        })
pd.DataFrame(sel_rows).to_csv(os.path.join(HERE, "selected_vs_baseline_by_size.csv"), index=False)

print("=== coverage by ensemble size ===")
print(cov_df.to_string(index=False))
print("\n=== near-duplicate pair counts by size (rho>0.98) ===")
for size in SIZES:
    n = len(near_dup_df[near_dup_df.ensembleSize == size]) if len(near_dup_df) else 0
    print(f"  size {size}: {n} near-duplicate pairs")
print("\n=== selected functions' independence from WS1_balanced, by size ===")
print(pd.DataFrame(sel_rows).pivot(index="function", columns="ensembleSize", values="spearman_vs_WS1_balanced").to_string())
print("\nwrote: coverage_by_size.csv, score_distributions_by_size.csv, near_duplicates_by_size.csv, selected_vs_baseline_by_size.csv")
