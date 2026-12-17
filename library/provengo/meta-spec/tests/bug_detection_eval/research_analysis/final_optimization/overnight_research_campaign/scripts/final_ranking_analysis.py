"""Final analysis across all 12 pools, now that the main ranking-comparison driver has completed.
Computes, for each of the 8 ranking functions, its real detected-fault count on each pool (by
looking up which evaluation file its name appears in), then paired comparisons."""
import json
import re
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
EVAL_DIR = CAMPAIGN / "data" / "evaluations"

FUNCTIONS = [
    "combinedCoverageFunctionV3", "ws1BalancedRankingFunction", "mink2RankingFunction",
    "mink3RankingFunction", "mink5RankingFunction", "iw2ProfileBRankingFunction",
    "hy2ProfileBLinearRankingFunction", "hy3ProfileALogRankingFunction",
]

per_fn_per_pool = defaultdict(dict)  # fn -> {pool: (n_detected, detected_set, indices)}
for pool_dir in sorted(EVAL_DIR.iterdir(), key=lambda p: int(p.name.split("_")[1])):
    pool_idx = int(pool_dir.name.split("_")[1])
    for f in pool_dir.glob("eval_*.json"):
        d = json.loads(f.read_text())
        fns_in_file = f.stem.replace("eval_", "").split("_")
        # fns_in_file are concatenated without separator issues since function names don't share
        # substrings in a way that breaks this -- verify against FUNCTIONS list membership instead.
        matched = [fn for fn in FUNCTIONS if fn in f.stem]
        for fn in matched:
            per_fn_per_pool[fn][pool_idx] = (len(d["detected"]), set(d["detected"]), tuple(d["indices"]))

print("=== Per-function mean detected faults across all 12 pools ===")
means = {}
for fn in FUNCTIONS:
    counts = [per_fn_per_pool[fn][p][0] for p in range(12)]
    mean = sum(counts) / len(counts)
    means[fn] = mean
    print(f"{fn}: counts={counts} mean={mean:.3f}")

print("\n=== hy3ProfileALog vs Production (combinedCoverageFunctionV3), paired per pool ===")
wins = ties = losses = 0
for p in range(12):
    hy3 = per_fn_per_pool["hy3ProfileALogRankingFunction"][p][0]
    prod = per_fn_per_pool["combinedCoverageFunctionV3"][p][0]
    outcome = "WIN" if hy3 > prod else ("LOSS" if hy3 < prod else "TIE")
    if outcome == "WIN":
        wins += 1
    elif outcome == "LOSS":
        losses += 1
    else:
        ties += 1
    print(f"pool_{p}: hy3={hy3} prod={prod} -> {outcome}")
print(f"hy3ProfileALog vs Production: {wins}W/{ties}T/{losses}L")

print("\n=== Rare-fault (B2/B3) capture: which function groups caught them, per pool ===")
for p in range(12):
    rare_catchers = []
    for fn in FUNCTIONS:
        _, detected, _ = per_fn_per_pool[fn][p]
        rare = detected & {"B2", "B3"}
        if rare:
            rare_catchers.append((fn, sorted(rare)))
    if rare_catchers:
        print(f"pool_{p}: " + ", ".join(f"{fn}={r}" for fn, r in rare_catchers))

# Did hy3ProfileALog ever uniquely catch a rare fault (one that no other function's group caught)?
print("\n=== Did hy3ProfileALog ever catch a rare fault that some OTHER function's group missed? ===")
for p in range(12):
    hy3_detected = per_fn_per_pool["hy3ProfileALogRankingFunction"][p][1]
    hy3_rare = hy3_detected & {"B2", "B3"}
    all_rare_this_pool = set()
    for fn in FUNCTIONS:
        all_rare_this_pool |= per_fn_per_pool[fn][p][1] & {"B2", "B3"}
    missed_by_hy3 = all_rare_this_pool - hy3_rare
    if all_rare_this_pool:
        print(f"pool_{p}: hy3 caught {sorted(hy3_rare)}, available-but-missed-by-hy3: {sorted(missed_by_hy3)}")

out = {fn: {"counts_by_pool": [per_fn_per_pool[fn][p][0] for p in range(12)], "mean": means[fn]} for fn in FUNCTIONS}
(CAMPAIGN / "data" / "final_ranking_analysis.json").write_text(json.dumps(out, indent=2))
print("\nWrote data/final_ranking_analysis.json")
