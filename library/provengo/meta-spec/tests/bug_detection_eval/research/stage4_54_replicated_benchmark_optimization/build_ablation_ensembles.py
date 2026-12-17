"""Stage 4.54 Part 7: leave-one-family-out ablation. Three ensembles, each dropping exactly one
of the three family super-traces (literature_v003 / netbox_gitea / featurefuzz, each at its
canonical v1) and filling the freed slot(s) with additional natural traces -- to directly test
whether each super-trace is NECESSARY for its own family's fault detections, and whether the
natural filler traces contribute anything beyond padding the ensemble to size 5.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(HERE))

from variant_builders import build_literature_variant_1, build_netbox_variant_1, build_featurefuzz_variant_1


def _hash(events):
    return hashlib.sha256(json.dumps(events, sort_keys=True).encode()).hexdigest()[:16]


def load_natural(n):
    out = []
    for i in range(1, 6):
        pool = json.loads((EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation"
                            / "data" / "pools" / "arm_a" / f"pool_{i}.json").read_text())
        for j, t in enumerate(pool):
            out.append((t, f"NATURAL_arm_a_pool_{i}_trace_{j}"))
            if len(out) >= n:
                return out
    return out


def main():
    lit = build_literature_variant_1()
    net = build_netbox_variant_1()
    ff = build_featurefuzz_variant_1()
    naturals = load_natural(4)  # need up to 4 filler slots for the "drop one family" case

    ablations = {
        "drop_literature": {
            "pool": [net["events"], ff["events"], naturals[0][0], naturals[1][0], naturals[2][0]],
            "provenance": [f"SEEDED_{net['variant_name']}", f"SEEDED_{ff['variant_name']}",
                           naturals[0][1], naturals[1][1], naturals[2][1]],
            "expect_missing": ["B1", "B2", "B3", "B4", "B5", "B6"],
        },
        "drop_netbox": {
            "pool": [lit["events"], ff["events"], naturals[0][0], naturals[1][0], naturals[2][0]],
            "provenance": [f"SEEDED_{lit['variant_name']}", f"SEEDED_{ff['variant_name']}",
                           naturals[0][1], naturals[1][1], naturals[2][1]],
            "expect_missing": ["F1", "F2", "F3", "F4", "F5", "F6"],
        },
        "drop_featurefuzz": {
            "pool": [lit["events"], net["events"], naturals[0][0], naturals[1][0], naturals[2][0]],
            "provenance": [f"SEEDED_{lit['variant_name']}", f"SEEDED_{net['variant_name']}",
                           naturals[0][1], naturals[1][1], naturals[2][1]],
            "expect_missing": ["C1", "C3"],
        },
    }

    out_dir = HERE / "data" / "ablation_ensembles"
    out_dir.mkdir(exist_ok=True, parents=True)
    for name, spec in ablations.items():
        spec["trace_hashes"] = [_hash(t) for t in spec["pool"]]
        (out_dir / f"{name}.json").write_text(json.dumps(spec, indent=2))
        print(name, "hashes=", spec["trace_hashes"], "expect_missing=", spec["expect_missing"])
    print("\nWrote", len(ablations), "ablation ensembles to", out_dir)


if __name__ == "__main__":
    main()
