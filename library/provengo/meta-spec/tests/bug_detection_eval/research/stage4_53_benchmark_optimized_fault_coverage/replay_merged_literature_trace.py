"""Stage 4.53: real paired healthy/faulty SUT replay of the single 117-event merged
literature_v003 trace (B1+B2+B3+B4+B5+B6), using the REAL production replay+detector functions,
to get a genuine real-SUT-confirmed detection set for this one outcome-informed ensemble slot.

Frozen execution plan (recorded before any launch):
  - 1 healthy (baseline) run via replay_full (for B1's generic mismatch check).
  - 1 healthy (baseline) run via _replay_with_log (for B2-B6's log/id_map-based detectors).
  - 6 faulty runs (B1, B2, B3, B4, B5, B6 modes), one per fault, each via the matching function.
  Total planned launches: 8. Pre-flight: 17.5GB free, 0 lingering java/node processes.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parent.parent
FULL15 = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
PILOT3 = EVAL_DIR / "ranking_pilot_3fault" / "scripts"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(FULL15))
sys.path.insert(0, str(V3_SRC))
sys.path.insert(0, str(PILOT3))

from fault_trigger_builders import (  # noqa: E402
    build_b1_trace, build_b2_trace, build_b3_trace, build_b4_trace, build_b5_trace, build_b6_trace,
)
from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates, _b2_chain_detected  # noqa: E402
from b3_deferred_repair_adapter import find_b3_deferred_repair_candidates, _b3_deferred_repair_detected  # noqa: E402
import b456_fault_adapters as b456  # noqa: E402
import state_fault_adapters as sfa  # noqa: E402
import evaluate_candidate_3fault as e3f  # noqa: E402

OFFSETS = {"B1": 0, "B2": 100, "B3": 200, "B4": 300, "B5": 400, "B6": 500}


def build_merged():
    b1_events, b1_meta = build_b1_trace(OFFSETS["B1"])
    b2_events, b2_meta = build_b2_trace(OFFSETS["B2"])
    b3_events, b3_meta = build_b3_trace(OFFSETS["B3"])
    b4_events, _ = build_b4_trace(OFFSETS["B4"])
    b5_events, _ = build_b5_trace(OFFSETS["B5"])
    b6_events, _ = build_b6_trace(OFFSETS["B6"])
    combined = []
    starts = {}
    for name, events in (("B1", b1_events), ("B2", b2_events), ("B3", b3_events),
                          ("B4", b4_events), ("B5", b5_events), ("B6", b6_events)):
        starts[name] = len(combined)
        combined.extend(events)
    meta = {"B1": b1_meta, "B2": b2_meta, "B3": b3_meta, "starts": starts}
    return combined, meta


def main():
    combined, meta = build_merged()
    obs = TraceObserver(combined)
    b2_cands = find_b2_chain_candidates(obs)
    b3_cands = find_b3_deferred_repair_candidates(obs)
    b4_cands = b456.FINDERS["B4"](obs)
    b5_cands = b456.FINDERS["B5"](obs)
    b6_cands = b456.FINDERS["B6"](obs)
    assert b2_cands and b3_cands and b4_cands and b5_cands and b6_cands, "offline re-check failed"

    results = {}

    print("Launch 1/8: healthy baseline (generic/replay_full)...")
    healthy_generic = e3f.replay_full(e3f.HEALTHY_STARTERS["literature_v003"], combined)
    print("  ok=", healthy_generic["ok"], "infra_error=", healthy_generic["infra_error"])

    print("Launch 2/8: faulty B1 (generic/replay_full)...")
    faulty_b1 = e3f.replay_full(lambda: e3f.FAULTY_STARTERS["literature_v003"]("B1"), combined)
    print("  ok=", faulty_b1["ok"], "infra_error=", faulty_b1["infra_error"])

    probe_idx = meta["starts"]["B1"] + meta["B1"]["probe_idx"]
    new_mismatches_b1 = set(faulty_b1.get("mismatch_indices", [])) - set(healthy_generic.get("mismatch_indices", []))
    results["B1"] = {
        "healthy_ok": healthy_generic["ok"], "faulty_ok": faulty_b1["ok"],
        "probe_idx": probe_idx,
        "new_mismatch_indices": sorted(new_mismatches_b1),
        "detected": bool(healthy_generic["ok"] and faulty_b1["ok"] and probe_idx in new_mismatches_b1),
    }

    print("Launch 3/8: healthy baseline (log-based, for B2-B6)...")
    healthy_log = sfa._replay_with_log(sfa.HEALTHY_STARTERS["literature_v003"], combined)
    print("  ok=", healthy_log["ok"], "infra_error=", healthy_log["infra_error"])

    launch_n = 4
    for fid, cands, finder_module, detector in (
        ("B2", b2_cands, None, _b2_chain_detected),
        ("B3", b3_cands, None, _b3_deferred_repair_detected),
        ("B4", b4_cands, None, b456.DETECTORS["B4"]),
        ("B5", b5_cands, None, b456.DETECTORS["B5"]),
        ("B6", b6_cands, None, b456.DETECTORS["B6"]),
    ):
        print(f"Launch {launch_n}/8: faulty {fid} (log-based)...")
        launch_n += 1
        faulty_log = sfa._replay_with_log(lambda f=fid: sfa.FAULTY_STARTERS["literature_v003"](f), combined)
        print("  ok=", faulty_log["ok"], "infra_error=", faulty_log["infra_error"])
        if healthy_log["ok"] and faulty_log["ok"]:
            verdicts = [detector(combined, healthy_log, faulty_log, c) for c in cands]
        else:
            verdicts = [None for _ in cands]
        results[fid] = {
            "healthy_ok": healthy_log["ok"], "faulty_ok": faulty_log["ok"],
            "n_candidates": len(cands), "verdicts": verdicts,
            "detected": any(v is True for v in verdicts),
        }

    detected_faults = sorted(fid for fid, r in results.items() if r["detected"])
    print("\n=== REAL-SUT CONFIRMED DETECTIONS (merged literature_v003 trace) ===")
    print(detected_faults, f"-- {len(detected_faults)}/6 B-faults confirmed in this single trace")

    out = {"n_events": len(combined), "results": results, "detected_faults": detected_faults}
    (HERE / "data" / "merged_literature_v003_real_sut_results.json").write_text(
        json.dumps(out, indent=2, default=str), encoding="utf-8")
    print("Wrote", HERE / "data" / "merged_literature_v003_real_sut_results.json")


if __name__ == "__main__":
    main()
