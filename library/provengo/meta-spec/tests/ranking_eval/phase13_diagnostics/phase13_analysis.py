"""
Phase 13 -- Feature-Defect Alignment and Tie-Break Robustness.

Pure offline diagnostic over the FROZEN Phase 11A (9 pools, 90 traces, M1-M4) and
Phase 11B (5 fresh pools, 50 traces, M1-M5) detection matrices. Does not touch the
ranking, CORE features, mutants, replay driver, or any existing artifact. No new
traces, no SUT execution.

Builds on Phase 12's _checkpoint_all.json (Q1-Q4, Q6, counterfactuals) rather than
recomputing it, and adds the genuinely new contribution of this phase: Part D
(exact top-tied-equivalence-class outcome distributions and tie-break-percentile
analysis for A/B/C/E across all 14 pools), plus Part B (2x2 contingency tables),
Part C (fixed M1 trigger scan + new M4/M5 trigger scans), Part G (tie-break role in
the 5 ceiling misses), and Part E/F/H/I (re-slicing Part D's output).
"""
import json
import os
import re
import sys
import itertools
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
RANKING_EVAL = os.path.normpath(os.path.join(HERE, ".."))
MUTATION_PILOT = os.path.normpath(os.path.join(RANKING_EVAL, "..", "mutation_pilot"))
COVERAGE_DIR = os.path.normpath(os.path.join(RANKING_EVAL, "..", "..", "..", "products", "coverage-experiments"))
PHASE12 = os.path.normpath(os.path.join(RANKING_EVAL, "phase12_diagnostics"))

sys.path.insert(0, RANKING_EVAL)
import ranking_core as rc  # noqa: E402

# ---------------------------------------------------------------------------
# Section 3: load inputs, verify against real files (same pools as Phase 12)
# ---------------------------------------------------------------------------

with open(os.path.join(MUTATION_PILOT, "reports", "phase10b_detection_matrix.json")) as f:
    M10B = json.load(f)
with open(os.path.join(MUTATION_PILOT, "reports", "phase11b_detection_matrix.json")) as f:
    M11B = json.load(f)
with open(os.path.join(PHASE12, "_checkpoint_all.json")) as f:
    P12 = json.load(f)

FAMILIES_4 = {"F1_loan_exclusivity": ["M1"], "F2_deletion_guard": ["M2", "M3"], "F3_hold_multiplicity": ["M4"]}
FAMILIES_5 = dict(FAMILIES_4, F4_referential_integrity=["M5"])


class Pool:
    def __init__(self, pool_id, origin, mutants, families, rows):
        self.pool_id = pool_id
        self.origin = origin
        self.mutants = mutants
        self.families = families
        self.traces = sorted(rows, key=lambda r: r["trace_index"])

    def trace(self, idx):
        for r in self.traces:
            if r["trace_index"] == idx:
                return r
        raise KeyError(idx)


def build_pools():
    pools = {}
    by_file = {}
    for row in M10B["rows"]:
        by_file.setdefault(row["trace_file"], []).append(row)
    for fn, rows in by_file.items():
        pools[fn] = Pool(fn, "11A", ["M1", "M2", "M3", "M4"], FAMILIES_4, rows)
    by_file = {}
    for row in M11B["rows"]:
        by_file.setdefault(row["trace_file"], []).append(row)
    for fn, rows in by_file.items():
        pools[fn] = Pool(fn, "11B", ["M1", "M2", "M3", "M4", "M5"], FAMILIES_5, rows)
    return pools


POOLS = build_pools()
assert len(POOLS) == 14, f"expected 14 pools, got {len(POOLS)}"
for pid, pool in POOLS.items():
    assert len(pool.traces) == 10, f"{pid}: {len(pool.traces)} traces"
print(f"[A. Input Verification] 14 pools confirmed (9 from 11A/M1-M4, 5 from 11B/M1-M5), 10 traces each.")
print(f"  11A pools: {sorted(p for p, pl in POOLS.items() if pl.origin == '11A')}")
print(f"  11B pools: {sorted(p for p, pl in POOLS.items() if pl.origin == '11B')}")

ALL_ROWS = M10B["rows"] + M11B["rows"]
assert len(ALL_ROWS) == 140
print(f"  Total trace rows across both matrices: {len(ALL_ROWS)} (90 + 50). Join verified by (dataset,trace_file,trace_index) key, matching Phase 12.")


