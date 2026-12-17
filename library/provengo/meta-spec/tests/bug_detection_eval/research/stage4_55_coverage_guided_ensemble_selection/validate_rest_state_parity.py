"""Stage 4.55 Part 4.3: parity validation of the existing REST-based State 4/5/9 reconstruction
(official_states_detector.py, Stage 4.51) against real native Ctrl.marker ground truth, on the
50-trace Arm A natural corpus (Stage 4.51/4.54's existing pool files -- reused, not regenerated).
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation" / "states"))
sys.path.insert(0, str(EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation" / "motifs"))

from official_states_detector import detect_state4, detect_state5, detect_state9  # noqa: E402

FEATURE_TO_DETECTOR = {
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS": detect_state4,
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS": detect_state5,
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS": detect_state9,
}


def native_markers(trace):
    out = set()
    for e in trace:
        d = e.get("data", {})
        if d.get("lib") == "Ctrl" and d.get("verb") == "marker":
            out.add(d.get("value"))
    return out


def main():
    confusion = {f: {"TP": 0, "FP": 0, "FN": 0, "TN": 0} for f in FEATURE_TO_DETECTOR}
    disagreements = []
    n = 0
    for i in range(1, 6):
        pool = json.loads((EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation"
                            / "data" / "pools" / "arm_a" / f"pool_{i}.json").read_text())
        for j, trace in enumerate(pool):
            n += 1
            native = native_markers(trace)
            for feature, detector in FEATURE_TO_DETECTOR.items():
                truth = feature in native
                pred = detector(trace)["present"]
                if truth and pred:
                    confusion[feature]["TP"] += 1
                elif truth and not pred:
                    confusion[feature]["FN"] += 1
                    disagreements.append({"pool": i, "idx": j, "feature": feature, "kind": "FN"})
                elif not truth and pred:
                    confusion[feature]["FP"] += 1
                    disagreements.append({"pool": i, "idx": j, "feature": feature, "kind": "FP"})
                else:
                    confusion[feature]["TN"] += 1

    print(f"n_traces={n}")
    for feature, c in confusion.items():
        total = sum(c.values())
        acc = (c["TP"] + c["TN"]) / total
        print(f"{feature}: TP={c['TP']} FP={c['FP']} FN={c['FN']} TN={c['TN']} accuracy={acc:.3f}")
    print("disagreements:", disagreements)

    out = {"n_traces": n, "confusion": confusion, "disagreements": disagreements}
    (HERE / "data").mkdir(exist_ok=True, parents=True)
    (HERE / "data" / "rest_state_parity_validation.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
