"""Aggregates all completed repetitions' real `provengo ensemble` results (extracted by
extract_selected.js) plus each repetition's offline random-selection baseline, into the CSVs and
plots ADVISOR_EXPERIMENT_RESULTS.md references. Run with: python aggregate_and_analyze.py
(after all available rep{N}_*.json files exist in this directory's working directory).
"""
import glob
import itertools
import json
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FUNCS = [
    "ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction", "mink5RankingFunction",
    "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction", "hy3ProfileALogRankingFunction",
    "combinedCoverageFunctionV3"
]
# Random-baseline summary uses the pilot's own IDs (ranking_functions.js), not the production
# names - map between them (the formulas are identical; combinedCoverageFunctionV3 has no pilot
# twin, it IS WS1_balanced's exact formula, so reuse that row for it).
PILOT_ID = {
    "ws1BalancedRankingFunction": "WS1_balanced", "mink2RankingFunction": "MINK2",
    "mink3RankingFunction": "MINK3", "mink5RankingFunction": "MINK5",
    "iw2ProfileBRankingFunction": "IW2_profileB", "hy2ProfileBLinearRankingFunction": "HY2_profileB_linear",
    "hy3ProfileALogRankingFunction": "HY3_profileA_log", "combinedCoverageFunctionV3": "WS1_balanced"
}

reps = sorted(set(int(os.path.basename(f).split("_")[0][3:]) for f in glob.glob(os.path.join(HERE, "data", "rep*_pool_extract.json"))))
print("repetitions with a pool extract present:", reps)

main_rows = []
overlap_rows = []
random_cmp_rows = []

for rep in reps:
    sel = {}
    missing = []
    for fn in FUNCS:
        f = os.path.join(HERE, "data", f"rep{rep}_{fn}.json")
        if not os.path.exists(f):
            missing.append(fn)
            continue
        sel[fn] = json.load(open(f))
    if missing:
        print(f"rep{rep}: SKIPPING incomplete repetition, missing {missing}")
        continue

    rb = json.load(open(os.path.join(HERE, "data", f"rep{rep}_random_baseline.json")))

    for fn in FUNCS:
        s = sel[fn]
        own_score = s["scores"][fn]
        pilot_id = PILOT_ID[fn]
        rb_summary = rb["summary"][pilot_id]
        main_rows.append({
            "repetition": rep, "function": fn,
            "stateCoveragePct": s["stateCoveragePct"], "ctdCoveragePct": s["ctdCoveragePct"],
            "stateFeaturesHitCount": len(s["stateFeaturesHit"]),
            "ctdUnitsHitCount": s["ctdUnitsHitCount"],
            "mink2_stateOnly": s["minKStateOnly"]["mink2"], "mink3_stateOnly": s["minKStateOnly"]["mink3"],
            "mink5_stateOnly": s["minKStateOnly"]["mink5"],
            **{f"score_{f2}": s["scores"][f2] for f2 in FUNCS},
            "ownScore": own_score,
            "randomMean_sameFormula": rb_summary["mean"], "randomMax_sameFormula": rb_summary["max"],
            "beatsRandomMean": own_score > rb_summary["mean"], "beatsRandomMax": own_score >= rb_summary["max"] - 1e-6,
            "selectedPoolIndices": ",".join(str(i) for i in s["selectedPoolIndices"])
        })
        random_cmp_rows.append({
            "repetition": rep, "function": fn, "optimizerScore": own_score,
            "randomMean": rb_summary["mean"], "randomMax": rb_summary["max"],
            "marginOverRandomMean": own_score - rb_summary["mean"]
        })

    for a, b in itertools.combinations(FUNCS, 2):
        set_a = set(sel[a]["selectedPoolIndices"])
        set_b = set(sel[b]["selectedPoolIndices"])
        overlap_rows.append({
            "repetition": rep, "function_a": a, "function_b": b,
            "overlap_count": len(set_a & set_b), "jaccard": len(set_a & set_b) / len(set_a | set_b) if (set_a | set_b) else None
        })

main_df = pd.DataFrame(main_rows)
main_df.to_csv(os.path.join(HERE, "main_results.csv"), index=False)
overlap_df = pd.DataFrame(overlap_rows)
overlap_df.to_csv(os.path.join(HERE, "ensemble_overlap.csv"), index=False)
random_df = pd.DataFrame(random_cmp_rows)
random_df.to_csv(os.path.join(HERE, "optimizer_vs_random.csv"), index=False)

# Per-function summary ACROSS repetitions (n = number of completed repetitions; paired per-rep,
# never pooled as if independent beyond that).
summary_rows = []
for fn in FUNCS:
    sub = main_df[main_df.function == fn]
    summary_rows.append({
        "function": fn, "n_repetitions": len(sub),
        "state_mean": sub.stateCoveragePct.mean(), "state_std": sub.stateCoveragePct.std(),
        "ctd_mean": sub.ctdCoveragePct.mean(), "ctd_std": sub.ctdCoveragePct.std(),
        "mink2_stateOnly_mean": sub.mink2_stateOnly.mean(), "mink3_stateOnly_mean": sub.mink3_stateOnly.mean(),
        "mink5_stateOnly_mean": sub.mink5_stateOnly.mean(),
        "beats_random_mean_count": int(sub.beatsRandomMean.sum()), "beats_random_max_count": int(sub.beatsRandomMax.sum())
    })
summary_df = pd.DataFrame(summary_rows)
summary_df.to_csv(os.path.join(HERE, "function_summary.csv"), index=False)

# Per-feature repeated-state-coverage table (perFeatureTraceCount), one row per (rep, function, feature).
feature_rows = []
for rep in reps:
    for fn in FUNCS:
        f = os.path.join(HERE, "data", f"rep{rep}_{fn}.json")
        if not os.path.exists(f):
            continue
        s = json.load(open(f))
        for feat, cnt in s["perFeatureTraceCount"].items():
            feature_rows.append({"repetition": rep, "function": fn, "feature": feat, "traceCount": cnt})
feature_df = pd.DataFrame(feature_rows)
feature_df.to_csv(os.path.join(HERE, "per_feature_repeated_coverage.csv"), index=False)

print("\n=== main results (state/ctd coverage by function, all completed repetitions) ===")
print(main_df[["repetition", "function", "stateCoveragePct", "ctdCoveragePct", "ownScore"]].to_string(index=False))
print("\n=== function summary ===")
print(summary_df.to_string(index=False))
print("\n=== optimizer vs random (own formula) ===")
print(random_df.to_string(index=False))
print(f"\nwrote: main_results.csv, ensemble_overlap.csv, optimizer_vs_random.csv, function_summary.csv, per_feature_repeated_coverage.csv ({len(reps)} repetitions)")
