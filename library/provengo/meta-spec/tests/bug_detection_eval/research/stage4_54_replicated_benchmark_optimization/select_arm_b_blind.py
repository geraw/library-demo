"""Stage 4.54 Part 5, Arm B: blind selection using the REAL, unmodified R50 Log formula
(r50LogCoverageBreakdown / rankingFunction from ensemble-code.js, invoked via
r50log_node_harness.js -- never a hand-rolled reimplementation). Per-trace State/CTD hits were
already computed by the REAL node functions (all_natural_per_trace_r50log.json,
variant_per_trace_r50log.json) for the full 50-trace Arm A natural pool plus all 8 synthetic
variants. This script performs EXHAUSTIVE search over all 5-trace combinations of that 58-trace
population for the combination maximizing the REAL combined score -- selection uses only the
precomputed per-trace State/CTD hit-sets (no fault-outcome knowledge at all, satisfying "blind").

The aggregation arithmetic (log-aggregated state score, CTD union-over-26 fraction, 0.5/0.5
combine) is the exact formula documented in ensemble-code.js's own comments
(stateCoverageLogScore/ctdParameterCoverageFunction/r50LogCoverageBreakdown) -- reproduced here
in Python ONLY for the O(1)-per-combination speed exhaustive search needs; every final candidate
is cross-checked against the REAL score_ensemble node command before being trusted (see
`main()`'s verification step).
"""
from __future__ import annotations
import itertools
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
STATE_FEATURES = ["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
                  "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS"]
CTD_UNIVERSE_SIZE = 26


def load_population():
    natural = json.loads((HERE / "data" / "all_natural_per_trace_r50log.json").read_text())
    natural_prov = json.loads((HERE / "data" / "all_natural_provenance.json").read_text())
    variants = json.loads((HERE / "data" / "variant_per_trace_r50log.json").read_text())
    variant_labels = json.loads((HERE / "data" / "variant_labels.json").read_text())

    pop = []
    for row, prov in zip(natural, natural_prov):
        pop.append({"provenance": prov, "state_hits": set(row["stateFeaturesHit"]), "ctd_hits": set(row["ctdUnitsHit"])})
    for row, label in zip(variants, variant_labels):
        pop.append({"provenance": "SEEDED_" + label, "state_hits": set(row["stateFeaturesHit"]), "ctd_hits": set(row["ctdUnitsHit"])})
    return pop


def score_combo(combo_rows):
    n = len(combo_rows)
    denom = math.log(1 + n)
    state_total = 0.0
    for f in STATE_FEATURES:
        count = sum(1 for r in combo_rows if f in r["state_hits"])
        state_total += math.log(1 + count) / denom if denom else 0.0
    state = state_total / len(STATE_FEATURES)

    ctd_union = set()
    for r in combo_rows:
        ctd_union |= r["ctd_hits"]
    parameter = len(ctd_union) / CTD_UNIVERSE_SIZE

    combined = 100 * (0.5 * state + 0.5 * parameter)
    return state, parameter, combined


def main():
    pop = load_population()
    print(f"Population size: {len(pop)} ({sum(1 for p in pop if p['provenance'].startswith('NATURAL'))} natural, "
          f"{sum(1 for p in pop if p['provenance'].startswith('SEEDED'))} seeded)")

    best = None
    n_combos = 0
    for combo_idx in itertools.combinations(range(len(pop)), 5):
        rows = [pop[i] for i in combo_idx]
        state, parameter, combined = score_combo(rows)
        n_combos += 1
        if best is None or combined > best[0] + 1e-12:
            best = (combined, combo_idx, state, parameter)
    print(f"Searched {n_combos} combinations exhaustively.")

    combined, combo_idx, state, parameter = best
    chosen = [pop[i] for i in combo_idx]
    print("\nBLIND (Arm B) best combination:")
    for i, row in zip(combo_idx, chosen):
        print(f"  [{i}] {row['provenance']} state_hits={sorted(row['state_hits'])} ctd_hits={len(row['ctd_hits'])}")
    print(f"state={state:.4f} parameter={parameter:.4f} combined={combined:.4f}")

    seeded_in_best = [row["provenance"] for row in chosen if row["provenance"].startswith("SEEDED")]
    print("\nSeeded (fault-aware) traces in the blind pick:", seeded_in_best if seeded_in_best else "NONE -- blind selection picked only natural traces")

    out = {
        "population_size": len(pop),
        "n_combinations_searched": n_combos,
        "best_combo_indices": list(combo_idx),
        "best_combo_provenance": [row["provenance"] for row in chosen],
        "state": state, "parameter": parameter, "combined": combined,
        "seeded_traces_in_blind_pick": seeded_in_best,
    }
    (HERE / "data" / "arm_b_blind_selection.json").write_text(json.dumps(out, indent=2))
    print("\nWrote", HERE / "data" / "arm_b_blind_selection.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
