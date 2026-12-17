"""Stage 4.55 Part 7: repeated AUTOMATIC Provengo ensemble selections (genetic algorithm,
restR50RankingFunction), for Arm B (natural-only population) and Arm C (mixed 58-trace
population). No fault outcomes enter the selector -- it only sees coverage-derived scores. Each
selection's output is then real-SUT validated separately (see validate_cli_selected_ensemble.py).
"""
from __future__ import annotations
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
JAR = "C:/Program Files/Provengo/Provengo Cli/Provengo.uber.jar"
EXP_PROJECT = HERE / "experimental_project"

POPULATIONS = {
    "armB_natural": HERE / "data" / "candidate_population_natural_only_50.json",
    "armC_mixed": HERE / "data" / "candidate_population_mixed_58.json",
}


def run_one(arm, pop_path, idx):
    out_path = HERE / "data" / "repeated_selections" / f"{arm}_sel{idx}.json"
    out_path.parent.mkdir(exist_ok=True, parents=True)
    if out_path.exists():
        print(f"SKIP {arm} sel{idx}: already exists")
        return out_path
    cmd = ["java", "-jar", JAR, "ensemble", "-s", str(pop_path.resolve()), "--size", "5",
           "-a", "genetic", "--num-of-generations", "3", "--ranking-function", "restR50RankingFunction",
           "-o", str(out_path.resolve()), "."]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(EXP_PROJECT), capture_output=True, text=True, timeout=180)
    elapsed = time.time() - t0
    rank_line = [l for l in proc.stdout.splitlines() if "rank" in l]
    print(f"{arm} sel{idx}: elapsed={elapsed:.1f}s rc={proc.returncode} {rank_line[-1] if rank_line else proc.stdout[-300:]}")
    if proc.returncode != 0:
        print("STDERR:", proc.stderr[-1000:])
        return None
    return out_path


def main(n_per_arm=10):
    for arm, pop_path in POPULATIONS.items():
        for i in range(n_per_arm):
            run_one(arm, pop_path, i)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    main(n)
