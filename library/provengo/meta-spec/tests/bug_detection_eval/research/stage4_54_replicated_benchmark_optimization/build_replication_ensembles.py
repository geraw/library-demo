"""Stage 4.54 Part 6: build >=10 distinct, frozen 5-trace ensemble memberships for replication,
preferring different parameterized trigger VARIANTS (per Part 6's explicit instruction) over
repeatedly evaluating the identical three Stage 4.53 super-traces with only different filler.

Each of the 3 families now has 3 variants (v1 = Stage 4.53's own canonical trace, v2/v3 = new,
offline- and real-SUT-validated this stage). Ensembles are built as a one-factor-at-a-time sweep
over family-variant choice (holding the other two families at v1), plus an all-v2 and all-v3
combo, plus the original Stage 4.53 Arm C membership itself as ensemble #0 (the reference point).
Natural filler traces are varied too (not held constant), but every ensemble's PRIMARY source of
distinctness is which super-trace VARIANT occupies each family slot, not which filler trace was
picked.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(HERE))

from variant_builders import (  # noqa: E402
    build_literature_variant_1, build_literature_variant_2, build_literature_variant_3,
    build_netbox_variant_1, build_netbox_variant_2, build_netbox_variant_3_reordered,
    build_featurefuzz_variant_1, build_featurefuzz_variant_2,
)

LIT = {"v1": build_literature_variant_1, "v2": build_literature_variant_2, "v3": build_literature_variant_3}
NET = {"v1": build_netbox_variant_1, "v2": build_netbox_variant_2, "v3": build_netbox_variant_3_reordered}
FF = {"v1": build_featurefuzz_variant_1, "v2": build_featurefuzz_variant_2}  # only 2 variants exist


def _hash(events):
    return hashlib.sha256(json.dumps(events, sort_keys=True).encode()).hexdigest()[:16]


def load_natural_pairs():
    """5 distinct natural-trace filler pairs, one per Arm A pool file, to vary filler across
    ensembles without it being the ensembles' primary source of distinctness."""
    pairs = []
    for i in range(1, 6):
        pool = json.loads((EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation"
                            / "data" / "pools" / "arm_a" / f"pool_{i}.json").read_text())
        pairs.append((pool[0], pool[1], f"NATURAL_arm_a_pool_{i}_trace_0", f"NATURAL_arm_a_pool_{i}_trace_1"))
    return pairs


def main():
    natural_pairs = load_natural_pairs()

    combos = [
        ("lit_v1_net_v1_ff_v1", "v1", "v1", "v1", 0),  # == Stage 4.53's own Arm C membership
        ("lit_v2_net_v1_ff_v1", "v2", "v1", "v1", 1),
        ("lit_v3_net_v1_ff_v1", "v3", "v1", "v1", 2),
        ("lit_v1_net_v2_ff_v1", "v1", "v2", "v1", 3),
        ("lit_v1_net_v3_ff_v1", "v1", "v3", "v1", 4),
        ("lit_v1_net_v1_ff_v2", "v1", "v1", "v2", 0),
        ("lit_v2_net_v2_ff_v1", "v2", "v2", "v1", 1),
        ("lit_v2_net_v1_ff_v2", "v2", "v1", "v2", 2),
        ("lit_v1_net_v2_ff_v2", "v1", "v2", "v2", 3),
        ("lit_v3_net_v3_ff_v2", "v3", "v3", "v2", 4),
        ("lit_v2_net_v3_ff_v2", "v2", "v3", "v2", 0),
        ("lit_v3_net_v2_ff_v1", "v3", "v2", "v1", 1),
    ]

    ensembles = []
    for name, lit_v, net_v, ff_v, nat_idx in combos:
        lit = LIT[lit_v]()
        net = NET[net_v]()
        ff = FF[ff_v]()
        nat0, nat1, prov0, prov1 = natural_pairs[nat_idx]
        pool = [lit["events"], net["events"], ff["events"], nat0, nat1]
        provenance = [f"SEEDED_{lit['variant_name']}", f"SEEDED_{net['variant_name']}",
                      f"SEEDED_{ff['variant_name']}", prov0, prov1]
        trace_hashes = [_hash(t) for t in pool]
        ensembles.append({
            "ensemble_name": name,
            "pool": pool,
            "provenance": provenance,
            "trace_hashes": trace_hashes,
            "lit_variant": lit_v, "net_variant": net_v, "ff_variant": ff_v, "natural_pair_idx": nat_idx,
        })

    all_hashes = [tuple(e["trace_hashes"]) for e in ensembles]
    print(f"Built {len(ensembles)} ensembles. All memberships distinct: {len(set(all_hashes)) == len(all_hashes)}")
    for e in ensembles:
        print(f"  {e['ensemble_name']:28s} hashes={e['trace_hashes']}")

    out_dir = HERE / "data" / "replication_ensembles"
    out_dir.mkdir(exist_ok=True, parents=True)
    for e in ensembles:
        (out_dir / f"{e['ensemble_name']}.json").write_text(json.dumps(e, indent=2))
    manifest = [{"ensemble_name": e["ensemble_name"], "provenance": e["provenance"],
                 "trace_hashes": e["trace_hashes"]} for e in ensembles]
    (out_dir / "_manifest.json").write_text(json.dumps(manifest, indent=2))
    print("\nWrote", len(ensembles), "ensemble files to", out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
