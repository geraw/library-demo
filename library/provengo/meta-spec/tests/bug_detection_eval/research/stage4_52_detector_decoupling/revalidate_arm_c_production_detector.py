"""Stage 4.52 Part 6.2: real paired healthy/faulty SUT replay, using the REAL
production replay machinery (`state_fault_adapters._replay_with_log`, `HEALTHY_STARTERS`,
`FAULTY_STARTERS`) and REAL production detectors (`_b2_chain_detected`,
`_b3_deferred_repair_detected`), on a FROZEN, pre-recorded subset of the structural candidates
`structural_scan_b2_b3.py` found in Stage 4.51's EXISTING Arm C (seeded) pool -- no new traces,
no pool-membership change. Arm A/B are not replayed here: the structural scan found ZERO
candidates in both (100 traces), so there is nothing to replay (NOT_APPLICABLE, not NOT_DETECTED
-- "no precondition shape found" is a precondition-absence, never treated as a negative).

Safety checks (disk, processes) were performed manually immediately before this run; this script
itself re-checks disk once more before each launch and records every planned launch.
"""
from __future__ import annotations
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parent.parent
STAGE51_POOLS = EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation" / "data" / "pools"
FULL15_SCRIPTS = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"

sys.path.insert(0, str(FULL15_SCRIPTS))
sys.path.insert(0, str(V3_SRC))

from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates, _b2_chain_detected  # noqa: E402
from b3_deferred_repair_adapter import find_b3_deferred_repair_candidates, _b3_deferred_repair_detected  # noqa: E402
import state_fault_adapters as sfa  # noqa: E402

MIN_FREE_GB = 5.0

# FROZEN validation queue -- chosen from structural_scan_b2_b3.py's recorded output
# (data_structural_scan_b2_b3.json), 3 B2 + 3 B3 candidates out of the 9/8 available, a
# representative (not exhaustive) real-SUT sample consistent with Stage 4.51's own sampling
# discipline. Recorded here BEFORE any SUT launch, per Part 6.2's "freeze the validation queue".
QUEUE = [
    {"fault": "B2", "pool": 1, "trace_idx": 1},
    {"fault": "B2", "pool": 2, "trace_idx": 3},
    {"fault": "B2", "pool": 4, "trace_idx": 7},
    {"fault": "B3", "pool": 1, "trace_idx": 2},
    {"fault": "B3", "pool": 3, "trace_idx": 0},
    {"fault": "B3", "pool": 4, "trace_idx": 8},
]


def free_gb():
    return shutil.disk_usage("C:\\").free / (1024 ** 3)


def load_trace(pool_idx, trace_idx):
    traces = json.loads((STAGE51_POOLS / "arm_C" / f"pool_{pool_idx}.json").read_text())
    return traces[trace_idx]


def run_one(fault, pool_idx, trace_idx):
    trace = load_trace(pool_idx, trace_idx)
    rest_events = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
    obs = TraceObserver(rest_events)

    if fault == "B2":
        candidates = find_b2_chain_candidates(obs)
        family = "literature_v003"
    else:
        candidates = find_b3_deferred_repair_candidates(obs)
        family = "literature_v003"

    if not candidates:
        return {"fault": fault, "pool": pool_idx, "trace_idx": trace_idx,
                "classification": "NOT_APPLICABLE", "reason": "no precondition shape found "
                "(unexpected -- this candidate was present in the frozen structural scan)"}

    healthy_start = sfa.HEALTHY_STARTERS[family]
    faulty_start = lambda f=fault: sfa.FAULTY_STARTERS[family](f)

    healthy = sfa._replay_with_log(healthy_start, rest_events)
    faulty = sfa._replay_with_log(faulty_start, rest_events)

    if not healthy["ok"] or not faulty["ok"]:
        return {"fault": fault, "pool": pool_idx, "trace_idx": trace_idx,
                "classification": "REPLAY_ERROR",
                "healthy_infra_error": healthy["infra_error"],
                "faulty_infra_error": faulty["infra_error"]}

    detector = _b2_chain_detected if fault == "B2" else _b3_deferred_repair_detected
    results = []
    detected_any = False
    for cand in candidates:
        verdict = detector(rest_events, healthy, faulty, cand)
        results.append({"candidate": cand, "verdict": verdict})
        if verdict:
            detected_any = True
    if detected_any:
        classification = "DETECTED"
    elif any(r["verdict"] is None for r in results):
        classification = "NOT_EVALUATED"
    else:
        classification = "NOT_DETECTED"
    return {"fault": fault, "pool": pool_idx, "trace_idx": trace_idx,
            "classification": classification, "candidates_checked": len(candidates),
            "results": results}


def main():
    print(f"Frozen validation queue ({len(QUEUE)} planned launches, "
          f"{len(QUEUE) * 2} real SUT starts):")
    for q in QUEUE:
        print(f"  {q}")

    if free_gb() < MIN_FREE_GB:
        print(f"ABORT: free disk {free_gb():.1f}GB < {MIN_FREE_GB}GB floor")
        return

    results = []
    for q in QUEUE:
        if free_gb() < MIN_FREE_GB:
            print(f"ABORT mid-run: free disk dropped below {MIN_FREE_GB}GB floor")
            break
        r = run_one(q["fault"], q["pool"], q["trace_idx"])
        results.append(r)
        print(f"  [{r['fault']}] pool={r['pool']} trace={r['trace_idx']} -> "
              f"{r['classification']}  (free disk: {free_gb():.1f}GB)")

    out_path = HERE / "data_arm_c_production_detector_revalidation.json"
    out_path.write_text(json.dumps(results, indent=2, default=str))
    print(f"\nWrote full evidence to {out_path}")

    by_fault = {}
    for r in results:
        by_fault.setdefault(r["fault"], []).append(r["classification"])
    print("\nPer-fault classification summary (Arm C, real production detector):")
    for fault, classes in by_fault.items():
        print(f"  {fault}: {classes}")


if __name__ == "__main__":
    main()
