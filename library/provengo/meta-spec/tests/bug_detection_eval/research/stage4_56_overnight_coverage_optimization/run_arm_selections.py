"""Stage 4.56 Part 7/8: repeated AUTOMATIC Provengo ensemble selections for any arm, parameterized
by project directory, population file, and ranking function name. Always resolves -s/-o to
absolute paths (Stage 4.56 found relative paths are resolved against the CLI's project-path, not
cwd, causing a doubled/missing-file error).
"""
from __future__ import annotations
import json
import subprocess
import sys
import time
from pathlib import Path

JAR = "C:/Program Files/Provengo/Provengo Cli/Provengo.uber.jar"
HERE = Path(__file__).parent

OFFICIAL_PROJECT = HERE.parents[4]  # library/provengo
EXPERIMENTAL_PROJECT = HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "experimental_project"

POPULATIONS = {
    "natural": HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "data" / "candidate_population_natural_only_50.json",
    "mixed": HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "data" / "candidate_population_mixed_58.json",
}


def run_one(arm_label, project_dir, pop_key, ranking_function, idx, generations=5, out_dir=None):
    out_dir = out_dir or (HERE / "data" / "selections")
    out_dir.mkdir(exist_ok=True, parents=True)
    out_path = out_dir / f"{arm_label}_sel{idx}.json"
    if out_path.exists():
        print(f"SKIP {arm_label} sel{idx}: already exists")
        return out_path

    pop_path = POPULATIONS[pop_key]
    cmd = ["java", "-jar", JAR, "ensemble", "-s", str(pop_path.resolve()), "--size", "5",
           "-a", "genetic", "--num-of-generations", str(generations),
           "-o", str(out_path.resolve())]
    if ranking_function:  # None/empty => CLI default (official rankingFunction)
        cmd += ["--ranking-function", ranking_function]
    cmd += [str(project_dir.resolve())]

    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    elapsed = time.time() - t0
    rank_line = [l for l in proc.stdout.splitlines() if "rank" in l or "ERR" in l]
    print(f"{arm_label} sel{idx}: elapsed={elapsed:.1f}s rc={proc.returncode} {rank_line[-1] if rank_line else proc.stdout[-300:]}")
    if proc.returncode != 0:
        print("STDERR:", proc.stderr[-1000:])
        print("STDOUT tail:", proc.stdout[-1000:])
        return None
    return out_path


ARM_CONFIGS = {
    "armA_natural_officialR50": (OFFICIAL_PROJECT, "natural", None),
    "armB_natural_restR50": (EXPERIMENTAL_PROJECT, "natural", "restR50RankingFunction"),
    "armC_mixed_officialR50": (OFFICIAL_PROJECT, "mixed", None),
    "armD_mixed_restR50": (EXPERIMENTAL_PROJECT, "mixed", "restR50RankingFunction"),
    "armE_mixed_restR50_allmotifs": (EXPERIMENTAL_PROJECT, "mixed", "restR50AllMotifsRankingFunction"),
    "armG_mixed_restR50_bestmotifs": (EXPERIMENTAL_PROJECT, "mixed", "restR50BestMotifSubsetRankingFunction"),
}


def main(arm_label, n, generations=5):
    project_dir, pop_key, ranking_function = ARM_CONFIGS[arm_label]
    for i in range(n):
        run_one(arm_label, project_dir, pop_key, ranking_function, i, generations=generations)


if __name__ == "__main__":
    arm = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    gens = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    main(arm, n, gens)
