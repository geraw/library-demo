"""Stage 4.53: build the merged literature_v003-family trace (B1+B2+B3+B4+B5+B6, disjoint id
offsets) and verify OFFLINE (no SUT) that every sub-fault's real production Finder still locates
its candidate inside the merged trace, before spending any real-SUT replay budget on it."""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parent.parent
FULL15 = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(FULL15))
sys.path.insert(0, str(V3_SRC))

from fault_trigger_builders import (  # noqa: E402
    build_b1_trace, build_b2_trace, build_b3_trace, build_b4_trace, build_b5_trace, build_b6_trace,
)
from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates  # noqa: E402
from b3_deferred_repair_adapter import find_b3_deferred_repair_candidates  # noqa: E402
import b456_fault_adapters as b456  # noqa: E402

OFFSETS = {"B1": 0, "B2": 100, "B3": 200, "B4": 300, "B5": 400, "B6": 500}


def build_merged():
    segments = {}
    b1_events, b1_meta = build_b1_trace(OFFSETS["B1"])
    b2_events, b2_meta = build_b2_trace(OFFSETS["B2"])
    b3_events, b3_meta = build_b3_trace(OFFSETS["B3"])
    b4_events, _ = build_b4_trace(OFFSETS["B4"])
    b5_events, _ = build_b5_trace(OFFSETS["B5"])
    b6_events, _ = build_b6_trace(OFFSETS["B6"])

    offsets_in_events = {}
    combined = []
    for name, events in (("B1", b1_events), ("B2", b2_events), ("B3", b3_events),
                          ("B4", b4_events), ("B5", b5_events), ("B6", b6_events)):
        offsets_in_events[name] = len(combined)
        combined.extend(events)

    meta = {"B1": b1_meta, "B2": b2_meta, "B3": b3_meta, "segment_start": offsets_in_events,
            "segment_len": {"B1": len(b1_events), "B2": len(b2_events), "B3": len(b3_events),
                             "B4": len(b4_events), "B5": len(b5_events), "B6": len(b6_events)}}
    return combined, meta


def main():
    combined, meta = build_merged()
    print(f"Combined trace: {len(combined)} total REST events "
          f"(B1={meta['segment_len']['B1']} B2={meta['segment_len']['B2']} B3={meta['segment_len']['B3']} "
          f"B4={meta['segment_len']['B4']} B5={meta['segment_len']['B5']} B6={meta['segment_len']['B6']})")

    obs = TraceObserver(combined)

    b2_cands = find_b2_chain_candidates(obs)
    print(f"\nB2 real Finder on merged trace: {len(b2_cands)} candidate(s)")
    for c in b2_cands:
        print(" ", c)

    b3_cands = find_b3_deferred_repair_candidates(obs)
    print(f"\nB3 real Finder on merged trace: {len(b3_cands)} candidate(s)")
    for c in b3_cands:
        print(" ", c)

    for fid in ("B4", "B5", "B6"):
        cands = b456.FINDERS[fid](obs)
        print(f"\n{fid} real Finder on merged trace: {len(cands)} candidate(s)")
        for c in cands:
            print(" ", c)

    probe_idx_global = meta["segment_start"]["B1"] + meta["B1"]["probe_idx"]
    print(f"\nB1 probe event (U{meta['B1']['fresh_user']} loans B{meta['B1']['book']}) "
          f"is at global index {probe_idx_global}")

    out = {
        "n_events": len(combined),
        "meta": meta,
        "b2_candidates_found": len(b2_cands),
        "b2_candidate_matches_expected": bool(
            b2_cands and b2_cands[0]["owner"] == f"USER{meta['B2']['owner']}"
            and b2_cands[0]["surviving_book"] == f"BOOK{meta['B2']['surviving_book']}"
            and b2_cands[0]["deleted_book"] == f"BOOK{meta['B2']['deleted_book']}"
            and b2_cands[0].get("read_idx") is not None
        ),
        "b3_candidates_found": len(b3_cands),
        "b3_candidate_matches_expected": bool(
            b3_cands and b3_cands[0]["target"] == f"HOLD{meta['B3']['target_hold']}"
            and b3_cands[0].get("read_idx") is not None
        ),
        "b4_candidates_found": len(b456.FINDERS["B4"](obs)),
        "b5_candidates_found": len(b456.FINDERS["B5"](obs)),
        "b6_candidates_found": len(b456.FINDERS["B6"](obs)),
        "probe_idx_global": probe_idx_global,
    }
    (HERE / "data" / "merged_trace_offline_verification.json").write_text(
        json.dumps(out, indent=2, default=str), encoding="utf-8")
    (HERE / "data" / "merged_literature_v003_trace.json").write_text(
        json.dumps(combined, indent=2), encoding="utf-8")
    print("\nSummary:", json.dumps({k: v for k, v in out.items() if k not in ("meta",)}, indent=2))


if __name__ == "__main__":
    main()
