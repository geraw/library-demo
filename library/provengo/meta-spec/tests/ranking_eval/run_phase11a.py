"""
Phase 11A - Offline Ranking Evaluation Against Measured Bug Detection.

RETROSPECTIVE EXPLORATORY EVALUATION. Not independent confirmation. Uses the
FROZEN Phase 10B detection matrix as input; selects ensembles from each of 9
independent 10-trace pools using 5 mutation-blind methods, THEN looks up
already-measured detection outcomes. Writes a machine-readable report to
reports/phase11a_results.json and prints the same data as text.
"""
import json
import os
import random
import statistics

from ranking_core import (
    load_traces, core_counts, L_vector, B_value, breadth, total_repeated,
    production_marker_score, D_mutant, D_family, mutants_detected,
    families_detected, select_by, count_ties_at_top, all_ensembles,
    tiebreak_key_primary, tiebreak_key_alternative,
    CORE_FEATURES, SECONDARY_FEATURE, PRODUCTION_FEATURES, MUTANTS, FAMILIES,
)

HERE = os.path.dirname(os.path.abspath(__file__))
RANDOM_SEED = 42
RANDOM_DRAWS_PER_POOL = 2000


def score_A(ensemble):
    return (L_vector(ensemble), B_value(ensemble))


def score_B(ensemble):
    return breadth(ensemble)


def score_C(ensemble):
    return total_repeated(ensemble)


def score_E(ensemble):
    return production_marker_score(ensemble)


def run_method_random(pool_traces, seed=RANDOM_SEED, draws=RANDOM_DRAWS_PER_POOL):
    rng = random.Random(seed)
    all_combos = list(all_ensembles(pool_traces, 5))
    d_mutants = []
    d_families = []
    for _ in range(draws):
        combo = rng.choice(all_combos)
        d_mutants.append(D_mutant(combo))
        d_families.append(D_family(combo))
    return {
        "draws": draws,
        "seed": seed,
        "mean_D_mutant": statistics.mean(d_mutants),
        "stdev_D_mutant": statistics.pstdev(d_mutants),
        "min_D_mutant": min(d_mutants),
        "max_D_mutant": max(d_mutants),
        "mean_D_family": statistics.mean(d_families),
        "stdev_D_family": statistics.pstdev(d_families),
        "min_D_family": min(d_families),
        "max_D_family": max(d_families),
    }


def ensemble_summary(ensemble, score):
    return {
        "trace_ids": [f"{t.trace_file}#{t.trace_index}" for t in ensemble],
        "score": score if not isinstance(score, tuple) else list(score[0]) + [score[1]] if isinstance(score[0], tuple) else list(score),
        "core_counts": core_counts(ensemble),
        "B_value": B_value(ensemble),
        "breadth": breadth(ensemble),
        "total_repeated": total_repeated(ensemble),
        "D_mutant": D_mutant(ensemble),
        "mutants_detected": sorted(mutants_detected(ensemble)),
        "D_family": D_family(ensemble),
        "families_detected": sorted(families_detected(ensemble)),
    }


