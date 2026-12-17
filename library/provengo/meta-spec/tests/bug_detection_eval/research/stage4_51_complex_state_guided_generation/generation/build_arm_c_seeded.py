"""Stage 4.51 Arm C: fault-specific seeded generation.

Takes the 6 canonical seed traces (generation/seeded_traces/*_canonical_pool.json,
built by build_seed_traces.py and independently real-SUT-confirmed by
replay_and_detect.py) and produces diverse, non-identical variants using the
already-validated, generic `parameterized_trigger_generator.generate_variant`
(Stage 3.7) -- harmless GET filler insertion at random gaps, deterministic per
seed, preserving the exact validated trigger shape.

These are explicitly SEEDED traces: every trace here is a deliberately
engineered variant of a known fault-activating sequence. They must never be
presented as naturally-sampled traces (see arm_A / arm_B). Each pool carries a
sibling manifest with per-trace provenance (fault_id, generator seed).
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
EVAL_DIR = STAGE_DIR.parents[1]
POOLS_DIR = STAGE_DIR / "data" / "pools"

sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" /
                       "full_15_fault_reassessment" / "scripts"))
from parameterized_trigger_generator import generate_batch  # noqa: E402

FAULTS = ["b1", "b2", "b3", "b4", "b5", "b6"]
N_POOLS = 5
POOL_SIZE = 10
TOTAL = N_POOLS * POOL_SIZE  # 50


def load_seed(fault):
    p = HERE / "seeded_traces" / f"{fault}_canonical_pool.json"
    data = json.loads(p.read_text())
    # seeded_traces files are single-trace pools: [ [event, event, ...] ]
    assert isinstance(data, list) and len(data) == 1
    return data[0]


def main():
    seeds = {f: load_seed(f) for f in FAULTS}

    # Distribute TOTAL variants round-robin across the 6 faults so every fault
    # gets covered, without needing TOTAL to be a multiple of 6.
    assignments = []  # list of (fault, local_seed_index)
    counters = {f: 0 for f in FAULTS}
    i = 0
    while len(assignments) < TOTAL:
        f = FAULTS[i % len(FAULTS)]
        assignments.append((f, counters[f]))
        counters[f] += 1
        i += 1

    all_traces = []
    all_provenance = []
    for fault, local_idx in assignments:
        base = seeds[fault]
        # seed_offset spaced out per fault so B1's seed=0 and B2's seed=0 don't
        # collide in intent (they're independent RNG streams regardless, but
        # keeping offsets distinct avoids any accidental confusion when
        # reading logs).
        variant = generate_batch(base, 1, seed_offset=local_idx, max_fillers=4)[0]
        all_traces.append(variant)
        all_provenance.append({
            "arm": "C_seeded",
            "fault_id": fault.upper(),
            "generator_seed": local_idx,
            "source": f"generation/seeded_traces/{fault}_canonical_pool.json",
            "n_events": len(variant),
            "n_base_events": len(base),
        })

    POOLS_DIR.mkdir(parents=True, exist_ok=True)
    arm_c_dir = POOLS_DIR / "arm_C"
    arm_c_dir.mkdir(parents=True, exist_ok=True)

    for pool_idx in range(N_POOLS):
        start = pool_idx * POOL_SIZE
        end = start + POOL_SIZE
        pool_traces = all_traces[start:end]
        pool_prov = all_provenance[start:end]
        (arm_c_dir / f"pool_{pool_idx + 1}.json").write_text(
            json.dumps(pool_traces, indent=0))
        (arm_c_dir / f"pool_{pool_idx + 1}_manifest.json").write_text(
            json.dumps({
                "arm": "C_seeded",
                "label": "SEEDED fault-specific engineered traces (NOT natural samples)",
                "pool_index": pool_idx + 1,
                "traces": pool_prov,
            }, indent=2))

    fault_counts = {f: counters[f] for f in FAULTS}
    print("Arm C seeded generation complete.")
    print(f"Total traces: {len(all_traces)} across {N_POOLS} pools of {POOL_SIZE}")
    print(f"Per-fault counts: {fault_counts}")


if __name__ == "__main__":
    main()
