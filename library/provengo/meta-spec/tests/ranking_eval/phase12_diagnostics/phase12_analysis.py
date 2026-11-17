"""
Phase 12 -- Root Cause Analysis of the Existing MIN Ranking.

Pure offline diagnostic over the FROZEN Phase 11A (9 pools, 90 traces, M1-M4) and
Phase 11B (5 fresh pools, 50 traces, M1-M5) results. Does not touch the ranking,
CORE features, mutants, replay driver, or any existing artifact. No new traces,
no SUT execution.

Answers Questions 1-6 + Section 10 (counterfactuals) + Section 11 (A-G classification)
of the Phase 12 task.
"""
import json
import os
import re
import sys
import itertools

HERE = os.path.dirname(os.path.abspath(__file__))
RANKING_EVAL = os.path.normpath(os.path.join(HERE, ".."))
MUTATION_PILOT = os.path.normpath(os.path.join(RANKING_EVAL, "..", "mutation_pilot"))
COVERAGE_DIR = os.path.normpath(os.path.join(RANKING_EVAL, "..", "..", "..", "products", "coverage-experiments"))

sys.path.insert(0, RANKING_EVAL)
import ranking_core as rc  # noqa: E402

# ---------------------------------------------------------------------------
# Section 3: load + unify both detection matrices into one 14-pool view
# ---------------------------------------------------------------------------

with open(os.path.join(MUTATION_PILOT, "reports", "phase10b_detection_matrix.json")) as f:
    M10B = json.load(f)
with open(os.path.join(MUTATION_PILOT, "reports", "phase11b_detection_matrix.json")) as f:
    M11B = json.load(f)

FAMILIES_4 = {"F1_loan_exclusivity": ["M1"], "F2_deletion_guard": ["M2", "M3"], "F3_hold_multiplicity": ["M4"]}
FAMILIES_5 = dict(FAMILIES_4, F4_referential_integrity=["M5"])


class Pool:
    def __init__(self, pool_id, origin, mutants, families, rows):
        self.pool_id = pool_id
        self.origin = origin  # "11A" or "11B"
        self.mutants = mutants
        self.families = families
        self.rows = rows  # list of dict rows (trace_index -> row)
        self.traces = sorted(rows, key=lambda r: r["trace_index"])

    def trace(self, idx):
        for r in self.traces:
            if r["trace_index"] == idx:
                return r
        raise KeyError(idx)


def build_pools():
    pools = {}
    by_file_10b = {}
    for row in M10B["rows"]:
        by_file_10b.setdefault(row["trace_file"], []).append(row)
    for fn, rows in by_file_10b.items():
        pools[fn] = Pool(fn, "11A", ["M1", "M2", "M3", "M4"], FAMILIES_4, rows)

    by_file_11b = {}
    for row in M11B["rows"]:
        by_file_11b.setdefault(row["trace_file"], []).append(row)
    for fn, rows in by_file_11b.items():
        pools[fn] = Pool(fn, "11B", ["M1", "M2", "M3", "M4", "M5"], FAMILIES_5, rows)
    return pools


POOLS = build_pools()
assert len(POOLS) == 14, f"expected 14 pools, got {len(POOLS)}: {list(POOLS)}"

# verify pool sizes = 10 each, and every row has ground-truth + mutants keys
for pid, pool in POOLS.items():
    assert len(pool.traces) == 10, f"{pid} has {len(pool.traces)} traces, expected 10"
    for r in pool.traces:
        assert "ground_truth_state_features_observed" in r
        for m in pool.mutants:
            assert m in r["mutants"], f"{pid}#{r['trace_index']} missing {m}"

print(f"[Input verification] 14 pools confirmed, 10 traces each, mutant fields present for all rows.")
print(f"  11A pools (M1-M4): {sorted(p for p, pl in POOLS.items() if pl.origin == '11A')}")
print(f"  11B pools (M1-M5): {sorted(p for p, pl in POOLS.items() if pl.origin == '11B')}")


def core_counts_row(features_gt, core=rc.CORE_FEATURES):
    return {f: (1 if f in features_gt else 0) for f in core}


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


def families_detected(pool, mset):
    return {fam for fam, ms in pool.families.items() if any(m in mset for m in ms)}


def tiebreak_primary(combo):
    return sum(combo)


def all_combos(pool):
    return list(itertools.combinations(range(10), 5))


