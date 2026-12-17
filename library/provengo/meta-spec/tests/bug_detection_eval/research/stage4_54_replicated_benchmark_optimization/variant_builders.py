"""Stage 4.54 Part 4: extends Stage 4.53's fault_trigger_builders.py (imported, never edited --
historical evidence stays frozen) with multiple DISTINCT variants per fault family. Each variant
keeps every fault's own exact triggering sequence (same relative sub-sequence of events for that
fault, same precondition shape) but differs in:
  - entity-id offsets (so content hashes differ and no two variants share real ids)
  - harmless, independent filler operations (unrelated user/book creates with NO loan/hold/delete
    ever touching them -- provably unable to perturb any family's cross-cutting state, e.g. B3's
    global hold-position tracking or B1's global ticket/blocked state, since filler entities never
    enter any hold/loan/ticket bookkeeping at all)
  - filler placement (between segments vs. only at the ends) and, for netbox_gitea only (no
    family-wide global-position state like B3's), one experiment with segment REORDERING

Every variant must still pass offline structural verification (this stage) and a real-SUT
positive-control batch (separate script) before being admitted into the candidate population --
never assumed safe just because it differs cosmetically from an already-validated variant.
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
STAGE453 = EVAL_DIR / "research" / "stage4_53_benchmark_optimized_fault_coverage"
sys.path.insert(0, str(STAGE453))

from fault_trigger_builders import (  # noqa: E402
    EventBuilder, BASE,
    build_b1_trace, build_b2_trace, build_b3_trace, build_b4_trace, build_b5_trace, build_b6_trace,
    build_f1_trace, build_f2_trace, build_f3_trace, build_f4_trace, build_f5_trace, build_f6_trace,
    build_c1_trace, build_c3_trace,
)

LITERATURE_BUILDERS = {"B1": build_b1_trace, "B2": build_b2_trace, "B3": build_b3_trace,
                       "B4": build_b4_trace, "B5": build_b5_trace, "B6": build_b6_trace}
NETBOX_BUILDERS = {"F1": build_f1_trace, "F2": build_f2_trace, "F3": build_f3_trace,
                   "F4": build_f4_trace, "F5": build_f5_trace, "F6": build_f6_trace}
FEATUREFUZZ_BUILDERS = {"C1": build_c1_trace, "C3": build_c3_trace}


def _filler_events(offset: int, n_pairs: int) -> list[dict]:
    """n_pairs independent user+book creates -- never loaned, held, or deleted, so they can never
    enter any fault's cross-cutting bookkeeping (holds/loans/tickets/positions/handoffs)."""
    e = EventBuilder(offset)
    for _ in range(n_pairs):
        e.create_user()
        e.create_book()
    return e.events


def content_hash(events: list[dict]) -> str:
    canon = json.dumps(events, sort_keys=True)
    return hashlib.sha256(canon.encode()).hexdigest()[:16]


def build_family_variant(builders: dict, order: list[str], offsets: dict[str, int],
                          filler_spec: list[tuple[str, int, int]], variant_name: str):
    """filler_spec: list of (position, offset, n_pairs) where position is either "start", "end",
    or "after:<FAULT_ID>" (insert right after that fault's own segment)."""
    segments = {}
    metas = {}
    lens = {}
    for fid in order:
        events, meta = builders[fid](offsets[fid])
        segments[fid] = events
        metas[fid] = meta
        lens[fid] = len(events)

    combined: list[dict] = []
    starts: dict[str, int] = {}

    def _emit_filler(pos_tag):
        for (pos, foffset, n_pairs) in filler_spec:
            if pos == pos_tag:
                combined.extend(_filler_events(foffset, n_pairs))

    _emit_filler("start")
    for fid in order:
        _emit_filler(f"after:{fid}:before")
        starts[fid] = len(combined)
        combined.extend(segments[fid])
        _emit_filler(f"after:{fid}")
    _emit_filler("end")

    return {
        "variant_name": variant_name,
        "order": order,
        "offsets": dict(offsets),
        "events": combined,
        "n_events": len(combined),
        "starts": starts,
        "lens": lens,
        "metas": metas,
        "content_hash": content_hash(combined),
    }


# ---------------------------------------------------------------------------------------------
# literature_v003 (B1-B6): order kept IDENTICAL to Stage 4.53's validated canonical sequence --
# B3's global hold-position tracking and B1's global ticket/blocked state are both sensitive to
# the RELATIVE order holds/loans are created/deleted across the WHOLE trace, so segment order is
# not varied here; only offsets and (state-blind) filler are.
# ---------------------------------------------------------------------------------------------

def build_literature_variant_1():
    """= Stage 4.53's canonical trace, offsets/content IDENTICAL -- kept here only as the
    reference point for diffing, never counted as a NEW variant."""
    return build_family_variant(
        LITERATURE_BUILDERS, ["B1", "B2", "B3", "B4", "B5", "B6"],
        {"B1": 0, "B2": 100, "B3": 200, "B4": 300, "B5": 400, "B6": 500},
        [], "literature_v1_canonical_stage453",
    )


