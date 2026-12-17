"""Stage 4.52 Part 6.1: structural-candidate scan of Stage 4.51's EXISTING Arm A/B/C pools
(no new generation, no pool-membership changes) using the REAL, already-production-integrated
finders (`b2_generalized_adapter.find_b2_chain_candidates`,
`b3_deferred_repair_adapter.find_b3_deferred_repair_candidates`) instead of Stage 4.51's own
(description-coupled, now-superseded-by-annotation) `milestones/detectors.py`.

This step is pure trace inspection -- no SUT launch, no cost beyond CPU. It answers only the
first of Part 6.1's five distinctions: "structural candidate". Whether each candidate also has
a verified activation precondition (read_idx not None), and whether it manifests as a real
detection, is decided later in revalidate_natural_motif_pools.py's paired-replay pass -- kept
deliberately separate so a structural hit is never conflated with a confirmed detection.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parent.parent  # .../bug_detection_eval
STAGE51_POOLS = EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation" / "data" / "pools"
FULL15_SCRIPTS = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"

sys.path.insert(0, str(FULL15_SCRIPTS))
sys.path.insert(0, str(V3_SRC))

from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates  # noqa: E402
from b3_deferred_repair_adapter import find_b3_deferred_repair_candidates  # noqa: E402

ARMS = ["A", "B", "C"]


def load_arm_traces(arm: str):
    """Returns [(pool_idx, trace_idx, trace), ...] -- reads existing pool files only, never
    regenerates or reorders them."""
    out = []
    for pool_idx in range(1, 6):
        pool_path = STAGE51_POOLS / f"arm_{arm}" / f"pool_{pool_idx}.json"
        traces = json.loads(pool_path.read_text())
        for t_idx, trace in enumerate(traces):
            out.append((pool_idx, t_idx, trace))
    return out


def main():
    report = {}
    for arm in ARMS:
        entries = load_arm_traces(arm)
        b2_hits, b3_hits = [], []
        for pool_idx, t_idx, trace in entries:
            rest_events = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
            obs = TraceObserver(rest_events)
            try:
                b2c = find_b2_chain_candidates(obs)
            except Exception as exc:
                b2c = []
                print(f"  [warn] Arm {arm} pool {pool_idx} trace {t_idx}: B2 finder raised "
                      f"{type(exc).__name__}: {exc}")
            try:
                b3c = find_b3_deferred_repair_candidates(obs)
            except Exception as exc:
                b3c = []
                print(f"  [warn] Arm {arm} pool {pool_idx} trace {t_idx}: B3 finder raised "
                      f"{type(exc).__name__}: {exc}")
            if b2c:
                b2_hits.append({"pool": pool_idx, "trace_idx": t_idx, "n_candidates": len(b2c),
                                 "candidates": b2c,
                                 "n_with_read_idx": sum(1 for c in b2c if c.get("read_idx") is not None)})
            if b3c:
                b3_hits.append({"pool": pool_idx, "trace_idx": t_idx, "n_candidates": len(b3c),
                                 "candidates": b3c,
                                 "n_with_read_idx": sum(1 for c in b3c if c.get("read_idx") is not None)})
        report[arm] = {
            "n_traces": len(entries),
            "b2_structural_candidate_traces": len(b2_hits),
            "b2_hits": b2_hits,
            "b3_structural_candidate_traces": len(b3_hits),
            "b3_hits": b3_hits,
        }

    out_path = HERE / "data_structural_scan_b2_b3.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, default=str))

    print("Structural candidate scan (real production finders, existing Arm A/B/C pools, "
          "no SUT launched):\n")
    for arm in ARMS:
        r = report[arm]
        print(f"  Arm {arm} (n={r['n_traces']} traces):")
        print(f"    B2 structural candidates: {r['b2_structural_candidate_traces']} trace(s) "
              f"-- {[ (h['pool'], h['trace_idx'], h['n_with_read_idx']) for h in r['b2_hits'] ]}")
        print(f"    B3 structural candidates: {r['b3_structural_candidate_traces']} trace(s) "
              f"-- {[ (h['pool'], h['trace_idx'], h['n_with_read_idx']) for h in r['b3_hits'] ]}")
    print(f"\nWrote full report to {out_path}")


if __name__ == "__main__":
    main()
