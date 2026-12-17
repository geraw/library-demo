"""Stage 4.53: offline verification that C1+C3 (the full featurefuzz family) can coexist,
structurally, in a single merged trace via disjoint entity-id offsets."""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "research_analysis" / "ranking_framework_v3" / "src"))

from fault_trigger_builders import build_c1_trace, build_c3_trace  # noqa: E402
from trace_observer import TraceObserver  # noqa: E402
from state_fault_adapters import find_c1_candidates, find_c3_candidates  # noqa: E402

OFFSETS = {"C1": 0, "C3": 100}


def build_merged():
    c1e, c1m = build_c1_trace(OFFSETS["C1"])
    c3e, c3m = build_c3_trace(OFFSETS["C3"])
    starts = {}
    combined = []
    for name, events in (("C1", c1e), ("C3", c3e)):
        starts[name] = len(combined)
        combined.extend(events)
    metas = {"C1": c1m, "C3": c3m}
    lens = {"C1": len(c1e), "C3": len(c3e)}
    return combined, starts, metas, lens


def main():
    combined, starts, metas, lens = build_merged()
    print(f"Combined trace: {len(combined)} total REST events (C1={lens['C1']} C3={lens['C3']})")

    obs = TraceObserver(combined)
    c1_cands = find_c1_candidates(obs)
    print(f"\nC1 real Finder on merged trace: {len(c1_cands)} candidate(s): {c1_cands}")
    c1_ok = any(starts["C1"] <= c["obs_idx"] < starts["C1"] + lens["C1"] for c in c1_cands)

    c3_cands = find_c3_candidates(obs)
    print(f"C3 real Finder on merged trace: {len(c3_cands)} candidate(s): {c3_cands}")
    c3_ok = any(starts["C3"] <= c["read_idx"] < starts["C3"] + lens["C3"] for c in c3_cands)

    summary = {
        "n_events": len(combined),
        "c1_candidates_found": len(c1_cands), "c1_candidate_in_segment": c1_ok,
        "c3_candidates_found": len(c3_cands), "c3_candidate_in_segment": c3_ok,
    }
    print("\nSummary:", json.dumps(summary, indent=2))

    out_dir = Path(__file__).parent / "data"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "merged_featurefuzz_trace.json").write_text(json.dumps(combined, indent=2))
    (out_dir / "merged_featurefuzz_offline_verification.json").write_text(json.dumps(summary, indent=2))

    all_ok = c1_ok and c3_ok
    print("\nALL STRUCTURAL CANDIDATES FOUND IN EXPECTED SEGMENTS:", all_ok)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
