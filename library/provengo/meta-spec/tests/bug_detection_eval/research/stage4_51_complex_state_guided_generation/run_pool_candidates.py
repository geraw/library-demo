"""Stage 4.51 section 8: real-SUT confirmation pass over structurally-qualifying (milestone
level 5/5) candidates drawn from the GENERATED pools (Arms A/B/C), not just the hand-built
canonical seeds. For each fault B1-B6, selects a small, explicitly-chosen subset of the
level-5 candidates found by milestones/preflight_scan.py -- preferring Arm A (natural) or
Arm B (motif-guided) candidates where they exist, since a real detection from a trace that
was never fault-specifically engineered is the central hypothesis under test; Arm C (seeded)
candidates are included too, but every one is still a genuinely new trace (GET-filler variant)
and not a byte-identical copy of the original canonical seed.

Does not replay every level-5 candidate (there are 128) -- that is unnecessary cost once
one or two per fault have been confirmed or have exhausted the arms with structural hits.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
POOLS_DIR = HERE / "data" / "pools"

sys.path.insert(0, str(HERE))
from replay_and_detect import confirm_fault  # noqa: E402

PREFLIGHT = json.loads((HERE / "data" / "preflight_scan_result.json").read_text())
CANDIDATES = PREFLIGHT["level5_candidates"]


def load_trace(arm, pool, trace_idx):
    traces = json.loads((POOLS_DIR / f"arm_{arm}" / f"pool_{pool}.json").read_text())
    return traces[trace_idx]


def candidates_for(fault, arm=None, limit=None):
    out = [c for c in CANDIDATES if c["fault"] == fault and (arm is None or c["arm"] == arm)]
    return out[:limit] if limit else out


def pick_selection():
    """Explicit, documented selection: up to 1 natural (Arm A) + 1 motif-guided (Arm B)
    candidate per fault where available, plus exactly 1 Arm C (seeded) candidate per fault
    as a control/completeness check. Faults with zero A/B level-5 hits get only the Arm C
    candidate (that absence is itself reported, not hidden)."""
    selection = []
    for fault in ["B1", "B2", "B3", "B4", "B5", "B6"]:
        # B2 is the headline case: natural AND motif-guided traces reach structural level 5
        # unusually often (27/50 in Arm A, 39/50 in Arm B) -- take 2 examples from each of A/B
        # for it specifically to see if that structural frequency carries through to real
        # detection; every other fault gets at most 1 from each arm.
        a_limit = 2 if fault == "B2" else 1
        b_limit = 2 if fault == "B2" else 1
        a_hits = candidates_for(fault, "A", limit=a_limit)
        b_hits = candidates_for(fault, "B", limit=b_limit)
        c_hits = candidates_for(fault, "C", limit=1)
        selection.extend(a_hits + b_hits + c_hits)
    return selection


def main():
    selection = pick_selection()
    print(f"Selected {len(selection)} candidates for real-SUT confirmation "
          f"(from {len(CANDIDATES)} total level-5 structural hits).")
    results = []
    for c in selection:
        trace = load_trace(c["arm"], c["pool"], c["trace_idx"])
        label = f"arm{c['arm']}_pool{c['pool']}_trace{c['trace_idx']}"
        try:
            r = confirm_fault(c["fault"], trace, label)
            results.append({
                "fault": c["fault"], "arm": c["arm"], "pool": c["pool"], "trace_idx": c["trace_idx"],
                "run_label": label,
                "confirmed": r["confirmed_new_real_sut_detection"],
                "reachable": r["reachable"],
                "healthy_activated": r["healthy_activated"],
                "faulty_activated": r["faulty_activated"],
            })
        except Exception as exc:
            print(f"[{c['fault']}] {label}: REPLAY INFRA ERROR ({type(exc).__name__}: {exc}) -- "
                  f"not a fault-detection result, recorded separately.")
            results.append({
                "fault": c["fault"], "arm": c["arm"], "pool": c["pool"], "trace_idx": c["trace_idx"],
                "run_label": label,
                "confirmed": False, "reachable": None,
                "healthy_activated": None, "faulty_activated": None,
                "infra_error": f"{type(exc).__name__}: {exc}",
            })

    by_fault = {}
    for r in results:
        by_fault.setdefault(r["fault"], []).append(r)

    print("\n=== Per-fault real-SUT confirmation summary (generated-pool candidates) ===")
    fault_any_confirmed = {}
    for fault, rs in by_fault.items():
        any_confirmed = any(r["confirmed"] for r in rs)
        fault_any_confirmed[fault] = any_confirmed
        print(f"  {fault}: {len(rs)} candidates tried, any confirmed = {any_confirmed}")
        for r in rs:
            print(f"    arm={r['arm']} pool={r['pool']} trace_idx={r['trace_idx']} "
                  f"reachable={r['reachable']} healthy_act={r['healthy_activated']} "
                  f"faulty_act={r['faulty_activated']} confirmed={r['confirmed']}")

    out_path = HERE / "data" / "replay_evidence" / "generated_pool_candidates_summary.json"
    out_path.write_text(json.dumps({
        "selection_policy": "<=1 Arm A + <=1 Arm B + 1 Arm C level-5 candidate per fault "
                             "(B2: explicit extra A/B example)",
        "n_candidates_tried": len(results),
        "n_total_level5_candidates_available": len(CANDIDATES),
        "per_fault_any_confirmed": fault_any_confirmed,
        "results": results,
    }, indent=2))
    print(f"\nWrote summary to {out_path}")


if __name__ == "__main__":
    main()
