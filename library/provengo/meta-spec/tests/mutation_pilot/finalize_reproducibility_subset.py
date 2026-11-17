"""
Builds the Phase 10B Section 13 reproducibility subset directly from the real,
final detection matrix -- one DETECTED and one NOT_DETECTED example per mutant
(deliberately not cherry-picking only successful kills, per the task's explicit
instruction), preferring the first stable match found. Documents exactly which real
trace/classification each pick reproduces.
"""
import json
import os

MATRIX_PATH = os.path.join(os.path.dirname(__file__), "reports", "phase10b_detection_matrix.json")


def build_subset():
    d = json.load(open(MATRIX_PATH, encoding="utf-8"))
    rows = d["rows"]
    subset = []
    for mutant in ["M1", "M2", "M3", "M4"]:
        detected = next((r for r in rows if r["mutants"][mutant]["classification"] == "DETECTED"), None)
        not_detected = next((r for r in rows if r["mutants"][mutant]["classification"] == "NOT_DETECTED"), None)
        if detected:
            subset.append((detected["trace_file"], detected["trace_index"], mutant, "DETECTED"))
        if not_detected:
            subset.append((not_detected["trace_file"], not_detected["trace_index"], mutant, "NOT_DETECTED"))
    return subset


if __name__ == "__main__":
    for entry in build_subset():
        print(entry)