def build_literature_variant_2():
    """Different offsets (2000-series) + harmless filler inserted BETWEEN every segment."""
    return build_family_variant(
        LITERATURE_BUILDERS, ["B1", "B2", "B3", "B4", "B5", "B6"],
        {"B1": 2000, "B2": 2100, "B3": 2200, "B4": 2300, "B5": 2400, "B6": 2500},
        [("after:B1", 2900, 2), ("after:B2", 2910, 2), ("after:B3", 2920, 2),
         ("after:B4", 2930, 2), ("after:B5", 2940, 2)],
        "literature_v2_filler_between",
    )


def build_literature_variant_3():
    """Different offsets (3000-series) + filler ONLY at the very start and end (not between
    segments) -- a structurally distinct layout from variant_2, not a cosmetic rename."""
    return build_family_variant(
        LITERATURE_BUILDERS, ["B1", "B2", "B3", "B4", "B5", "B6"],
        {"B1": 3000, "B2": 3100, "B3": 3200, "B4": 3300, "B5": 3400, "B6": 3500},
        [("start", 3900, 3), ("end", 3950, 3)],
        "literature_v3_filler_ends",
    )


# ---------------------------------------------------------------------------------------------
# netbox_gitea (F1-F6): no family-wide global-position mechanic analogous to B3 was found in any
# of F1-F6's own trigger/detector logic (each fault's precondition and manifestation are local to
# its own small number of events) -- one REORDERED variant is attempted here as a genuine
# structural variation, in addition to offset/filler variants, and will be offline+real-SUT
# verified exactly like the others before being trusted.
# ---------------------------------------------------------------------------------------------

def build_netbox_variant_1():
    return build_family_variant(
        NETBOX_BUILDERS, ["F1", "F2", "F3", "F4", "F5", "F6"],
        {"F1": 0, "F2": 100, "F3": 200, "F4": 300, "F5": 400, "F6": 500},
        [], "netbox_v1_canonical_stage453",
    )


def build_netbox_variant_2():
    return build_family_variant(
        NETBOX_BUILDERS, ["F1", "F2", "F3", "F4", "F5", "F6"],
        {"F1": 2000, "F2": 2100, "F3": 2200, "F4": 2300, "F5": 2400, "F6": 2500},
        [("after:F2", 2900, 2), ("after:F4", 2910, 2)],
        "netbox_v2_filler_between",
    )


def build_netbox_variant_3_reordered():
    """Segment order F4,F2,F6,F1,F5,F3 -- a genuine reordering, offered as an experiment per
    Part 4's 'different valid ordering of independent fault sequences', to be real-SUT
    positive-control-verified before being trusted as safe."""
    return build_family_variant(
        NETBOX_BUILDERS, ["F4", "F2", "F6", "F1", "F5", "F3"],
        {"F1": 3000, "F2": 3100, "F3": 3200, "F4": 3300, "F5": 3400, "F6": 3500},
        [("start", 3900, 2)],
        "netbox_v3_reordered",
    )


# ---------------------------------------------------------------------------------------------
# featurefuzz (C1, C3): only two faults; offset + filler variants only (reordering a 2-element
# sequence is not a meaningfully distinct structural variation worth a separate real-SUT batch).
# ---------------------------------------------------------------------------------------------

def build_featurefuzz_variant_1():
    return build_family_variant(
        FEATUREFUZZ_BUILDERS, ["C1", "C3"], {"C1": 0, "C3": 100}, [], "featurefuzz_v1_canonical_stage453",
    )


def build_featurefuzz_variant_2():
    return build_family_variant(
        FEATUREFUZZ_BUILDERS, ["C1", "C3"], {"C1": 2000, "C3": 2100},
        [("after:C1", 2900, 2), ("end", 2950, 2)], "featurefuzz_v2_filler",
    )


ALL_LITERATURE_VARIANTS = [build_literature_variant_1, build_literature_variant_2, build_literature_variant_3]
ALL_NETBOX_VARIANTS = [build_netbox_variant_1, build_netbox_variant_2, build_netbox_variant_3_reordered]
ALL_FEATUREFUZZ_VARIANTS = [build_featurefuzz_variant_1, build_featurefuzz_variant_2]


if __name__ == "__main__":
    all_variants = []
    for group_name, builders in (("literature_v003", ALL_LITERATURE_VARIANTS),
                                  ("netbox_gitea", ALL_NETBOX_VARIANTS),
                                  ("featurefuzz", ALL_FEATUREFUZZ_VARIANTS)):
        for b in builders:
            v = b()
            all_variants.append({"family": group_name, **{k: val for k, val in v.items() if k != "events"}})
            print(f"{group_name:16s} {v['variant_name']:30s} n_events={v['n_events']:4d} hash={v['content_hash']}")
    hashes = [v["content_hash"] for v in all_variants]
    print("\nAll content hashes distinct:", len(hashes) == len(set(hashes)))
