"""Stage 4.56 Arm F: uniformly random five-trace memberships from the SAME frozen populations
used by the automatic arms -- a control only, never presented as Provengo Genetic selection.
No outcome information is used (indices are drawn uniformly at random)."""
from __future__ import annotations
import json
import random
from pathlib import Path

HERE = Path(__file__).parent
POP_DIR = HERE.parents[0] / "stage4_55_coverage_guided_ensemble_selection" / "data"


def main(n_natural=8, n_mixed=10, seed=4056):
    rng = random.Random(seed)
    natural = json.loads((POP_DIR / "candidate_population_natural_only_50.json").read_text())
    mixed = json.loads((POP_DIR / "candidate_population_mixed_58.json").read_text())

    out_dir = HERE / "data" / "random_baseline"
    out_dir.mkdir(exist_ok=True, parents=True)

    for label, pop, n in [("armF_random_natural", natural, n_natural), ("armF_random_mixed", mixed, n_mixed)]:
        for i in range(n):
            out_path = out_dir / f"{label}_sel{i}.json"
            if out_path.exists():
                continue
            idxs = rng.sample(range(len(pop)), 5)
            ensemble = [pop[j] for j in idxs]
            out_path.write_text(json.dumps(ensemble))
            print(f"{label} sel{i}: indices={idxs}")


if __name__ == "__main__":
    main()
