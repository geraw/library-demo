"""Stage 4.58: targeted Motif C weight-optimization challengers (G2-C150, G2-C200). Same
population, project, and genetic config as Stage 4.57's Arm G2. Always resolves -s/-o to
absolute paths (Stage 4.56 found relative paths are resolved against the CLI's project-path).
"""
from __future__ import annotations
import json, subprocess, sys, time
from pathlib import Path

JAR = "C:/Program Files/Provengo/Provengo Cli/Provengo.uber.jar"
HERE = Path(__file__).parent
EXPERIMENTAL_PROJECT = HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "experimental_project"
MIXED_POP = HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "data" / "candidate_population_mixed_58.json"

ARM_CONFIGS = {
    "armC150_mixed_bestmotifs_weighted": (EXPERIMENTAL_PROJECT, MIXED_POP, "restR50BestMotifSubsetWeightedC150RankingFunction"),
    "armC200_mixed_bestmotifs_weighted": (EXPERIMENTAL_PROJECT, MIXED_POP, "restR50BestMotifSubsetWeightedC200RankingFunction"),
}

def run_one(arm_label, project_dir, pop_path, ranking_function, idx, generations=5, out_dir=None):
    out_dir = out_dir or (HERE / "data" / "selections")
    out_dir.mkdir(exist_ok=True, parents=True)
    out_path = out_dir / f"{arm_label}_sel{idx}.json"
    if out_path.exists():
        print(f"SKIP {arm_label} sel{idx}: already exists")
        return out_path
    cmd = ["java", "-jar", JAR, "ensemble", "-s", str(pop_path.resolve()), "--size", "5",
           "-a", "genetic", "--num-of-generations", str(generations),
           "-o", str(out_path.resolve()), "--ranking-function", ranking_function,
           str(project_dir.resolve())]
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    elapsed = time.time() - t0
    rank_line = [l for l in proc.stdout.splitlines() if "rank" in l or "ERR" in l]
    print(f"{arm_label} sel{idx}: elapsed={elapsed:.1f}s rc={proc.returncode} {rank_line[-1] if rank_line else proc.stdout[-300:]}", flush=True)
    if proc.returncode != 0:
        print("STDERR:", proc.stderr[-1000:])
        return None
    return out_path

def main(n, generations=5, arms=None):
    arms = arms or list(ARM_CONFIGS.keys())
    for i in range(n):
        for arm in arms:
            project_dir, pop_path, ranking_function = ARM_CONFIGS[arm]
            run_one(arm, project_dir, pop_path, ranking_function, i, generations=generations)

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    gens = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    arms_arg = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    main(n, gens, arms_arg)
