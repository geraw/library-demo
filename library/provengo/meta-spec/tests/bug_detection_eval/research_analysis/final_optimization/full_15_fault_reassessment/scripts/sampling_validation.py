"""Stage 3.7, decision 2/7/8: empirically validate the proposed 10%-per-fault-family seeding ratio.
Builds ONE shared population (natural traces already on disk + generated B2/B3 variants), draws
several independent (without-replacement) pools of size 10 from it, and measures real per-pool
occurrence rate, duplicate/overlap rate, and cross-pool independence -- never manually inserts a
seeded trace into any individual pool; pools are plain random draws from the shared population,
exactly as the user's approved methodology requires. No live SUT run here (that's already done,
Stage 3/3.6); this is the population/pool-construction mechanics only."""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from parameterized_trigger_generator import generate_batch  # noqa: E402

NATURAL_POOL_SOURCES = [
    HERE.parents[1] / "phase_6_final_state_validation" / "data" / "pools_p6" / f"pool_{i}.json"
    for i in range(0, 15)
]


def load_natural_population():
    traces = []
    for p in NATURAL_POOL_SOURCES:
        if p.exists():
            traces.extend(json.loads(p.read_text(encoding="utf-8")))
    return traces


def build_population(natural, b2_variants, b3_variants):
    pop = []
    for t in natural:
        pop.append({"origin": "natural", "trace": t})
    for t in b2_variants:
        pop.append({"origin": "seeded_B2", "trace": t})
    for t in b3_variants:
        pop.append({"origin": "seeded_B3", "trace": t})
    return pop


def draw_pools(population, n_pools, pool_size, seed):
    """Each pool is an independent simple-random-sample WITHOUT replacement from the full
    population (the population itself is NOT consumed across pools -- each pool draw starts from
    the same full population, matching 'generate fresh independent pools randomly from that
    shared population', not a without-replacement partition of it)."""
    rng = random.Random(seed)
    pools = []
    for i in range(n_pools):
        pools.append(rng.sample(population, pool_size))
    return pools


def main():
    natural = load_natural_population()
    b2_base = json.loads((HERE.parent / "data" / "b2_three_book_chain_candidate_trace.json").read_text())
    b3_base = json.loads((HERE.parent / "data" / "b3_deferred_repair_candidate_trace.json").read_text())

    n_natural = len(natural)
    # r = 10% per fault family -> n_seeded_per_fault = r/(1-2r) * n_natural solves
    # n_seeded / (n_natural + 2*n_seeded) = r for each fault family's share of the total population.
    r = 0.10
    n_seeded_each = round((r * n_natural) / (1 - 2 * r))
    b2_variants = generate_batch(b2_base, n_seeded_each, seed_offset=1000, max_fillers=4)
    b3_variants = generate_batch(b3_base, n_seeded_each, seed_offset=2000, max_fillers=4)

    population = build_population(natural, b2_variants, b3_variants)
    actual_r_b2 = len(b2_variants) / len(population)
    actual_r_b3 = len(b3_variants) / len(population)

    n_pools, pool_size = 500, 10
    pools = draw_pools(population, n_pools, pool_size, seed=42)

    per_pool_stats = []
    for i, pool in enumerate(pools):
        origins = [item["origin"] for item in pool]
        per_pool_stats.append({
            "pool_index": i,
            "n_b2_seeded": origins.count("seeded_B2"),
            "n_b3_seeded": origins.count("seeded_B3"),
            "n_natural": origins.count("natural"),
            "has_b2_opportunity": origins.count("seeded_B2") >= 1,
            "has_b3_opportunity": origins.count("seeded_B3") >= 1,
        })

    pools_with_b2 = sum(1 for p in per_pool_stats if p["has_b2_opportunity"])
    pools_with_b3 = sum(1 for p in per_pool_stats if p["has_b3_opportunity"])

    # Cross-pool independence check: since each pool is drawn independently from the SAME
    # population, pools CAN share individual traces (if a trace is drawn into pool A it is not
    # removed from the population before pool B is drawn) -- measure the real overlap rate so this
    # is disclosed numerically, not asserted.
    pool_trace_ids = [set(id(item["trace"]) for item in pool) for pool in pools]
    overlaps = []
    for i in range(len(pool_trace_ids)):
        for j in range(i + 1, len(pool_trace_ids)):
            shared = len(pool_trace_ids[i] & pool_trace_ids[j])
            if shared:
                overlaps.append({"pool_i": i, "pool_j": j, "shared_traces": shared})

    result = {
        "n_natural_traces_in_population": n_natural,
        "requested_r_per_fault_family": r,
        "n_seeded_each_fault_family": n_seeded_each,
        "actual_r_b2": actual_r_b2,
        "actual_r_b3": actual_r_b3,
        "population_size": len(population),
        "n_pools_drawn": n_pools,
        "pool_size": pool_size,
        "pools_with_at_least_one_b2_opportunity": pools_with_b2,
        "pools_with_at_least_one_b3_opportunity": pools_with_b3,
        "empirical_P_pool_has_b2_opportunity": pools_with_b2 / n_pools,
        "empirical_P_pool_has_b3_opportunity": pools_with_b3 / n_pools,
        "theoretical_P_approx": 1 - (1 - r) ** pool_size,
        "cross_pool_trace_sharing_events": len(overlaps),
        "cross_pool_sharing_examples": overlaps[:5],
        "per_pool_stats": per_pool_stats,
        "generator_duplicate_rate_b2": 1 - len(set(json.dumps(t, sort_keys=True) for t in b2_variants)) / len(b2_variants),
        "generator_duplicate_rate_b3": 1 - len(set(json.dumps(t, sort_keys=True) for t in b3_variants)) / len(b3_variants),
    }
    out = HERE.parent / "data" / "stage_3_7_sampling_statistics.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("per_pool_stats", "cross_pool_sharing_examples")}, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