def select_by(pool, score_fn):
    best = None
    best_score = None
    best_tb = None
    for combo in all_combos(pool):
        score = score_fn(combo)
        tb = tiebreak_primary(combo)
        if best is None or score > best_score or (score == best_score and tb < best_tb):
            best, best_score, best_tb = combo, score, tb
    return best, best_score


def score_A(pool, combo):
    counts = ensemble_core_counts(pool, combo)
    return (L_vec(counts), B_val(pool, combo))


def score_B(pool, combo):
    return breadth_val(ensemble_core_counts(pool, combo))


def score_C(pool, combo):
    return total_repeated_val(ensemble_core_counts(pool, combo))


def score_E(pool, combo):
    return production_score(pool, combo)


RESULTS = {}

for pid, pool in sorted(POOLS.items()):
    combo_A, sc_A = select_by(pool, lambda c: score_A(pool, c))
    combo_B, sc_B = select_by(pool, lambda c: score_B(pool, c))
    combo_C, sc_C = select_by(pool, lambda c: score_C(pool, c))
    combo_E, sc_E = select_by(pool, lambda c: score_E(pool, c))

    RESULTS[pid] = {
        "pool": pool,
        "A": combo_A, "B": combo_B, "C": combo_C, "E": combo_E,
        "A_score": sc_A, "B_score": sc_B, "C_score": sc_C, "E_score": sc_E,
    }

print("\n[Setup] Selected ensembles computed for A/B/C/E across all 14 pools.")

# ---------------------------------------------------------------------------
# Question 1 (Section 4): MIN vs repetition -- same ensemble, or merely same detection?
# ---------------------------------------------------------------------------

q1_rows = []
for pid in sorted(POOLS):
    pool = POOLS[pid]
    A, C = RESULTS[pid]["A"], RESULTS[pid]["C"]
    same_ensemble = set(A) == set(C)
    detA = mutants_detected(pool, A)
    detC = mutants_detected(pool, C)
    famA = families_detected(pool, detA)
    famC = families_detected(pool, detC)
    same_detection = (famA == famC)
    if same_ensemble:
        cls = "identical_ensemble"
    elif same_detection:
        cls = "different_ensemble_identical_detection"
    else:
        cls = "different_ensemble_different_detection"
    q1_rows.append({
        "pool": pid, "class": cls,
        "A_traces": sorted(A), "C_traces": sorted(C),
        "intersection_size": len(set(A) & set(C)),
        "A_families": sorted(famA), "C_families": sorted(famC),
    })

print("\n=== Question 1: ensemble identity, MIN vs repetition ===")
counts = {}
for row in q1_rows:
    counts[row["class"]] = counts.get(row["class"], 0) + 1
    print(f"  {row['pool']:30s} {row['class']:38s} intersection={row['intersection_size']}/5  A={row['A_traces']} C={row['C_traces']}")
print("Summary:", counts)

# ---------------------------------------------------------------------------
# Question 2 (Section 5): saturation -- true ceiling vs achieved, exact enumeration
# ---------------------------------------------------------------------------

q2_rows = []
for pid in sorted(POOLS):
    pool = POOLS[pid]
    max_fam = 0
    best_combo_for_ceiling = None
    for combo in all_combos(pool):
        d = len(families_detected(pool, mutants_detected(pool, combo)))
        if d > max_fam:
            max_fam = d
            best_combo_for_ceiling = combo
    achieved = {}
    for method in ["A", "B", "C", "E"]:
        combo = RESULTS[pid][method]
        achieved[method] = len(families_detected(pool, mutants_detected(pool, combo)))
    q2_rows.append({
        "pool": pid, "n_families": len(pool.families), "ceiling": max_fam,
        "achieved": achieved, "ceiling_example_ensemble": sorted(best_combo_for_ceiling),
        "A_at_ceiling": achieved["A"] == max_fam,
    })

print("\n=== Question 2: detection saturation (exact enumeration, all C(10,5)=252 ensembles per pool) ===")
for row in q2_rows:
    print(f"  {row['pool']:30s} ceiling={row['ceiling']}/{row['n_families']}  A={row['achieved']['A']} B={row['achieved']['B']} C={row['achieved']['C']} E={row['achieved']['E']}  A_at_ceiling={row['A_at_ceiling']}")

n_at_ceiling = sum(1 for r in q2_rows if r["A_at_ceiling"])
print(f"A (MIN) reaches the pool's true ceiling in {n_at_ceiling}/14 pools.")

RESULTS_Q2 = {r["pool"]: r for r in q2_rows}

