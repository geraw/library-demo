"""Per-cell pairwise Spearman (track,size) to avoid confounding by between-cell variation
(pooling all 132 rows together can inflate agreement since cells differ systematically)."""
import csv
import json
from itertools import combinations
from scipy.stats import spearmanr

RAW_CSV = r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval\ranking_pilot_3fault\raw_results\pilot3fault_raw.csv"
OUT = r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval\ranking_audit\data\percell_pairwise_results.json"

FUNCS = [
    "ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction",
    "mink5RankingFunction", "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction",
    "hy3ProfileALogRankingFunction", "combinedCoverageFunctionV3",
]

with open(RAW_CSV, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

cells = sorted(set((r["track"], r["size"]) for r in rows))
result = {}
for track, size in cells:
    cell_rows = [r for r in rows if r["track"] == track and r["size"] == size]
    cell_key = f"{track}_size{size}"
    result[cell_key] = {"n": len(cell_rows)}
    for fn1, fn2 in combinations(FUNCS, 2):
        v1 = [float(r[fn1]) for r in cell_rows]
        v2 = [float(r[fn2]) for r in cell_rows]
        if len(set(v1)) < 2 or len(set(v2)) < 2:
            rho = None
        else:
            rho, _ = spearmanr(v1, v2)
            rho = round(float(rho), 3)
        result[cell_key][f"{fn1}__{fn2}"] = rho

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2)

# Print just the redundancy-relevant pairs for the report
focus_pairs = [
    "ws1BalancedRankingFunction__iw2ProfileBRankingFunction",
    "ws1BalancedRankingFunction__combinedCoverageFunctionV3",
    "iw2ProfileBRankingFunction__combinedCoverageFunctionV3",
    "mink2RankingFunction__mink3RankingFunction",
    "mink3RankingFunction__mink5RankingFunction",
    "hy2ProfileBLinearRankingFunction__hy3ProfileALogRankingFunction",
]
for cell_key, data in result.items():
    print(cell_key, "n=", data["n"])
    for p in focus_pairs:
        print("   ", p, "=", data.get(p))
