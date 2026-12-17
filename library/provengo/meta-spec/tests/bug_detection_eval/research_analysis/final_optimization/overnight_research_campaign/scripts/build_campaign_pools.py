"""Overnight campaign Part 4/9: build fresh, independent candidate pools from the Stage 3.7
validated shared population (natural traces + 10%-per-family generated B2/B3 variants), using the
exact same population-construction and random-draw mechanism Stage 3.7 validated empirically
(sampling_validation.py) -- reused here, not reimplemented. Pools are plain random draws; no
fault-specific trace is ever hand-inserted into an individual pool.

Writes N pool files (plain JSON arrays of 10 traces, matching the format select_all_functions.js
and evaluate_selected_ensemble_v4.py both expect) plus a provenance record of which origin
(natural / seeded_B2 / seeded_B3) each pool slot came from, so later analysis can honestly
attribute any detection to a seeded vs. naturally-arising opportunity.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S37_SCRIPTS = HERE.parents[1] / "full_15_fault_reassessment" / "scripts"
sys.path.insert(0, str(S37_SCRIPTS))
from sampling_validation import load_natural_population, build_population, draw_pools  # noqa: E402
from parameterized_trigger_generator import generate_batch  # noqa: E402

OUT_POOLS = HERE.parents[0] / "data" / "pools"
OUT_PROV = HERE.parents[0] / "data" / "pool_provenance.json"


def main():
    n_pools = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 777  # distinct from Stage 3.7's seed=42

    natural = load_natural_population()
    b3_base = json.loads((S37_SCRIPTS.parent / "data" / "b3_deferred_repair_candidate_trace.json").read_text())
    b2_base = json.loads((S37_SCRIPTS.parent / "data" / "b2_three_book_chain_candidate_trace.json").read_text())

    n_natural = len(natural)
    r = 0.10
    n_seeded_each = round((r * n_natural) / (1 - 2 * r))
    b2_variants = generate_batch(b2_base, n_seeded_each, seed_offset=5000, max_fillers=4)
    b3_variants = generate_batch(b3_base, n_seeded_each, seed_offset=6000, max_fillers=4)

    population = build_population(natural, b2_variants, b3_variants)
    print(f"population: {len(natural)} natural + {len(b2_variants)} seeded_B2 + {len(b3_variants)} seeded_B3 = {len(population)}")

    pools = draw_pools(population, n_pools, pool_size=10, seed=seed)

    OUT_POOLS.mkdir(parents=True, exist_ok=True)
    provenance = []
    for i, pool in enumerate(pools):
        trace_list = [item["trace"] for item in pool]
        origins = [item["origin"] for item in pool]
        pool_path = OUT_POOLS / f"pool_{i}.json"
        pool_path.write_text(json.dumps(trace_list), encoding="utf-8")
        provenance.append({
            "pool_index": i,
            "pool_file": str(pool_path.name),
            "origins": origins,
            "has_b2_opportunity": origins.count("seeded_B2") >= 1,
            "has_b3_opportunity": origins.count("seeded_B3") >= 1,
            "n_b2_seeded": origins.count("seeded_B2"),
            "n_b3_seeded": origins.count("seeded_B3"),
        })
        print(f"pool_{i}: {dict(natural=origins.count('natural'), seeded_B2=origins.count('seeded_B2'), seeded_B3=origins.count('seeded_B3'))}")

    OUT_PROV.write_text(json.dumps({
        "n_pools": n_pools, "seed": seed, "r_target": r,
        "n_natural_population": n_natural, "n_seeded_b2_population": len(b2_variants),
        "n_seeded_b3_population": len(b3_variants), "pools": provenance,
    }, indent=2), encoding="utf-8")
    print(f"\nWrote {n_pools} pools to {OUT_POOLS}, provenance to {OUT_PROV}")


if __name__ == "__main__":
    main()