with open(os.path.join(HERE, "_checkpoint_q1_q2.json"), "w") as f:
    json.dump({"q1": q1_rows, "q2": q2_rows}, f, indent=2)
print("\nCheckpoint (Q1,Q2) written.")

# ---------------------------------------------------------------------------
# Question 3 (Section 6): actual ranking discrimination -- full score distributions,
# top-tier size, and rank agreement between A and C specifically.
# ---------------------------------------------------------------------------


def kendall_tau_b(rank_x, rank_y):
    """rank_x, rank_y: dict combo->score (comparable, same combos). Computes
    Kendall's tau-b over all C(252,2) pairs, correctly handling ties on either side
    (standard tau-b definition: concordant - discordant, normalized by
    sqrt((n0-n1)*(n0-n2)) where n1/n2 are tied-pair counts on each side)."""
    combos = list(rank_x.keys())
    n = len(combos)
    n0 = n * (n - 1) // 2
    concordant = discordant = tied_x = tied_y = tied_both = 0
    for i in range(n):
        xi, yi = rank_x[combos[i]], rank_y[combos[i]]
        for j in range(i + 1, n):
            xj, yj = rank_x[combos[j]], rank_y[combos[j]]
            dx = (xi > xj) - (xi < xj)
            dy = (yi > yj) - (yi < yj)
            if dx == 0 and dy == 0:
                tied_both += 1
            elif dx == 0:
                tied_x += 1
            elif dy == 0:
                tied_y += 1
            elif dx == dy:
                concordant += 1
            else:
                discordant += 1
    n1 = tied_x + tied_both  # pairs tied on x
    n2 = tied_y + tied_both  # pairs tied on y
    denom = ((n0 - n1) * (n0 - n2)) ** 0.5
    if denom == 0:
        return None
    return (concordant - discordant) / denom


q3_rows = []
for pid in sorted(POOLS):
    pool = POOLS[pid]
    combos = all_combos(pool)
    scores_A = {c: score_A(pool, c) for c in combos}
    scores_B = {c: score_B(pool, c) for c in combos}
    scores_C = {c: score_C(pool, c) for c in combos}
    scores_E = {c: score_E(pool, c) for c in combos}

    def tier_info(scores):
        best = max(scores.values())
        distinct = len(set(scores.values()))
        top_tier = sum(1 for v in scores.values() if v == best)
        return distinct, top_tier

    dA, tA = tier_info(scores_A)
    dB, tB = tier_info(scores_B)
    dC, tC = tier_info(scores_C)
    dE, tE = tier_info(scores_E)

    # Rank agreement A vs C: use a totally-ordered proxy for A's lexicographic tuple
    # (sort tuples, assign rank index) vs C's scalar sum -- tau-b handles ties on
    # both sides natively via comparison, so feed the tuples/scalars directly using
    # Python's native ordering (tuples compare lexicographically already).
    tau_AC = kendall_tau_b(scores_A, scores_C)
    # Top-k Jaccard: overlap of each method's full top-tied-tier set
    bestA = max(scores_A.values())
    bestC = max(scores_C.values())
    topA = {c for c, v in scores_A.items() if v == bestA}
    topC = {c for c, v in scores_C.items() if v == bestC}
    jacc_top_AC = len(topA & topC) / len(topA | topC)

    q3_rows.append({
        "pool": pid,
        "distinct_scores": {"A": dA, "B": dB, "C": dC, "E": dE},
        "top_tier_size": {"A": tA, "B": tB, "C": tC, "E": tE},
        "kendall_tau_b_A_vs_C": tau_AC,
        "top_tier_jaccard_A_vs_C": jacc_top_AC,
    })

print("\n=== Question 3: ranking discrimination (full score distribution, all 252 ensembles/pool) ===")
for row in q3_rows:
    print(f"  {row['pool']:30s} distinct(A,B,C,E)={row['distinct_scores']}  top_tier(A,B,C,E)={row['top_tier_size']}  "
          f"tau_b(A,C)={row['kendall_tau_b_A_vs_C']:.3f}  top_jaccard(A,C)={row['top_tier_jaccard_A_vs_C']:.3f}")

avg_tau = sum(r["kendall_tau_b_A_vs_C"] for r in q3_rows) / len(q3_rows)
print(f"\nMean Kendall tau-b (A vs C) across 14 pools: {avg_tau:.3f}  (1.0 = identical ordering, 0 = no association)")

