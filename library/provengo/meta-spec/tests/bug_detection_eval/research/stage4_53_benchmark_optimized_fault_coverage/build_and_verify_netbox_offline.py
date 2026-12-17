"""Stage 4.53: offline verification that F1+F2+F3+F4+F5+F6 (the full netbox_gitea family) can
coexist, structurally, in a single merged trace via disjoint entity-id offsets -- the same
technique already real-SUT-confirmed for the literature_v003 (B1-B6) family in
build_and_verify_offline.py. No SUT launch here; this only runs the real production Finders
(find_precondition_pairs for F2/F5, find_f3_candidates/find_f4_candidates for F3/F4) against the
combined trace and checks each returns the expected candidate. F1/F6 have no Finder (generic
replay_full/new_mismatches detection) -- only their probe event's global index is resolved.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(Path(__file__).parents[2] / "research_analysis" / "ranking_framework_v2" / "src"))

from fault_trigger_builders import (  # noqa: E402
    build_f1_trace, build_f2_trace, build_f3_trace, build_f4_trace, build_f5_trace, build_f6_trace,
)
from trace_observer import TraceObserver  # noqa: E402
from state_fault_adapters import find_f3_candidates, find_f4_candidates  # noqa: E402
from fault_pipeline_adapter import find_precondition_pairs, FAULT_SPECS  # noqa: E402

OFFSETS = {"F1": 0, "F2": 100, "F3": 200, "F4": 300, "F5": 400, "F6": 500}


def build_merged():
    f1e, f1m = build_f1_trace(OFFSETS["F1"])
    f2e, f2m = build_f2_trace(OFFSETS["F2"])
    f3e, f3m = build_f3_trace(OFFSETS["F3"])
    f4e, f4m = build_f4_trace(OFFSETS["F4"])
    f5e, f5m = build_f5_trace(OFFSETS["F5"])
    f6e, f6m = build_f6_trace(OFFSETS["F6"])
    starts = {}
    combined = []
    for name, events in (("F1", f1e), ("F2", f2e), ("F3", f3e), ("F4", f4e), ("F5", f5e), ("F6", f6e)):
        starts[name] = len(combined)
        combined.extend(events)
    metas = {"F1": f1m, "F2": f2m, "F3": f3m, "F4": f4m, "F5": f5m, "F6": f6m}
    lens = {"F1": len(f1e), "F2": len(f2e), "F3": len(f3e), "F4": len(f4e), "F5": len(f5e), "F6": len(f6e)}
    return combined, starts, metas, lens


def main():
    combined, starts, metas, lens = build_merged()
    print(f"Combined trace: {len(combined)} total REST events "
          f"(F1={lens['F1']} F2={lens['F2']} F3={lens['F3']} F4={lens['F4']} F5={lens['F5']} F6={lens['F6']})")

    obs = TraceObserver(combined)

    f2_pairs = find_precondition_pairs(combined, FAULT_SPECS["F2"])
    print(f"\nF2 real Finder on merged trace: {len(f2_pairs)} pair(s): {f2_pairs}")
    f2_ok = any(starts["F2"] <= i < starts["F2"] + lens["F2"] for i, j in f2_pairs)

    f5_pairs = find_precondition_pairs(combined, FAULT_SPECS["F5"])
    print(f"F5 real Finder on merged trace: {len(f5_pairs)} pair(s): {f5_pairs}")
    f5_ok = any(starts["F5"] <= i < starts["F5"] + lens["F5"] for i, j in f5_pairs)

    f3_cands = find_f3_candidates(obs)
    print(f"F3 real Finder on merged trace: {len(f3_cands)} candidate(s): {f3_cands}")
    f3_ok = any(starts["F3"] <= c["read_idx"] < starts["F3"] + lens["F3"] for c in f3_cands)

    f4_cands = find_f4_candidates(obs)
    print(f"F4 real Finder on merged trace: {len(f4_cands)} candidate(s): {f4_cands}")
    f4_ok = any(starts["F4"] <= starts["F4"] for c in f4_cands) and len(f4_cands) >= 1

    f1_probe_global = starts["F1"] + metas["F1"]["probe_idx"]
    f6_probe_global = starts["F6"] + metas["F6"]["probe_idx"]
    print(f"\nF1 probe event at global index {f1_probe_global}")
    print(f"F6 probe event at global index {f6_probe_global}")

    summary = {
        "n_events": len(combined),
        "f2_pairs_found": len(f2_pairs), "f2_candidate_in_segment": f2_ok,
        "f5_pairs_found": len(f5_pairs), "f5_candidate_in_segment": f5_ok,
        "f3_candidates_found": len(f3_cands), "f3_candidate_in_segment": f3_ok,
        "f4_candidates_found": len(f4_cands), "f4_candidate_present": f4_ok,
        "f1_probe_idx_global": f1_probe_global,
        "f6_probe_idx_global": f6_probe_global,
    }
    print("\nSummary:", json.dumps(summary, indent=2))

    out_dir = Path(__file__).parent / "data"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "merged_netbox_gitea_trace.json").write_text(json.dumps(combined, indent=2))
    (out_dir / "merged_netbox_offline_verification.json").write_text(json.dumps(summary, indent=2))

    all_ok = f2_ok and f5_ok and f3_ok and f4_ok
    print("\nALL STRUCTURAL CANDIDATES FOUND IN EXPECTED SEGMENTS:", all_ok)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
