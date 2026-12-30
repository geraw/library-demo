"""Builds fixed, recorded-seed random candidate ensembles from a pool, for the random-selection
baseline (Section 10). Not conditioned on fault detection or favorable results -- drawn before
any fault replay happens, with the seed recorded here for reproducibility."""
import json
import random
import sys

pool_path, size, seed, out_path = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
pool = json.load(open(pool_path, encoding="utf-8"))
n = len(pool)
rng = random.Random(seed)
indices = sorted(rng.sample(range(n), size))
ensemble = [pool[i] for i in indices]
json.dump(ensemble, open(out_path, "w", encoding="utf-8"))
print(f"seed={seed} size={size} indices={indices} -> {out_path}")