with open(os.path.join(HERE, "_checkpoint_q3.json"), "w") as f:
    json.dump(q3_rows, f, indent=2)
print("Checkpoint (Q3) written.")

# ---------------------------------------------------------------------------
# Question 4 (Section 7): rare-feature collapse -- is a near-zero CORE feature
# mechanically the binding (first-position) constraint in L(E) for most ensembles?
# ---------------------------------------------------------------------------

q4_rows = []
for pid in sorted(POOLS):
    pool = POOLS[pid]
    pool_counts = {f: sum(1 for r in pool.traces if f in set(r["ground_truth_state_features_observed"])) for f in rc.CORE_FEATURES}
    rare = {f: c for f, c in pool_counts.items() if c <= 1}
    if not rare:
        continue
    combos = all_combos(pool)
    n_first_position_is_rare = 0
    for combo in combos:
        counts = ensemble_core_counts(pool, combo)
        Lv = sorted(counts[f] for f in rc.CORE_FEATURES)
        first_val = Lv[0]
        # which feature(s) achieve the minimum (first sorted position) for this ensemble
        min_features = [f for f in rc.CORE_FEATURES if counts[f] == first_val]
        if any(f in rare for f in min_features):
            n_first_position_is_rare += 1
    pct = n_first_position_is_rare / len(combos) * 100
    q4_rows.append({
        "pool": pid, "pool_counts": pool_counts, "rare_features": rare,
        "pct_ensembles_where_rare_feature_is_binding_min": round(pct, 1),
    })

print("\n=== Question 4: rare/absent CORE-feature bottleneck (mechanical check, exact enumeration) ===")
for row in q4_rows:
    print(f"  {row['pool']:30s} rare={row['rare_features']}  binding_in={row['pct_ensembles_where_rare_feature_is_binding_min']}% of 252 ensembles")

with open(os.path.join(HERE, "_checkpoint_q4.json"), "w") as f:
    json.dump(q4_rows, f, indent=2)
print("Checkpoint (Q4) written.")

# ---------------------------------------------------------------------------
# Question 6 (Section 9): mutant discrimination quality -- detection frequency,
# co-detection, unique detectors, near-universal detection within a pool.
# ---------------------------------------------------------------------------

print("\n=== Question 6: mutant/family discrimination quality ===")
all_mutants = ["M1", "M2", "M3", "M4", "M5"]
q6_mutant_freq = {m: {"detected": 0, "total_applicable": 0} for m in all_mutants}
for pid, pool in POOLS.items():
    for r in pool.traces:
        for m in pool.mutants:
            q6_mutant_freq[m]["total_applicable"] += 1
            if r["mutants"][m]["classification"] == "DETECTED":
                q6_mutant_freq[m]["detected"] += 1

for m in all_mutants:
    d, t = q6_mutant_freq[m]["detected"], q6_mutant_freq[m]["total_applicable"]
    print(f"  {m}: detected in {d}/{t} traces ({d/t*100:.1f}%)" if t else f"  {m}: not evaluated in this trace set")

# co-detection M2 vs M3 (same family, expected correlated)
both = onlyM2 = onlyM3 = neither = 0
for pid, pool in POOLS.items():
    for r in pool.traces:
        d2 = r["mutants"]["M2"]["classification"] == "DETECTED"
        d3 = r["mutants"]["M3"]["classification"] == "DETECTED"
        if d2 and d3:
            both += 1
        elif d2:
            onlyM2 += 1
        elif d3:
            onlyM3 += 1
        else:
            neither += 1
print(f"\nM2 vs M3 co-detection across all 90+50=140 trace instances: both={both} onlyM2={onlyM2} onlyM3={onlyM3} neither={neither}")

# per-pool: is each family's detection "near-universal" (most 5-trace ensembles detect it)?
q6_saturation = []
for pid in sorted(POOLS):
    pool = POOLS[pid]
    combos = all_combos(pool)
    per_family_rate = {}
    for fam in pool.families:
        n_detect = sum(1 for c in combos if fam in families_detected(pool, mutants_detected(pool, c)))
        per_family_rate[fam] = round(n_detect / len(combos) * 100, 1)
    # unique detector traces: a trace that is the ONLY one in its pool whose
    # individual-trace detection covers a given family
    unique_detectors = {}
    for fam, ms in pool.families.items():
        detectors = [r["trace_index"] for r in pool.traces if any(r["mutants"][m]["classification"] == "DETECTED" for m in ms)]
        unique_detectors[fam] = len(detectors)
    q6_saturation.append({"pool": pid, "pct_ensembles_detecting_family": per_family_rate, "n_detecting_traces_per_family": unique_detectors})

