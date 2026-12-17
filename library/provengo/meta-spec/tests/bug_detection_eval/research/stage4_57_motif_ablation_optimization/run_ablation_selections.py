"""Stage 4.57 Part 3: motif ablation -- Arm H (Motif B only), Arm I (Motif C only),
Arm G2 (Motif B+C, independent replication of Stage 4.56 Arm G), Arm D2 (REST-R50 only,
independent replication of Stage 4.56 Arm D). Same population, same genetic config, same
evaluator as Stage 4.56 -- only the ranking-function argument differs between arms.

Interleaves arm execution order (round-robin across arms, one selection per arm per round)
per Part 3's "interleave or randomize arm execution order where practical to avoid systematic
time/environment effects" requirement.

Reuses Stage 4.56's absolute-path convention for -s/-o (CLI resolves relative paths against
project-path, not cwd -- this was a confirmed Stage 4.56 bug source).
"""
from __future__ import annotations
import json
import subprocess
import sys
import time
from pathlib import Path

JAR = "C:/Program Files/Provengo/Provengo Cli/Provengo.uber.jar"
HERE = Path(__file__).parent

EXPERIMENTAL_PROJECT = HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "experimental_project"
MIXED_POP = HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "data" / "candidate_population_mixed_58.json"

ARM_CONFIGS = {
    "armH_mixed_motifB": (EXPERIMENTAL_PROJECT, MIXED_POP, "restR50MotifBRankingFunction"),
    "armI_mixed_motifC": (EXPERIMENTAL_PROJECT, MIXED_POP, "restR50MotifCRankingFunction"),
    "armG2_mixed_bestmotifs_repl": (EXPERIMENTAL_PROJECT, MIXED_POP, "restR50BestMotifSubsetRankingFunction"),
    "armD2_mixed_restR50_repl": (EXPERIMENTAL_PROJECT, MIXED_POP, "restR50RankingFunction"),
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
           "-o", str(out_path.resolve())]
    if ranking_function:
        cmd += ["--ranking-function", ranking_function]
    cmd += [str(project_dir.resolve())]

    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    elapsed = time.time() - t0
    rank_line = [l for l in proc.stdout.splitlines() if "rank" in l or "ERR" in l]
    print(f"{arm_label} sel{idx}: elapsed={elapsed:.1f}s rc={proc.returncode} {rank_line[-1] if rank_line else proc.stdout[-300:]}", flush=True)
    if proc.returncode != 0:
        print("STDERR:", proc.stderr[-1000:])
        print("STDOUT tail:", proc.stdout[-1000:])
        return None
    return out_path


def main(n, generations=5, arms=None):
    arms = arms or list(ARM_CONFIGS.keys())
    for i in range(n):
        for arm in arms:
            project_dir, pop_path, ranking_function = ARM_CONFIGS[arm]
            run_one(arm, project_dir, pop_path, ranking_function, i, generations=generations)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    gens = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    arms_arg = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    main(n, gens, arms_arg)
