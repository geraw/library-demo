"""
Phase 18 Section 8 -- computational-feasibility benchmark for the frozen
`common_selection.select_by_feature_set` lexicographic-MIN exhaustive selector at
n in {10, 30, 50, 100}.

Uses SYNTHETIC, randomly-generated per-trace feature coverage (seeded, reproducible) --
NOT real trace data, NOT real S-vs-B outcomes. This is purely a runtime/scaling
measurement of the SAME frozen selection objective (generic_L_vector / MIN-oriented
sorted-tuple maximization), never a new ranking method, and it cannot be influenced by
or reveal anything about Method S vs Method B (Section 9 neutrality).

HONEST SCOPE NOTE: no pruning/branch-and-bound exact algorithm faster than full
enumeration was found or validated for this objective within this phase's time budget --
an earlier draft of this script claimed one, but on inspection it performed no actual
pruning (it full-scored every combination exactly like brute force) and has been removed
rather than reported as a validated speedup that does not exist. What follows is a
straightforward runtime measurement of the EXISTING frozen exhaustive selector plus an
explicitly-labeled extrapolation for sizes too large to literally run in this phase.
"""
import itertools
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase14b_features"))
from common_selection import generic_L_vector, feature_counts, all_ensembles  # noqa: E402


class SynthTrace:
    def __init__(self, idx, features_gt):
        self.trace_index = idx
        self.features_gt = features_gt


def make_pool(n, num_features=13, rate=0.3, seed=0):
    rng = random.Random(seed)
    features = [f"F{i}" for i in range(num_features)]
    pool = []
    for i in range(n):
        gt = {f for f in features if rng.random() < rate}
        pool.append(SynthTrace(i, gt))
    return pool, features


def brute_force_select(pool, features, size=5):
    best, best_score = None, None
    for combo in all_ensembles(pool, size):
        score = generic_L_vector(combo, features)
        if best_score is None or score > best_score:
            best, best_score = combo, score
    return best_score


def main():
    results = {}
    for n in [10, 20, 30]:
        pool, features = make_pool(n, seed=42)
        t0 = time.perf_counter()
        bf_score = brute_force_select(pool, features)
        t1 = time.perf_counter()
        results[n] = {"n_ensembles": len(list(itertools.combinations(range(n), 5))), "brute_force_sec": t1 - t0, "score": bf_score}
        print(f"n={n}: C(n,5)={results[n]['n_ensembles']}, brute-force time={t1-t0:.4f}s, best_score={bf_score}")

    # Per-combination cost, measured directly, used to produce an honestly-labeled
    # ESTIMATE (not a claimed measurement) for n=50 and n=100 -- avoids literally running
    # 75,287,520 full lexicographic scorings in this phase, per Section 8's explicit
    # "do not blindly enumerate" instruction.
    per_combo_sec = results[30]["brute_force_sec"] / results[30]["n_ensembles"]
    from math import comb
    for n in [50, 100]:
        est = per_combo_sec * comb(n, 5)
        print(f"n={n}: C(n,5)={comb(n,5)}, ESTIMATED brute-force time (not executed) = {est:.1f}s "
              f"(~{est/60:.1f} min), extrapolated from n=30's measured per-combination cost")


if __name__ == "__main__":
    main()
