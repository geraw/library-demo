"""
Phase 10B: descriptive analysis of the real detection matrix (Section 12 -- State
Feature association, kept strictly descriptive: "correlation is not proof of
causation", per the task's own explicit warning). Reads reports/phase10b_detection_matrix.json
(the post-fix, authoritative one) and prints:
  - per-mutant classification counts, overall and per dataset.
  - per-mutant: which ground-truth State Features occur in DETECTED traces vs.
    NOT_DETECTED traces (necessary/sufficient framing, descriptive only).
  - per-mutant: whether any single feature is present in literally every DETECTED
    trace (candidate "necessary in this sample") and/or whether a feature's presence
    alone never implies detection (i.e. not sufficient).
"""
import json
import os
import sys
from collections import Counter, defaultdict

MATRIX_PATH = os.path.join(os.path.dirname(__file__), "reports", "phase10b_detection_matrix.json")

RELEVANT_FEATURES_BY_MUTANT = {
    "M1": ["LOAN_BLOCKED_VIA_USER_ONLY", "LOAN_BLOCKED_VIA_BOOK_ONLY", "LOAN_BLOCKED_VIA_BOTH"],
    "M2": ["DELETE_BLOCKED_BY_HOLD_ONLY", "HOLD_WITHOUT_LOAN"],
    "M3": ["DELETE_BLOCKED_BY_HOLD_ONLY", "HOLD_WITHOUT_LOAN"],
    "M4": ["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"],
}


def main(path=MATRIX_PATH):
    d = json.load(open(path, encoding="utf-8"))
    rows = d["rows"]
    print(f"Loaded {len(rows)} traces from {path}\n")

    for mutant in ["M1", "M2", "M3", "M4"]:
        print(f"=== {mutant} ===")
        overall = Counter(r["mutants"][mutant]["classification"] for r in rows)
        print("  overall:", dict(overall))
        by_ds = defaultdict(Counter)
        for r in rows:
            by_ds[r["dataset"]][r["mutants"][mutant]["classification"]] += 1
        for ds, c in by_ds.items():
            print(f"    {ds}: {dict(c)}")

        detected = [r for r in rows if r["mutants"][mutant]["classification"] == "DETECTED"]
        not_detected = [r for r in rows if r["mutants"][mutant]["classification"] == "NOT_DETECTED"]
        inconclusive = [r for r in rows if r["mutants"][mutant]["classification"] == "INCONCLUSIVE"]
        invalid = [r for r in rows if r["mutants"][mutant]["classification"] == "INVALID_BASELINE"]
        print(f"  n_detected={len(detected)} n_not_detected={len(not_detected)} n_inconclusive={len(inconclusive)} n_invalid_baseline={len(invalid)}")

        for feat in RELEVANT_FEATURES_BY_MUTANT.get(mutant, []):
            det_with = sum(1 for r in detected if feat in r["ground_truth_state_features_observed"])
            nd_with = sum(1 for r in not_detected if feat in r["ground_truth_state_features_observed"])
            print(f"    feature {feat}: present in {det_with}/{len(detected)} DETECTED traces, "
                  f"{nd_with}/{len(not_detected)} NOT_DETECTED traces")
        print()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else MATRIX_PATH)
