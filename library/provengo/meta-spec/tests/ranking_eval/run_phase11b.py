"""
Phase 11B - Independent Validation of the Existing (frozen, unmodified) MIN Ranking.

Uses 5 FRESH, independently-generated trace pools (phase11b_fresh_pool{1..5}.json,
replayed against the reference SUT and 5 mutants M1-M5 -- see
reports/phase11b_detection_matrix.json, produced by
../mutation_pilot/run_phase11b_batch.py). Selects ensembles from each pool using the
SAME frozen ranking methods/tiebreak as Phase 11A, THEN looks up already-measured
detection outcomes. The ranking formula itself is NOT changed, redesigned, or tuned
this phase.
"""
import json
import os
import random
import statistics

from ranking_core import L_vector, B_value, breadth, total_repeated  # noqa: F401
from ranking_core_11b import (
    load_traces, core_counts, production_marker_score, D_mutant, D_family,
    mutants_detected, families_detected, select_by, count_ties_at_top,
    all_ensembles, tiebreak_key_primary, tiebreak_key_alternative,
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
    d_mutants, d_families = [], []
    for _ in range(draws):
        combo = rng.choice(all_combos)
        d_mutants.append(D_mutant(combo))
        d_families.append(D_family(combo))
    return {
        "draws": draws, "seed": seed,
        "mean_D_mutant": statistics.mean(d_mutants), "stdev_D_mutant": statistics.pstdev(d_mutants),
        "min_D_mutant": min(d_mutants), "max_D_mutant": max(d_mutants),
        "mean_D_family": statistics.mean(d_families), "stdev_D_family": statistics.pstdev(d_families),
        "min_D_family": min(d_families), "max_D_family": max(d_families),
    }


def ensemble_summary(ensemble, score):
    return {
        "trace_ids": [f"{t.trace_file}#{t.trace_index}" for t in ensemble],
        "score": score if not isinstance(score, tuple) else (list(score[0]) + [score[1]] if isinstance(score[0], tuple) else list(score)),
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
    planned_pools = 5
    print(f"Planned fresh pools: {planned_pools}. Actually completed/loaded: {len(pool_names)}.")
    for pn in pool_names:
        n = len(traces_by_file[pn])
        assert n == 10, f"pool {pn} has {n} traces, expected 10"

    results = {
        "label": "PHASE 11B - INDEPENDENT REPLICATION (fresh trace pools, frozen ranking, frozen mutant set + 1 new family M5)",
        "planned_pool_count": planned_pools,
        "completed_pool_count": len(pool_names),
        "pools_loaded": pool_names,
        "config": {
            "CORE_FEATURES": CORE_FEATURES, "SECONDARY_FEATURE": SECONDARY_FEATURE,
            "PRODUCTION_FEATURES": PRODUCTION_FEATURES, "MUTANTS": MUTANTS, "FAMILIES": FAMILIES,
            "random_seed": RANDOM_SEED, "random_draws_per_pool": RANDOM_DRAWS_PER_POOL,
            "tiebreak_rule_primary": "lowest sum(trace_index)",
        },
    }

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

        ens_A_alt, _ = select_by(pool, score_A, tiebreak_key_alternative)
        ens_B_alt, _ = select_by(pool, score_B, tiebreak_key_alternative)
        ens_C_alt, _ = select_by(pool, score_C, tiebreak_key_alternative)
        ens_E_alt, _ = select_by(pool, score_E, tiebreak_key_alternative)

        ens_A_noB, _ = select_by(pool, lambda e: L_vector(e), tiebreak_key_primary)
        A_changes_without_B = (set(t.id for t in ens_A) != set(t.id for t in ens_A_noB))

        per_feature_counts = {f: sum(1 for t in pool if f in t.features_gt) for f in CORE_FEATURES}
        rare_features = [f for f, c in per_feature_counts.items() if c <= 1]

        pool_row = {
            "pool": pn, "pool_size": len(pool),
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
        results["pools"] = results.get("pools", {})
        results["pools"][pn] = pool_row
        per_pool_rows.append(pool_row)

    def agg(method_key):
        dm = [r["methods"][method_key]["D_mutant"] for r in per_pool_rows]
        df = [r["methods"][method_key]["D_family"] for r in per_pool_rows]
        return {"mean_D_mutant": statistics.mean(dm), "values_D_mutant": dm,
                "mean_D_family": statistics.mean(df), "values_D_family": df}

    agg_A, agg_B, agg_C, agg_E = agg("A_lex_min"), agg("B_breadth"), agg("C_total_repeated"), agg("E_production")
    agg_D_mutant = [r["methods"]["D_random"]["mean_D_mutant"] for r in per_pool_rows]
    agg_D_family = [r["methods"]["D_random"]["mean_D_family"] for r in per_pool_rows]

    def win_loss_tie(a_vals, b_vals):
        return {"A_wins": sum(1 for a, b in zip(a_vals, b_vals) if a > b),
                "ties": sum(1 for a, b in zip(a_vals, b_vals) if a == b),
                "A_losses": sum(1 for a, b in zip(a_vals, b_vals) if a < b)}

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

    # M1-excluded sensitivity (Phase 11B Section 17 - the most important check)
    def families_no_m1(ensemble_traces):
        ms = mutants_detected(ensemble_traces) - {"M1"}
        return {f for f, members in FAMILIES.items() if f != "F1_loan_exclusivity" and any(m in ms for m in members)}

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

    # M1-excluded aggregate win/loss (the decisive check, mirroring Phase 11A's finding)
    def agg_no_m1(key):
        dm = [r[key]["D_mutant_no_M1"] for r in no_m1_rows]
        df = [r[key]["D_family_no_M1"] for r in no_m1_rows]
        return dm, df

    dmA, dfA = agg_no_m1("A_lex_min")
    dmB, dfB = agg_no_m1("B_breadth")
    dmC, dfC = agg_no_m1("C_total_repeated")
    dmE, dfE = agg_no_m1("E_production")
    results["comparison_A_vs_baselines_M1_excluded"] = {
        "A_vs_B_mutant": win_loss_tie(dmA, dmB), "A_vs_C_mutant": win_loss_tie(dmA, dmC), "A_vs_E_mutant": win_loss_tie(dmA, dmE),
        "A_vs_B_family": win_loss_tie(dfA, dfB), "A_vs_C_family": win_loss_tie(dfA, dfC), "A_vs_E_family": win_loss_tie(dfA, dfE),
        "A_mean_D_mutant_no_M1": statistics.mean(dmA), "B_mean_D_mutant_no_M1": statistics.mean(dmB),
        "C_mean_D_mutant_no_M1": statistics.mean(dmC), "E_mean_D_mutant_no_M1": statistics.mean(dmE),
    }

    out_path = os.path.join(HERE, "reports", "phase11b_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    print("=" * 90)
    print(results["label"])
    print("=" * 90)
    print(f"{len(pool_names)} independent FRESH pools, 10 traces each, C(10,5)=252 ensembles enumerated per pool.")
    print()
    print(f"{'Pool':24s} {'A':>3s} {'B':>3s} {'C':>3s} {'E':>3s} {'D(mean)':>8s}  | ties A/B/C/E | mutants_A")
    for r in per_pool_rows:
        dm = r["methods"]["D_random"]["mean_D_mutant"]
        print(f"{r['pool']:24s} "
              f"{r['methods']['A_lex_min']['D_mutant']:>3d} "
              f"{r['methods']['B_breadth']['D_mutant']:>3d} "
              f"{r['methods']['C_total_repeated']['D_mutant']:>3d} "
              f"{r['methods']['E_production']['D_mutant']:>3d} "
              f"{dm:>8.3f}  | "
              f"{r['ties_at_top']['A']}/{r['ties_at_top']['B']}/{r['ties_at_top']['C']}/{r['ties_at_top']['E']} | "
              f"{r['methods']['A_lex_min']['mutants_detected']}")
    print()
    print(f"Mean D_mutant (0-{len(MUTANTS)}) across {len(pool_names)} pools (FULL mutant set, M1 included):")
    print(f"  A: {agg_A['mean_D_mutant']:.3f} {agg_A['values_D_mutant']}")
    print(f"  B: {agg_B['mean_D_mutant']:.3f} {agg_B['values_D_mutant']}")
    print(f"  C: {agg_C['mean_D_mutant']:.3f} {agg_C['values_D_mutant']}")
    print(f"  D: {statistics.mean(agg_D_mutant):.3f} (mean of per-pool means) {[round(x,3) for x in agg_D_mutant]}")
    print(f"  E: {agg_E['mean_D_mutant']:.3f} {agg_E['values_D_mutant']}")
    print()
    print("Paired win/tie/loss (A vs baseline), D_mutant, FULL set:")
    for k, v in comparison.items():
        if k.endswith("_mutant"):
            print(f"  {k}: {v}")
    print()
    print("*** M1-EXCLUDED sensitivity (the decisive check per Phase 11A's finding) ***")
    print(f"  A mean D_mutant_no_M1: {results['comparison_A_vs_baselines_M1_excluded']['A_mean_D_mutant_no_M1']:.3f}")
    print(f"  B mean D_mutant_no_M1: {results['comparison_A_vs_baselines_M1_excluded']['B_mean_D_mutant_no_M1']:.3f}")
    print(f"  C mean D_mutant_no_M1: {results['comparison_A_vs_baselines_M1_excluded']['C_mean_D_mutant_no_M1']:.3f}")
    print(f"  E mean D_mutant_no_M1: {results['comparison_A_vs_baselines_M1_excluded']['E_mean_D_mutant_no_M1']:.3f}")
    for k, v in results["comparison_A_vs_baselines_M1_excluded"].items():
        if k.endswith("_mutant") and isinstance(v, dict):
            print(f"  {k}: {v}")
    print()
    print("Sensitivity: did dropping B(E) secondary tiebreak ever change Method A's selection?")
    any_mattered = False
    for r in per_pool_rows:
        if r["sensitivity_B_value_mattered"]:
            print(f"  YES - pool {r['pool']}")
            any_mattered = True
    if not any_mattered:
        print(f"  NO - in all {len(pool_names)} pools, dropping B(E) made no difference to Method A's selection.")
    print()
    print("Rare/absent CORE features per pool (count<=1 of 10 traces):")
    for r in per_pool_rows:
        if r["rare_or_absent_core_features"]:
            print(f"  {r['pool']}: {r['rare_or_absent_core_features']} -> counts {[r['per_feature_counts_in_pool'][f] for f in r['rare_or_absent_core_features']]}")
    print()
    print(f"Full machine-readable report written to: {out_path}")


if __name__ == "__main__":
    main()
