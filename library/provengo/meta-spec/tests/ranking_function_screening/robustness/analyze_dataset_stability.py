"""Dataset-stability analysis (Section 3 of the robustness study). Five subset configurations:
A-D are the four ORIGINAL, mutually disjoint 10-trace pools (each its own `provengo sample`
invocation with a SUT reset in between - genuine independent replicates). E is the full 40-trace
pool used by the original pilot - explicitly NOT an independent replicate of A-D (it is their
union), included only to show how the full-pool numbers relate to the four independent parts.

The 150 ensembles WITHIN one config overlap heavily (drawn from only 10 traces, C(10,5)=252
possible subsets) and are not treated as independent observations here - each config contributes
exactly ONE summary data point per metric. Stability is judged by the spread across the n=4
independent configs (A-D), not by pooling ensembles across configs.

Run with: python analyze_dataset_stability.py   (from this directory)
"""
import os
import itertools
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
INDEPENDENT_CONFIGS = ["subsetA", "subsetB", "subsetC", "subsetD"]
ALL_CONFIGS = INDEPENDENT_CONFIGS + ["full40"]

cov_rows = []
near_dup_counts = []
sel_vs_baseline_rows = []
func_ids = None
SELECTED = ["MINK2", "MINK3", "MINK5", "IW2_profileB", "HY2_profileB_linear", "HY3_profileA_log", "NL2_harmonic"]

for cfg in ALL_CONFIGS:
    if cfg == "full40":
        scores = pd.read_csv(os.path.join(HERE, "..", "scores.csv"), index_col="ensembleId")
        cov = pd.read_csv(os.path.join(HERE, "..", "ensemble_coverage.csv"))
    else:
        scores = pd.read_csv(os.path.join(HERE, "data", f"{cfg}_scores.csv"), index_col="ensembleId")
        cov = pd.read_csv(os.path.join(HERE, "data", f"{cfg}_coverage.csv"))
    if func_ids is None:
        func_ids = list(scores.columns)

    cov_rows.append({
        "config": cfg, "independent_replicate": cfg != "full40", "n_ensembles": len(cov),
        "state_mean": cov.stateCoveragePct.mean(), "state_std": cov.stateCoveragePct.std(),
        "ctd_mean": cov.ctdCoveragePct.mean(), "ctd_std": cov.ctdCoveragePct.std(),
    })

    sp = scores.corr(method="spearman")
    sp.to_csv(os.path.join(HERE, "data", f"{cfg}_spearman.csv"))
    n_dup = sum(1 for a, b in itertools.combinations(func_ids, 2) if sp.loc[a, b] > 0.98)
    near_dup_counts.append({"config": cfg, "independent_replicate": cfg != "full40", "n_near_duplicate_pairs": n_dup})

    for f in SELECTED:
        sel_vs_baseline_rows.append({
            "config": cfg, "independent_replicate": cfg != "full40", "function": f,
            "spearman_vs_WS1_balanced": sp.loc[f, "WS1_balanced"]
        })

cov_df = pd.DataFrame(cov_rows)
cov_df.to_csv(os.path.join(HERE, "coverage_by_subset.csv"), index=False)
near_dup_df = pd.DataFrame(near_dup_counts)
near_dup_df.to_csv(os.path.join(HERE, "near_duplicates_by_subset.csv"), index=False)
sel_df = pd.DataFrame(sel_vs_baseline_rows)
sel_df.to_csv(os.path.join(HERE, "selected_vs_baseline_by_subset.csv"), index=False)

# Stability summary - mean/std ACROSS the 4 independent configs only (full40 excluded, since it's
# not an independent 5th data point).
indep_cov = cov_df[cov_df.independent_replicate]
indep_sel = sel_df[sel_df.independent_replicate]
stability_rows = []
for f in SELECTED:
    vals = indep_sel[indep_sel.function == f]["spearman_vs_WS1_balanced"]
    stability_rows.append({
        "function": f, "n_independent_configs": len(vals),
        "mean_rho_vs_WS1": vals.mean(), "std_rho_vs_WS1": vals.std(),
        "min_rho_vs_WS1": vals.min(), "max_rho_vs_WS1": vals.max()
    })
stability_df = pd.DataFrame(stability_rows)
stability_df.to_csv(os.path.join(HERE, "selected_stability_summary.csv"), index=False)

print("=== coverage by config (A-D independent, full40 = their union, not a 5th replicate) ===")
print(cov_df.to_string(index=False))
print("\n=== near-duplicate pair counts by config ===")
print(near_dup_df.to_string(index=False))
print(f"\nstate_std across A-D: mean={indep_cov.state_std.mean():.3f} std={indep_cov.state_std.std():.3f}")
print(f"ctd_std across A-D:   mean={indep_cov.ctd_std.mean():.3f} std={indep_cov.ctd_std.std():.3f}")
print("\n=== selected functions' rho vs WS1_balanced, stability across 4 independent configs ===")
print(stability_df.to_string(index=False))
print("\nwrote: coverage_by_subset.csv, near_duplicates_by_subset.csv, selected_vs_baseline_by_subset.csv, selected_stability_summary.csv")
