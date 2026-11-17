"""Phase 11A - supplementary sensitivity computations (alt tie-break win/loss
recount, per-mutant detection breakdown). Reads the same frozen inputs as
run_phase11a.py; writes nothing new to the SUT/trace pool, purely derived
from already-computed data."""
import json
import os
import statistics

from ranking_core import (
    load_traces, L_vector, B_value, breadth, total_repeated,
    production_marker_score, D_mutant, D_family, mutants_detected,
    select_by, tiebreak_key_alternative, MUTANTS,
)

HERE = os.path.dirname(os.path.abspath(__file__))


def score_A(e):
    return (L_vector(e), B_value(e))


def main():
    _, traces_by_file = load_traces()
    pool_names = sorted(traces_by_file.keys())

    # Alt-tiebreak win/loss recount
    agg_alt = {"A": [], "B": [], "C": [], "E": []}
    per_mutant_table = []
    for pn in pool_names:
        pool = traces_by_file[pn]
        ens_A, _ = select_by(pool, score_A, tiebreak_key_alternative)
        ens_B, _ = select_by(pool, breadth, tiebreak_key_alternative)
        ens_C, _ = select_by(pool, total_repeated, tiebreak_key_alternative)
        ens_E, _ = select_by(pool, production_marker_score, tiebreak_key_alternative)
        agg_alt["A"].append(D_mutant(ens_A))
        agg_alt["B"].append(D_mutant(ens_B))
        agg_alt["C"].append(D_mutant(ens_C))
        agg_alt["E"].append(D_mutant(ens_E))

        ens_A_primary, _ = select_by(pool, score_A)
        row = {"pool": pn}
        for m in MUTANTS:
            row[m] = any(t.mutant_detected[m] for t in ens_A_primary)
        per_mutant_table.append(row)

    def wlt(a, b):
        return {
            "A_wins": sum(1 for x, y in zip(a, b) if x > y),
            "ties": sum(1 for x, y in zip(a, b) if x == y),
            "A_losses": sum(1 for x, y in zip(a, b) if x < y),
        }

    print("Alt-tiebreak win/loss recount (D_mutant):")
    print("  A_vs_B:", wlt(agg_alt["A"], agg_alt["B"]))
    print("  A_vs_C:", wlt(agg_alt["A"], agg_alt["C"]))
    print("  A_vs_E:", wlt(agg_alt["A"], agg_alt["E"]))
    print("  A values under alt tiebreak:", agg_alt["A"])
    print()
    print("Per-mutant detection by Method A's primary-tiebreak selection, per pool:")
    for row in per_mutant_table:
        print(" ", row)
    m1_count = sum(1 for row in per_mutant_table if row["M1"])
    print(f"\nMethod A's selected ensemble detects M1 in {m1_count}/9 pools.")

    out = {"alt_tiebreak_values": agg_alt, "alt_tiebreak_wlt": {
        "A_vs_B": wlt(agg_alt["A"], agg_alt["B"]),
        "A_vs_C": wlt(agg_alt["A"], agg_alt["C"]),
        "A_vs_E": wlt(agg_alt["A"], agg_alt["E"]),
    }, "per_mutant_by_pool_methodA": per_mutant_table}
    with open(os.path.join(HERE, "reports", "phase11a_sensitivity_supplement.json"), "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
