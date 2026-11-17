"""Two advisor-ready plots from main_results.csv / per_feature_repeated_coverage.csv.
Run with: python generate_plots.py (after aggregate_and_analyze.py)
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
main_df = pd.read_csv(os.path.join(HERE, "main_results.csv"))
feat_df = pd.read_csv(os.path.join(HERE, "per_feature_repeated_coverage.csv"))

FUNCS = [
    "ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction", "mink5RankingFunction",
    "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction", "hy3ProfileALogRankingFunction",
    "combinedCoverageFunctionV3"
]
SHORT = {
    "ws1BalancedRankingFunction": "WS1", "mink2RankingFunction": "MINK2", "mink3RankingFunction": "MINK3",
    "mink5RankingFunction": "MINK5", "iw2ProfileBRankingFunction": "IW2", "hy2ProfileBLinearRankingFunction": "HY2",
    "hy3ProfileALogRankingFunction": "HY3", "combinedCoverageFunctionV3": "ProdV3"
}
COLORS = plt.cm.tab10.colors

# --- Plot 1: State Coverage vs CTD Coverage by ranking function (one point per repetition) ---
fig, ax = plt.subplots(figsize=(8, 6))
for i, fn in enumerate(FUNCS):
    sub = main_df[main_df.function == fn]
    ax.scatter(sub.ctdCoveragePct, sub.stateCoveragePct, label=SHORT[fn], color=COLORS[i % 10], s=90, edgecolor="black", zorder=3)
ax.set_xlabel("CTD Parameter Coverage (%)")
ax.set_ylabel("State Coverage (%)")
ax.set_title("State vs. CTD Coverage of the selected ensemble, by ranking function\n(one point per repetition, real provengo ensemble runs)")
ax.legend(loc="best", fontsize=9)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "plots", "state_vs_ctd_coverage.png"), dpi=130)
plt.close(fig)

# --- Plot 2: Per-feature repeated State Coverage by ranking function (mean trace-count per feature, across repetitions) ---
pivot = feat_df.groupby(["function", "feature"]).traceCount.mean().unstack(fill_value=0)
pivot = pivot.reindex(FUNCS)
fig, ax = plt.subplots(figsize=(10, 6))
features = list(pivot.columns)
x = range(len(FUNCS))
bottom = [0] * len(FUNCS)
for i, feat in enumerate(features):
    vals = pivot[feat].values
    ax.bar(x, vals, bottom=bottom, label=feat, color=COLORS[i % 10])
    bottom = [b + v for b, v in zip(bottom, vals)]
ax.set_xticks(list(x))
ax.set_xticklabels([SHORT[f] for f in FUNCS], rotation=0)
ax.set_ylabel("Mean traces-per-feature (perFeatureTraceCount), summed across features")
ax.set_title("Per-feature repeated State Coverage by ranking function\n(mean across repetitions; stacked by feature)")
ax.legend(fontsize=7, loc="upper right")
ax.grid(alpha=0.3, axis="y")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "plots", "per_feature_repeated_coverage.png"), dpi=130)
plt.close(fig)

print("wrote: plots/state_vs_ctd_coverage.png, plots/per_feature_repeated_coverage.png")