def main():
    data, traces_by_file = load_traces()
    pool_names = sorted(traces_by_file.keys())
    assert len(pool_names) == 9, f"expected 9 independent pools, got {len(pool_names)}"
    for pn in pool_names:
        assert len(traces_by_file[pn]) == 10, f"pool {pn} has {len(traces_by_file[pn])} traces, expected 10"

    results = {"pools": {}, "config": {
        "CORE_FEATURES": CORE_FEATURES,
        "SECONDARY_FEATURE": SECONDARY_FEATURE,
        "PRODUCTION_FEATURES": PRODUCTION_FEATURES,
        "random_seed": RANDOM_SEED,
        "random_draws_per_pool": RANDOM_DRAWS_PER_POOL,
        "tiebreak_rule_primary": "lowest sum(trace_index)",
    }}

    per_pool_rows = []
    for pn in pool_names:
        pool = traces_by_file[pn]

        ens_A, sc_A = select_by(pool, score_A, tiebreak_key_primary)
        ens_B, sc_B = select_by(pool, score_B, tiebreak_key_primary)
        ens_C, sc_C = select_by(pool, score_C, tiebreak_key_primary)
        ens_E, sc_E = select_by(pool, score_E, tiebreak_key_primary)

        _, ties_A = count_ties_at_top(pool, score_A)
        _, ties_B = count_ties_at_top(pool, score_B)
        _, ties_C = count_ties_at_top(pool, score_C)
        _, ties_E = count_ties_at_top(pool, score_E)

        rand_stats = run_method_random(pool)

        # Sensitivity 15A: alternative tie-break
        ens_A_alt, _ = select_by(pool, score_A, tiebreak_key_alternative)
        ens_B_alt, _ = select_by(pool, score_B, tiebreak_key_alternative)
        ens_C_alt, _ = select_by(pool, score_C, tiebreak_key_alternative)
        ens_E_alt, _ = select_by(pool, score_E, tiebreak_key_alternative)

        # Sensitivity 15D: does dropping B(E) change Method A's selection?
        ens_A_noB, _ = select_by(pool, lambda e: L_vector(e), tiebreak_key_primary)
        A_changes_without_B = (set(t.id for t in ens_A) != set(t.id for t in ens_A_noB))

        # Sensitivity 15D: per-feature rarity in this pool
        per_feature_counts = {f: sum(1 for t in pool if f in t.features_gt) for f in CORE_FEATURES}
        rare_features = [f for f, c in per_feature_counts.items() if c <= 1]

        pool_row = {
            "pool": pn,
            "dataset": pool[0].dataset,
            "pool_size": len(pool),
            "per_feature_counts_in_pool": per_feature_counts,
            "rare_or_absent_core_features": rare_features,
            "methods": {
                "A_lex_min": ensemble_summary(ens_A, sc_A),
                "B_breadth": ensemble_summary(ens_B, sc_B),
                "C_total_repeated": ensemble_summary(ens_C, sc_C),
                "E_production": ensemble_summary(ens_E, sc_E),
                "D_random": rand_stats,
            },
            "ties_at_top": {"A": ties_A, "B": ties_B, "C": ties_C, "E": ties_E},
            "sensitivity_alt_tiebreak": {
                "A_same_as_primary": set(t.id for t in ens_A) == set(t.id for t in ens_A_alt),
                "B_same_as_primary": set(t.id for t in ens_B) == set(t.id for t in ens_B_alt),
                "C_same_as_primary": set(t.id for t in ens_C) == set(t.id for t in ens_C_alt),
                "E_same_as_primary": set(t.id for t in ens_E) == set(t.id for t in ens_E_alt),
            },
            "sensitivity_B_value_mattered": A_changes_without_B,
        }
        results["pools"][pn] = pool_row
        per_pool_rows.append(pool_row)

    # Aggregate
    def agg(method_key):
        dm = [r["methods"][method_key]["D_mutant"] for r in per_pool_rows]
        df = [r["methods"][method_key]["D_family"] for r in per_pool_rows]
        return {
            "mean_D_mutant": statistics.mean(dm), "values_D_mutant": dm,
            "mean_D_family": statistics.mean(df), "values_D_family": df,
        }

    agg_A, agg_B, agg_C, agg_E = agg("A_lex_min"), agg("B_breadth"), agg("C_total_repeated"), agg("E_production")
    agg_D_mutant = [r["methods"]["D_random"]["mean_D_mutant"] for r in per_pool_rows]
    agg_D_family = [r["methods"]["D_random"]["mean_D_family"] for r in per_pool_rows]

    def win_loss_tie(a_vals, b_vals):
        wins = sum(1 for a, b in zip(a_vals, b_vals) if a > b)
        ties = sum(1 for a, b in zip(a_vals, b_vals) if a == b)
        losses = sum(1 for a, b in zip(a_vals, b_vals) if a < b)
        return {"A_wins": wins, "ties": ties, "A_losses": losses}

    comparison = {
        "A_vs_B_mutant": win_loss_tie(agg_A["values_D_mutant"], agg_B["values_D_mutant"]),
        "A_vs_C_mutant": win_loss_tie(agg_A["values_D_mutant"], agg_C["values_D_mutant"]),
        "A_vs_D_mutant": win_loss_tie(agg_A["values_D_mutant"], agg_D_mutant),
        "A_vs_E_mutant": win_loss_tie(agg_A["values_D_mutant"], agg_E["values_D_mutant"]),
        "A_vs_B_family": win_loss_tie(agg_A["values_D_family"], agg_B["values_D_family"]),
        "A_vs_C_family": win_loss_tie(agg_A["values_D_family"], agg_C["values_D_family"]),
        "A_vs_D_family": win_loss_tie(agg_A["values_D_family"], agg_D_family),
        "A_vs_E_family": win_loss_tie(agg_A["values_D_family"], agg_E["values_D_family"]),
    }

    # Sensitivity 15C: exclude M1 entirely
    def families_no_m1(ensemble_traces):
        ms = mutants_detected(ensemble_traces) - {"M1"}
        fam = {f for f, members in FAMILIES.items() if f != "F1_loan_exclusivity" and any(m in ms for m in members)}
        return fam

    no_m1_rows = []
    for pn in pool_names:
        pool = traces_by_file[pn]
        row = results["pools"][pn]
        per_method = {}
        for key in ["A_lex_min", "B_breadth", "C_total_repeated", "E_production"]:
            ids = row["methods"][key]["trace_ids"]
            ens = [t for t in pool if f"{t.trace_file}#{t.trace_index}" in ids]
            ms = mutants_detected(ens) - {"M1"}
            fams = families_no_m1(ens)
            per_method[key] = {"D_mutant_no_M1": len(ms), "D_family_no_M1": len(fams)}
        no_m1_rows.append({"pool": pn, **per_method})

    results["aggregate"] = {
        "A_lex_min": agg_A, "B_breadth": agg_B, "C_total_repeated": agg_C, "E_production": agg_E,
        "D_random_mean_of_pool_means_D_mutant": statistics.mean(agg_D_mutant),
        "D_random_mean_of_pool_means_D_family": statistics.mean(agg_D_family),
        "D_random_per_pool_D_mutant": agg_D_mutant,
        "D_random_per_pool_D_family": agg_D_family,
    }
    results["comparison_A_vs_baselines"] = comparison
    results["sensitivity_exclude_M1"] = no_m1_rows

    out_path = os.path.join(HERE, "reports", "phase11a_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    # ---- Print a readable summary ----
    print("=" * 78)
    print("PHASE 11A - RETROSPECTIVE EXPLORATORY EVALUATION")
    print("=" * 78)
    print(f"9 independent pools, 10 traces each, C(10,5)=252 ensembles enumerated per pool.")
    print()
    print(f"{'Pool':28s} {'A':>3s} {'B':>3s} {'C':>3s} {'E':>3s} {'D(mean)':>8s}  | ties A/B/C/E")
    for r in per_pool_rows:
        dm = r["methods"]["D_random"]["mean_D_mutant"]
        print(f"{r['pool']:28s} "
              f"{r['methods']['A_lex_min']['D_mutant']:>3d} "
              f"{r['methods']['B_breadth']['D_mutant']:>3d} "
              f"{r['methods']['C_total_repeated']['D_mutant']:>3d} "
              f"{r['methods']['E_production']['D_mutant']:>3d} "
              f"{dm:>8.3f}  | "
              f"{r['ties_at_top']['A']}/{r['ties_at_top']['B']}/{r['ties_at_top']['C']}/{r['ties_at_top']['E']}")
    print()
    print("Mean D_mutant (0-4) across 9 pools:")
    print(f"  A (lex MIN, frozen Phase 5.1)      : {agg_A['mean_D_mutant']:.3f}  values={agg_A['values_D_mutant']}")
    print(f"  B (breadth only)                   : {agg_B['mean_D_mutant']:.3f}  values={agg_B['values_D_mutant']}")
    print(f"  C (total repeated)                 : {agg_C['mean_D_mutant']:.3f}  values={agg_C['values_D_mutant']}")
    print(f"  D (random, mean of 2000 draws/pool): {statistics.mean(agg_D_mutant):.3f}  per-pool-means={[round(x,3) for x in agg_D_mutant]}")
    print(f"  E (current production, 6-feature)  : {agg_E['mean_D_mutant']:.3f}  values={agg_E['values_D_mutant']}")
    print()
    print("Mean D_family (0-3) across 9 pools:")
    print(f"  A: {agg_A['mean_D_family']:.3f}  B: {agg_B['mean_D_family']:.3f}  C: {agg_C['mean_D_family']:.3f}  "
          f"D: {statistics.mean(agg_D_family):.3f}  E: {agg_E['mean_D_family']:.3f}")
    print()
    print("Paired win/tie/loss (A vs baseline), D_mutant metric:")
    for k, v in comparison.items():
        if k.endswith("_mutant"):
            print(f"  {k}: {v}")
    print()
    print("Sensitivity 15D: did dropping B(E) secondary tiebreak ever change Method A's selection?")
    for r in per_pool_rows:
        if r["sensitivity_B_value_mattered"]:
            print(f"  YES - pool {r['pool']}")
    if not any(r["sensitivity_B_value_mattered"] for r in per_pool_rows):
        print("  NO - in all 9 pools, dropping B(E) made no difference to Method A's selection.")
    print()
    print("Rare/absent CORE features per pool (count<=1 of 10 traces):")
    for r in per_pool_rows:
        if r["rare_or_absent_core_features"]:
            print(f"  {r['pool']}: {r['rare_or_absent_core_features']} -> counts {[r['per_feature_counts_in_pool'][f] for f in r['rare_or_absent_core_features']]}")
    print()
    print(f"Full machine-readable report written to: {out_path}")


if __name__ == "__main__":
    main()