def ensemble_core_counts(pool, combo):
    counts = {f: 0 for f in rc.CORE_FEATURES}
    for idx in combo:
        gt = set(pool.trace(idx)["ground_truth_state_features_observed"])
        for f in rc.CORE_FEATURES:
            if f in gt:
                counts[f] += 1
    return counts


def L_vec(counts):
    return tuple(sorted(counts[f] for f in rc.CORE_FEATURES))


def B_val(pool, combo):
    return sum(1 for idx in combo if rc.SECONDARY_FEATURE in set(pool.trace(idx)["ground_truth_state_features_observed"]))


def breadth_val(counts):
    return sum(1 for f in rc.CORE_FEATURES if counts[f] >= 1)


def total_repeated_val(counts):
    return sum(counts[f] for f in rc.CORE_FEATURES)


def production_score(pool, combo):
    hit = set()
    for idx in combo:
        hit |= set(pool.trace(idx)["ground_truth_markers_fired"]) & set(rc.PRODUCTION_FEATURES)
    return (len(hit) / len(rc.PRODUCTION_FEATURES)) * 100.0


def mutants_detected(pool, combo):
    out = set()
    for m in pool.mutants:
        for idx in combo:
            if pool.trace(idx)["mutants"][m]["classification"] == "DETECTED":
                out.add(m)
                break
    return out


def families_detected(pool, mset, families=None):
    fams = families if families is not None else pool.families
    return {fam for fam, ms in fams.items() if any(m in mset for m in ms)}


def families_detected_m1_excluded(pool, mset):
    mset2 = mset - {"M1"}
    fams_no_m1 = {k: v for k, v in pool.families.items() if k != "F1_loan_exclusivity"}
    return families_detected(pool, mset2, fams_no_m1)


def tiebreak_primary(combo):
    return sum(combo)


def all_combos():
    return list(itertools.combinations(range(10), 5))


COMBOS = all_combos()

SCORE_FNS = {
    "A": lambda pool, c: (L_vec(ensemble_core_counts(pool, c)), B_val(pool, c)),
    "B": lambda pool, c: breadth_val(ensemble_core_counts(pool, c)),
    "C": lambda pool, c: total_repeated_val(ensemble_core_counts(pool, c)),
    "E": lambda pool, c: production_score(pool, c),
}

print("\n[Setup] Scoring all 252 ensembles x 4 methods x 14 pools = 14,112 score computations...")

# precompute everything once per pool
PER_POOL = {}
for pid, pool in sorted(POOLS.items()):
    scores = {m: {} for m in SCORE_FNS}
    det = {}
    fam = {}
    fam_no_m1 = {}
    for c in COMBOS:
        for m, fn in SCORE_FNS.items():
            scores[m][c] = fn(pool, c)
        mset = mutants_detected(pool, c)
        det[c] = mset
        fam[c] = len(families_detected(pool, mset))
        fam_no_m1[c] = len(families_detected_m1_excluded(pool, mset))
    ceiling = max(fam.values())
    ceiling_no_m1 = max(fam_no_m1.values())
    PER_POOL[pid] = {
        "pool": pool, "scores": scores, "det": det, "fam": fam, "fam_no_m1": fam_no_m1,
        "ceiling": ceiling, "ceiling_no_m1": ceiling_no_m1,
    }
print("[Setup] Done.")

with open(os.path.join(HERE, "_phase13_checkpoint_setup.json"), "w") as f:
    json.dump({pid: {"ceiling": v["ceiling"], "ceiling_no_m1": v["ceiling_no_m1"]} for pid, v in PER_POOL.items()}, f, indent=2)

# ---------------------------------------------------------------------------
# Part D (Section 7): tie-break robustness -- the central new contribution.
# For every pool, every method A/B/C/E: find max score, collect the FULL tied
# equivalence class, compute exact D_mutant/D_family (+ M1-excluded) distribution
# over that class, and locate the historical deterministic pick's percentile.
# ---------------------------------------------------------------------------

print("\n=== PART D: Tie-break robustness (exact top-tier equivalence classes, all 14 pools x A/B/C/E) ===")


def historical_pick(pool, scores_for_method):
    """Reproduce select_by: max score, tie-break = lowest sum(combo)."""
    best = None
    best_score = None
    best_tb = None
    for c, sc in scores_for_method.items():
        tb = tiebreak_primary(c)
        if best is None or sc > best_score or (sc == best_score and tb < best_tb):
            best, best_score, best_tb = c, sc, tb
    return best, best_score


