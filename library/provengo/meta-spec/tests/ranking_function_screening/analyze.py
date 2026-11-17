"""Analysis for the ranking-function screening pilot. Reads scores.csv (150 ensembles x 20
functions), computes score distributions, Spearman rank correlation and Top-10 overlap between
every pair of functions, tie counts, and writes CSV summaries + two PNG visualizations.

Run with: python analyze.py   (from this directory)
"""
import csv
import itertools
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))

scores = pd.read_csv(os.path.join(HERE, "scores.csv"), index_col="ensembleId")
func_ids = list(scores.columns)
n_ensembles = len(scores)
assert len(func_ids) == 20, f"expected 20 functions, found {len(func_ids)}"

# --- Score distributions -----------------------------------------------------------------
dist_rows = []
for f in func_ids:
    col = scores[f]
    n_distinct = col.round(6).nunique()
    n_ties = n_ensembles - n_distinct
    dist_rows.append({
        "function": f,
        "min": col.min(), "max": col.max(), "mean": col.mean(), "std": col.std(),
        "n_distinct_scores": n_distinct, "n_tied_pairs_approx": n_ties
    })
dist_df = pd.DataFrame(dist_rows)
dist_df.to_csv(os.path.join(HERE, "score_distributions.csv"), index=False)

# --- Stable tie-break: ascending ensembleId (documented, deterministic) ------------------
def ranked_order(col):
    # Sort by (-score, ensembleId) - highest score first, lowest ensembleId wins ties.
    idx = sorted(scores.index, key=lambda i: (-col[i], i))
    return idx

top10_sets = {f: set(ranked_order(scores[f])[:10]) for f in func_ids}

# --- Spearman correlation matrix (ranks, using the same tie-break ordering's rank numbers) ----
# pandas .corr(method="spearman") handles ties via average rank, which is the standard definition -
# used directly here; the stable tie-break above is only for Top-10 *selection*, not correlation.
spearman_df = scores.corr(method="spearman")
spearman_df.to_csv(os.path.join(HERE, "spearman_correlation.csv"))

# --- Top-10 overlap matrix (count of shared ensembles between each pair's top 10) --------
overlap = pd.DataFrame(index=func_ids, columns=func_ids, dtype=int)
for a, b in itertools.product(func_ids, func_ids):
    overlap.loc[a, b] = len(top10_sets[a] & top10_sets[b])
overlap.to_csv(os.path.join(HERE, "top10_overlap.csv"))

# --- Per-function correctness checks (reusing scores.csv, not re-deriving from scratch) ---
correctness_rows = []
for f in func_ids:
    col = scores[f]
    correctness_rows.append({
        "function": f,
        "in_range_0_100": bool(((col >= -1e-6) & (col <= 100 + 1e-6)).all()),
        "any_nan": bool(col.isna().any())
    })
pd.DataFrame(correctness_rows).to_csv(os.path.join(HERE, "correctness_checks.csv"), index=False)

# --- Redundancy: mean pairwise Spearman rho per function, and near-duplicate pairs (rho>0.98) --
redundancy_rows = []
near_duplicates = []
for f in func_ids:
    others = [g for g in func_ids if g != f]
    mean_rho = spearman_df.loc[f, others].mean()
    redundancy_rows.append({"function": f, "mean_spearman_rho_vs_others": mean_rho})
for a, b in itertools.combinations(func_ids, 2):
    rho = spearman_df.loc[a, b]
    if rho > 0.98:
        near_duplicates.append({"function_a": a, "function_b": b, "spearman_rho": rho, "top10_overlap": int(overlap.loc[a, b])})
pd.DataFrame(redundancy_rows).sort_values("mean_spearman_rho_vs_others", ascending=False).to_csv(
    os.path.join(HERE, "redundancy_summary.csv"), index=False)
pd.DataFrame(near_duplicates).to_csv(os.path.join(HERE, "near_duplicate_pairs.csv"), index=False)

# --- Visualizations ------------------------------------------------------------------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(12, 6))
ax.boxplot([scores[f].values for f in func_ids], labels=func_ids, vert=True)
ax.set_xticklabels(func_ids, rotation=75, ha="right", fontsize=7)
ax.set_ylabel("Score (0-100)")
ax.set_title(f"Score distributions across {n_ensembles} ensembles, 20 ranking functions")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "score_distributions.png"), dpi=130)
plt.close(fig)

fig, ax = plt.subplots(figsize=(10, 9))
im = ax.imshow(spearman_df.values, vmin=-1, vmax=1, cmap="RdBu_r")
ax.set_xticks(range(len(func_ids))); ax.set_xticklabels(func_ids, rotation=90, fontsize=7)
ax.set_yticks(range(len(func_ids))); ax.set_yticklabels(func_ids, fontsize=7)
ax.set_title("Spearman rank correlation between ranking functions")
fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "spearman_correlation.png"), dpi=130)
plt.close(fig)

print(f"ensembles: {n_ensembles}, functions: {len(func_ids)}")
print(f"near-duplicate pairs (spearman rho > 0.98): {len(near_duplicates)}")
for row in near_duplicates:
    print("  ", row)
print("score range summary:")
print(dist_df[["function", "min", "max", "mean", "std", "n_distinct_scores"]].to_string(index=False))
print("wrote: score_distributions.csv, spearman_correlation.csv, top10_overlap.csv, "
      "correctness_checks.csv, redundancy_summary.csv, near_duplicate_pairs.csv, "
      "score_distributions.png, spearman_correlation.png")
