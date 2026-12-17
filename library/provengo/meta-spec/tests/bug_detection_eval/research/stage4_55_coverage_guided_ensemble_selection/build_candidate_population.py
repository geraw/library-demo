"""Stage 4.55 Part 8: the exact union of available candidate traces from Stage 4.53/4.54 --
50 NATURAL (Arm A pools 1-5, 10 traces each) + 8 SEEDED variants (3 literature_v003, 3
netbox_gitea, 2 featurefuzz -- Stage 4.54's variant_builders.py, re-derived here not copied from
a cache, to keep provenance auditable). Writes ONE run-source-compatible JSON array (58 runs) for
the real `provengo ensemble -s` CLI, with every event carrying the top-level "name" field the CLI
requires (missing on hand-built synthetic traces; see Part 4's CLI-ingestion finding) -- the
official traces already carry it, unmodified.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(EVAL_DIR / "research" / "stage4_54_replicated_benchmark_optimization"))

from variant_builders import (  # noqa: E402
    build_literature_variant_1, build_literature_variant_2, build_literature_variant_3,
    build_netbox_variant_1, build_netbox_variant_2, build_netbox_variant_3_reordered,
    build_featurefuzz_variant_1, build_featurefuzz_variant_2,
)


def content_hash(events):
    return hashlib.sha256(json.dumps(events, sort_keys=True).encode()).hexdigest()[:16]


def with_names(events, label):
    out = []
    for i, e in enumerate(events):
        e2 = dict(e)
        e2["name"] = f"{label}_event_{i}"
        out.append(e2)
    return out


def main():
    population = []
    provenance = []
    hashes = []

    # 50 NATURAL traces -- already carry the CLI's required "name" field, unmodified.
    for i in range(1, 6):
        pool = json.loads((EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation"
                            / "data" / "pools" / "arm_a" / f"pool_{i}.json").read_text())
        for j, trace in enumerate(pool):
            population.append(trace)
            provenance.append(f"NATURAL_arm_a_pool_{i}_trace_{j}")
            hashes.append(content_hash(trace))

    # 8 SEEDED variants -- re-derived from Stage 4.54's own builders (not a manual re-assembly of
    # a known-winning ensemble: these are individual CANDIDATE traces entered into a population
    # the automatic selector will choose from, not a fixed 5-trace membership).
    seeded_builders = [
        ("SEEDED_literature_v1", build_literature_variant_1),
        ("SEEDED_literature_v2", build_literature_variant_2),
        ("SEEDED_literature_v3", build_literature_variant_3),
        ("SEEDED_netbox_v1", build_netbox_variant_1),
        ("SEEDED_netbox_v2", build_netbox_variant_2),
        ("SEEDED_netbox_v3_reordered", build_netbox_variant_3_reordered),
        ("SEEDED_featurefuzz_v1", build_featurefuzz_variant_1),
        ("SEEDED_featurefuzz_v2", build_featurefuzz_variant_2),
    ]
    for label, builder in seeded_builders:
        result = builder()
        events = with_names(result["events"], label)
        population.append(events)
        provenance.append(label)
        hashes.append(content_hash(result["events"]))  # hash of the ORIGINAL events (pre name-tag)

    assert len(hashes) == len(set(hashes)), "duplicate trace content detected in population"
    assert len(population) == 58, f"expected 58, got {len(population)}"

    out_dir = HERE / "data"
    out_dir.mkdir(exist_ok=True, parents=True)
    (out_dir / "candidate_population_mixed_58.json").write_text(json.dumps(population))
    (out_dir / "candidate_population_provenance.json").write_text(json.dumps(
        [{"index": i, "provenance": p, "hash": h, "length": len(population[i])}
         for i, (p, h) in enumerate(zip(provenance, hashes))], indent=2))

    # Natural-only (Arm A/B) population, for arms that must stay natural-only per Part 8.
    natural_only = [t for t, p in zip(population, provenance) if p.startswith("NATURAL_")]
    (out_dir / "candidate_population_natural_only_50.json").write_text(json.dumps(natural_only))

    print(f"Wrote {len(population)} traces (50 natural + 8 seeded) to candidate_population_mixed_58.json")
    print(f"Wrote {len(natural_only)} natural-only traces to candidate_population_natural_only_50.json")
    print("provenance breakdown:", {p.split('_')[0]: sum(1 for pp in provenance if pp.startswith(p.split('_')[0])) for p in set(pp.split('_')[0] for pp in provenance)})


if __name__ == "__main__":
    main()