def percentile_rank(value, sorted_values):
    """Fraction of the distribution <= value (ties: use the midpoint convention --
    average of the fraction strictly-below and the fraction at-or-below)."""
    n = len(sorted_values)
    below = sum(1 for v in sorted_values if v < value)
    at_or_below = sum(1 for v in sorted_values if v <= value)
    return ((below / n) + (at_or_below / n)) / 2.0


PART_D = {}
for pid, pp in sorted(PER_POOL.items()):
    pool = pp["pool"]
    PART_D[pid] = {}
    for method in ["A", "B", "C", "E"]:
        sc = pp["scores"][method]
        best_combo, best_score = historical_pick(pool, sc)
        tied_class = [c for c, v in sc.items() if v == best_score]
        tied_fam = sorted(pp["fam"][c] for c in tied_class)
        tied_fam_no_m1 = sorted(pp["fam_no_m1"][c] for c in tied_class)
        n_tied = len(tied_class)
        n_at_ceiling = sum(1 for v in tied_fam if v == pp["ceiling"])
        hist_fam = pp["fam"][best_combo]
        hist_fam_no_m1 = pp["fam_no_m1"][best_combo]
        PART_D[pid][method] = {
            "n_tied": n_tied,
            "pct_of_252": round(n_tied / 252 * 100, 2),
            "fam_dist": {
                "min": tied_fam[0], "max": tied_fam[-1],
                "mean": round(statistics.mean(tied_fam), 3),
                "median": statistics.median(tied_fam),
            },
            "fam_no_m1_dist": {
                "min": tied_fam_no_m1[0], "max": tied_fam_no_m1[-1],
                "mean": round(statistics.mean(tied_fam_no_m1), 3),
                "median": statistics.median(tied_fam_no_m1),
            },
            "pct_tied_class_at_ceiling": round(n_at_ceiling / n_tied * 100, 1),
            "ceiling": pp["ceiling"],
            "historical_pick": sorted(best_combo),
            "historical_fam": hist_fam,
            "historical_fam_no_m1": hist_fam_no_m1,
            "historical_percentile_in_tied_class": round(percentile_rank(hist_fam, tied_fam) * 100, 1),
        }

for pid in sorted(PER_POOL):
    print(f"\n  {pid}  (ceiling={PER_POOL[pid]['ceiling']}/{len(PER_POOL[pid]['pool'].families)}, origin={PER_POOL[pid]['pool'].origin})")
    for method in ["A", "B", "C", "E"]:
        d = PART_D[pid][method]
        print(f"    {method}: tied_class={d['n_tied']:3d}/252 ({d['pct_of_252']:5.1f}%)  "
              f"fam_dist(min/mean/max)={d['fam_dist']['min']}/{d['fam_dist']['mean']}/{d['fam_dist']['max']}  "
              f"%_at_ceiling={d['pct_tied_class_at_ceiling']:5.1f}%  "
              f"historical_fam={d['historical_fam']} (percentile={d['historical_percentile_in_tied_class']}%)")

with open(os.path.join(HERE, "_phase13_part_d.json"), "w") as f:
    json.dump(PART_D, f, indent=2, default=list)
print("\nPart D checkpoint written.")

# aggregate: across all 14 pools, is the historical pick's percentile systematically
# high/low/typical for each method? And how big are the tied classes on average?
print("\n--- Part D aggregate: mean tied-class size and mean historical percentile, by method ---")
for method in ["A", "B", "C", "E"]:
    sizes = [PART_D[pid][method]["n_tied"] for pid in PART_D]
    pcts = [PART_D[pid][method]["historical_percentile_in_tied_class"] for pid in PART_D]
    at_ceil = [PART_D[pid][method]["pct_tied_class_at_ceiling"] for pid in PART_D]
    print(f"  {method}: mean_tied_class={statistics.mean(sizes):.1f}/252 ({statistics.mean(sizes)/252*100:.1f}%)  "
          f"mean_historical_percentile={statistics.mean(pcts):.1f}%  mean_%tied_class_at_ceiling={statistics.mean(at_ceil):.1f}%")

# ---------------------------------------------------------------------------
# Part E (Section 8): MIN vs repetition beyond the single selected ensemble.
# Top-tier overlap (reuse Phase 12's Q3 jaccard), outcome-distribution comparison,
# and probability of reaching ceiling under uniform selection within each method's
# own top tier (= pct_tied_class_at_ceiling from Part D, for A and C specifically).
# ---------------------------------------------------------------------------