print("\nPer-pool % of all 252 ensembles that detect each family (near-universal if close to 100%):")
for row in q6_saturation:
    print(f"  {row['pool']:30s} {row['pct_ensembles_detecting_family']}  (n_detecting_traces={row['n_detecting_traces_per_family']})")

with open(os.path.join(HERE, "_checkpoint_q6.json"), "w") as f:
    json.dump({"mutant_freq": q6_mutant_freq, "M2_M3_co_detection": {"both": both, "onlyM2": onlyM2, "onlyM3": onlyM3, "neither": neither}, "saturation": q6_saturation}, f, indent=2)
print("Checkpoint (Q6) written.")

# ---------------------------------------------------------------------------
# Section 10: counterfactual examples -- for every pool where A didn't reach the
# pool's true ceiling (Q2), show one real ensemble that does, with its coverage
# vector and why A's lexicographic comparison ranked it lower.
# ---------------------------------------------------------------------------

print("\n=== Section 10: counterfactual examples (real ensembles, exact search) ===")
counterfactuals = []
for row in q2_rows:
    pid = row["pool"]
    pool = POOLS[pid]
    if row["A_at_ceiling"]:
        print(f"  {pid}: A already achieves this pool's ceiling ({row['ceiling']}/{row['n_families']}) -- no counterfactual exists.")
        continue
    ceiling = row["ceiling"]
    A_combo = RESULTS[pid]["A"]
    A_counts = ensemble_core_counts(pool, A_combo)
    A_fams = families_detected(pool, mutants_detected(pool, A_combo))
    # find a real ensemble achieving the ceiling
    best_alt = None
    for combo in all_combos(pool):
        d = families_detected(pool, mutants_detected(pool, combo))
        if len(d) == ceiling:
            best_alt = combo
            break
    alt_counts = ensemble_core_counts(pool, best_alt)
    alt_fams = families_detected(pool, mutants_detected(pool, best_alt))
    missed_by_A = alt_fams - A_fams
    rec = {
        "pool": pid, "ceiling": ceiling,
        "A_selected": sorted(A_combo), "A_core_counts": A_counts, "A_L": L_vec(A_counts), "A_families": sorted(A_fams),
        "counterfactual_selected": sorted(best_alt), "counterfactual_core_counts": alt_counts,
        "counterfactual_L": L_vec(alt_counts), "counterfactual_families": sorted(alt_fams),
        "families_missed_by_A": sorted(missed_by_A),
    }
    counterfactuals.append(rec)
    print(f"  {pid}: A achieves {len(A_fams)}/{row['n_families']} (ceiling={ceiling})")
    print(f"      A selected       {sorted(A_combo)}  L(E)={L_vec(A_counts)}  families={sorted(A_fams)}")
    print(f"      counterfactual   {sorted(best_alt)}  L(E)={L_vec(alt_counts)}  families={sorted(alt_fams)}  (misses nothing A gets: {alt_fams >= A_fams})")
    print(f"      families A misses that the counterfactual catches: {sorted(missed_by_A)}")
    print(f"      why A ranked it lower: counterfactual's L(E)={L_vec(alt_counts)} vs A's L(E)={L_vec(A_counts)} -- "
          f"{'counterfactual has a LOWER lexicographic tuple (A correctly prefers its own pick on the frozen criterion; the ceiling ensemble is simply not what lexicographic MIN optimizes for)' if L_vec(alt_counts) < L_vec(A_counts) else 'tuples incomparable/equal -- tie-break or scoring nuance'}")

with open(os.path.join(HERE, "_checkpoint_counterfactuals.json"), "w") as f:
    json.dump(counterfactuals, f, indent=2)
print("\nCheckpoint (counterfactuals) written.")

with open(os.path.join(HERE, "_checkpoint_all.json"), "w") as f:
    json.dump({
        "q1": q1_rows, "q2": q2_rows, "q3": q3_rows, "q4": q4_rows,
        "q6_mutant_freq": q6_mutant_freq,
        "q6_M2_M3": {"both": both, "onlyM2": onlyM2, "onlyM3": onlyM3, "neither": neither},
        "q6_saturation": q6_saturation,
        "counterfactuals": counterfactuals,
        "mean_tau_b_A_C": avg_tau,
    }, f, indent=2)
print("Full checkpoint written to _checkpoint_all.json")
