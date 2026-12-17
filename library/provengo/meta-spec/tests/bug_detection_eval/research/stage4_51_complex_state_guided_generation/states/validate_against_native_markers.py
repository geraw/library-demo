"""Stage 4.51 section 5: cross-validates the independently re-derived
states/official_states_detector.py (ported mechanically from lib_stories.js's bthread
conditions, not from any prior reconstruction script) against the REAL native Ctrl marker
events already present in Arm A and Arm B's traces -- these came straight out of a genuine
`provengo sample` run with the real model attached, so the marker IS the ground truth
ensemble-code.js itself reads. This is the direct, non-circular validation Stage 4.50/4.47
asked for: it does not depend on, or reuse, the old 5-feature REST reconstruction script.

Arm C (seeded) traces have NO native markers at all (they were synthesized directly as REST
events via TraceRecorder, never run through the real Provengo/Rhino engine) -- that absence
is itself expected and reported, not an error.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
POOLS_DIR = STAGE_DIR / "data" / "pools"

sys.path.insert(0, str(HERE))
from official_states_detector import STATE_DETECTORS  # noqa: E402

NATIVE_MARKER_NAME = {
    "state4": "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "state5": "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "state9": "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS",
}


def native_marker_present(trace, marker_name):
    for ev in trace:
        d = ev.get("data", {})
        if d.get("lib") == "Ctrl" and d.get("verb") == "marker" and d.get("value") == marker_name:
            return True
    return False


def load_all_traces(arm):
    traces = []
    for pool_idx in range(1, 6):
        traces.extend(json.loads((POOLS_DIR / f"arm_{arm}" / f"pool_{pool_idx}.json").read_text()))
    return traces


def main():
    report = {}
    for arm in ["A", "B"]:
        traces = load_all_traces(arm)
        n = len(traces)
        has_any_marker = sum(1 for t in traces if any(
            e.get("data", {}).get("lib") == "Ctrl" for e in t))
        per_state = {}
        for state_key, marker_name in NATIVE_MARKER_NAME.items():
            tp = fp = tn = fn = 0
            for t in traces:
                native = native_marker_present(t, marker_name)
                ported = STATE_DETECTORS[state_key](t)["present"]
                if native and ported:
                    tp += 1
                elif ported and not native:
                    fp += 1
                elif native and not ported:
                    fn += 1
                else:
                    tn += 1
            per_state[state_key] = {"true_positive": tp, "false_positive": fp,
                                     "false_negative": fn, "true_negative": tn}
        report[arm] = {"n_traces": n, "n_traces_with_any_ctrl_event": has_any_marker,
                        "per_state_confusion": per_state}

    out_path = STAGE_DIR / "data" / "state_detector_native_marker_validation.json"
    out_path.write_text(json.dumps(report, indent=2))

    print("Ported state4/5/9 detector vs native Ctrl marker ground truth:")
    for arm, r in report.items():
        print(f"\n  Arm {arm} (n={r['n_traces']}, traces with >=1 Ctrl event: "
              f"{r['n_traces_with_any_ctrl_event']}):")
        for state_key, conf in r["per_state_confusion"].items():
            print(f"    {state_key}: {conf}")
    print(f"\nWrote full report to {out_path}")


if __name__ == "__main__":
    main()