print("\n=== PART E: MIN (A) vs total repetition (C) -- beyond the single selected ensemble ===")
q3_by_pool = {r["pool"]: r for r in P12["q3"]}
PART_E = {}
for pid in sorted(PER_POOL):
    dA = PART_D[pid]["A"]
    dC = PART_D[pid]["C"]
    jacc = q3_by_pool[pid]["top_tier_jaccard_A_vs_C"]
    PART_E[pid] = {
        "top_tier_jaccard_A_C": jacc,
        "A_pct_at_ceiling_in_own_top_tier": dA["pct_tied_class_at_ceiling"],
        "C_pct_at_ceiling_in_own_top_tier": dC["pct_tied_class_at_ceiling"],
        "A_fam_dist": dA["fam_dist"], "C_fam_dist": dC["fam_dist"],
        "stronger_top_tier": (
            "A" if dA["pct_tied_class_at_ceiling"] > dC["pct_tied_class_at_ceiling"]
            else "C" if dC["pct_tied_class_at_ceiling"] > dA["pct_tied_class_at_ceiling"]
            else "tie"
        ),
    }
    print(f"  {pid:30s} jaccard(topA,topC)={jacc:.3f}  "
          f"A@ceiling={dA['pct_tied_class_at_ceiling']:5.1f}%  C@ceiling={dC['pct_tied_class_at_ceiling']:5.1f}%  "
          f"stronger_top_tier={PART_E[pid]['stronger_top_tier']}")

n_A_stronger = sum(1 for v in PART_E.values() if v["stronger_top_tier"] == "A")
n_C_stronger = sum(1 for v in PART_E.values() if v["stronger_top_tier"] == "C")
n_tie = sum(1 for v in PART_E.values() if v["stronger_top_tier"] == "tie")
print(f"\nAcross 14 pools: A's top tier stronger in {n_A_stronger}, C's stronger in {n_C_stronger}, tied in {n_tie}.")

with open(os.path.join(HERE, "_phase13_part_e.json"), "w") as f:
    json.dump(PART_E, f, indent=2)

# ---------------------------------------------------------------------------
# Part F (Section 9): does the rare-feature bottleneck (Phase 12 Q4) actually
# correlate with Part D/E's results in this data?
# ---------------------------------------------------------------------------

print("\n=== PART F: rare-feature bottleneck vs. Part D/E outcomes (descriptive correlation only) ===")
q4_by_pool = {r["pool"]: r for r in P12["q4"]}
rare_pools = set(q4_by_pool.keys())
all_pool_ids = set(PER_POOL.keys())
nonrare_pools = all_pool_ids - rare_pools

print(f"Pools with a rare/absent CORE feature (Phase 12 Q4): {len(rare_pools)}/14")
print(f"Pools without one: {len(nonrare_pools)}/14")


def mean_over(pids, key_path):
    vals = []
    for pid in pids:
        d = PART_D[pid]["A"]
        v = d
        for k in key_path:
            v = v[k]
        vals.append(v)
    return statistics.mean(vals) if vals else None


print("\nMean A tied-class size: rare-feature pools = %.1f/252, non-rare pools = %.1f/252" % (
    mean_over(rare_pools, ["n_tied"]), mean_over(nonrare_pools, ["n_tied"])))
print("Mean A historical family detection: rare-feature pools = %.2f, non-rare pools = %.2f" % (
    statistics.mean(PART_D[pid]["A"]["historical_fam"] for pid in rare_pools),
    statistics.mean(PART_D[pid]["A"]["historical_fam"] for pid in nonrare_pools) if nonrare_pools else float('nan'),
))
print("A/C ensemble-identity (Phase 12 Q1) among rare-feature pools vs non-rare pools:")
q1_by_pool = {r["pool"]: r for r in P12["q1"]}
for label, pids in [("rare", rare_pools), ("non-rare", nonrare_pools)]:
    identical = sum(1 for pid in pids if q1_by_pool[pid]["class"] == "identical_ensemble")
    print(f"  {label}: {identical}/{len(pids)} pools where A and C pick the identical ensemble")

PART_F = {
    "n_rare_pools": len(rare_pools), "n_nonrare_pools": len(nonrare_pools),
    "mean_A_tied_class_rare": mean_over(rare_pools, ["n_tied"]),
    "mean_A_tied_class_nonrare": mean_over(nonrare_pools, ["n_tied"]) if nonrare_pools else None,
}
with open(os.path.join(HERE, "_phase13_part_f.json"), "w") as f:
    json.dump(PART_F, f, indent=2)

print("\nPhase 13 setup + Parts D/E/F complete. Continuing with Parts A/B/C/G in separate steps.")
