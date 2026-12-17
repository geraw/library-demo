import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import os

BASE = os.path.join(os.path.dirname(__file__), "..")
PLOTS = os.path.join(BASE, "plots")
os.makedirs(PLOTS, exist_ok=True)

fn_summary = pd.read_csv(os.path.join(BASE, "function_summary.csv"))
run_results = pd.read_csv(os.path.join(BASE, "run_results.csv"))
overlap = pd.read_csv(os.path.join(BASE, "ensemble_overlap.csv"))
corr = pd.read_csv(os.path.join(BASE, "score_correlation.csv"))

short = {
    "ws1BalancedRankingFunction": "WS1_balanced",
    "mink2RankingFunction": "MINK2",
    "mink3RankingFunction": "MINK3",
    "mink5RankingFunction": "MINK5",
    "iw2ProfileBRankingFunction": "IW2_ProfileB",
    "hy2ProfileBLinearRankingFunction": "HY2_ProfileB_Lin",
    "hy3ProfileALogRankingFunction": "HY3_ProfileA_Log",
    "combinedCoverageFunctionV3": "Production_V3",
}
fn_summary["short"] = fn_summary["function"].map(short)

# --- Plot 1: mean State vs CTD coverage per function (grouped bars) ---
fig, ax = plt.subplots(figsize=(10, 5))
x = np.arange(len(fn_summary))
w = 0.35
ax.bar(x - w/2, fn_summary["state_mean"], w, yerr=fn_summary["state_std"], label="State Coverage %", capsize=3)
ax.bar(x + w/2, fn_summary["ctd_mean"], w, yerr=fn_summary["ctd_std"], label="CTD Coverage %", capsize=3)
ax.set_xticks(x)
ax.set_xticklabels(fn_summary["short"], rotation=30, ha="right")
ax.set_ylabel("Coverage %")
ax.set_title("Mean State vs CTD Coverage per Ranking Function (post-Fuzzing, 26-unit CTD)")
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(PLOTS, "01_state_vs_ctd_coverage.png"), dpi=130)
plt.close()

# --- Plot 2: own-score distribution per function (boxplot across pool x rep) ---
fig, ax = plt.subplots(figsize=(10, 5))
data = [run_results[run_results["function"] == fn]["nodeRecomputed"].values for fn in short.keys()]
ax.boxplot(data, labels=[short[f] for f in short.keys()])
ax.set_ylabel("Own-formula score (0-100)")
ax.set_title("Score Distribution per Ranking Function (across 3 pools x up to 3 reps)")
plt.xticks(rotation=30, ha="right")
plt.tight_layout()
plt.savefig(os.path.join(PLOTS, "02_score_distribution.png"), dpi=130)
plt.close()

# --- Plot 3: pairwise ensemble overlap heatmap (averaged across pool/rep) ---
fns = list(short.keys())
mat = np.full((len(fns), len(fns)), np.nan)
for i, a in enumerate(fns):
    mat[i, i] = 1.0
avg_overlap = overlap.groupby(["functionA", "functionB"])["jaccardOverlap"].mean().reset_index()
for _, row in avg_overlap.iterrows():
    if row["functionA"] in fns and row["functionB"] in fns:
        i, j = fns.index(row["functionA"]), fns.index(row["functionB"])
        mat[i, j] = row["jaccardOverlap"]
        mat[j, i] = row["jaccardOverlap"]

fig, ax = plt.subplots(figsize=(8, 7))
im = ax.imshow(mat, vmin=0, vmax=1, cmap="viridis")
ax.set_xticks(range(len(fns))); ax.set_xticklabels([short[f] for f in fns], rotation=45, ha="right")
ax.set_yticks(range(len(fns))); ax.set_yticklabels([short[f] for f in fns])
for i in range(len(fns)):
    for j in range(len(fns)):
        if not np.isnan(mat[i, j]):
            ax.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center", color="white" if mat[i,j] < 0.6 else "black", fontsize=7)
fig.colorbar(im, label="Mean Jaccard overlap of selected traces")
ax.set_title("Pairwise Ensemble Selection Overlap Between Ranking Functions")
plt.tight_layout()
plt.savefig(os.path.join(PLOTS, "03_ensemble_overlap_heatmap.png"), dpi=130)
plt.close()

# --- Plot 4: score correlation heatmap ---
mat2 = np.eye(len(fns))
for _, row in corr.iterrows():
    if row["functionA"] in fns and row["functionB"] in fns:
        i, j = fns.index(row["functionA"]), fns.index(row["functionB"])
        # "constant" means one of the two functions scored identically (100) on every real
        # ensemble - Pearson is undefined there, shown as NaN (blank cell), not zero.
        val = np.nan if row["pearson_r"] == "constant" else float(row["pearson_r"])
        mat2[i, j] = val; mat2[j, i] = val

fig, ax = plt.subplots(figsize=(8, 7))
im = ax.imshow(mat2, vmin=-1, vmax=1, cmap="coolwarm")
ax.set_xticks(range(len(fns))); ax.set_xticklabels([short[f] for f in fns], rotation=45, ha="right")
ax.set_yticks(range(len(fns))); ax.set_yticklabels([short[f] for f in fns])
for i in range(len(fns)):
    for j in range(len(fns)):
        ax.text(j, i, f"{mat2[i,j]:.2f}", ha="center", va="center", fontsize=7)
fig.colorbar(im, label="Pearson r")
ax.set_title("Cross-Score Correlation Between Ranking Functions (same ensembles)")
plt.tight_layout()
plt.savefig(os.path.join(PLOTS, "04_score_correlation_heatmap.png"), dpi=130)
plt.close()

print("Plots written to", PLOTS)
