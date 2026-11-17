"""Phase 12 Question 5 cross-reference: join the real event-level trigger scan
(q5_event_scan.py) against the detection matrices, for covered-but-undetected traces."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MUTATION_PILOT = os.path.normpath(os.path.join(HERE, "..", "..", "mutation_pilot"))

with open(os.path.join(HERE, "_q5_triggers.json")) as f:
    TRIGGERS = json.load(f)

with open(os.path.join(MUTATION_PILOT, "reports", "phase10b_detection_matrix.json")) as f:
    M10B = json.load(f)
with open(os.path.join(MUTATION_PILOT, "reports", "phase11b_detection_matrix.json")) as f:
    M11B = json.load(f)

ALL_ROWS = M10B["rows"] + M11B["rows"]

RELEVANT_FEATURES = {
    "M1": ["LOAN_BLOCKED_VIA_USER_ONLY", "LOAN_BLOCKED_VIA_BOOK_ONLY", "LOAN_BLOCKED_VIA_BOTH"],
    "M2": ["HOLD_WITHOUT_LOAN", "DELETE_BLOCKED_BY_HOLD_ONLY"],
    "M3": ["HOLD_WITHOUT_LOAN", "DELETE_BLOCKED_BY_HOLD_ONLY"],
    "M4": ["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"],
}

print("=== Question 5: state-reached vs. operation-triggered (real event-level evidence) ===\n")

summary = {}
for mutant, feats in RELEVANT_FEATURES.items():
    covered_undetected = []
    for row in ALL_ROWS:
        if mutant not in row["mutants"]:
            continue
        gt = set(row["ground_truth_state_features_observed"])
        feature_present = any(f in gt for f in feats)
        not_detected = row["mutants"][mutant]["classification"] == "NOT_DETECTED"
        if feature_present and not_detected:
            key = f"{row['trace_file']}#{row['trace_index']}"
            trig = TRIGGERS.get(key, {}).get(mutant, None)
            covered_undetected.append((key, trig))

    n_total = len(covered_undetected)
    n_never_triggered = sum(1 for _, t in covered_undetected if t is False)
    n_triggered_anyway = sum(1 for _, t in covered_undetected if t is True)
    summary[mutant] = {
        "n_covered_but_not_detected": n_total,
        "n_never_attempted_triggering_op": n_never_triggered,
        "n_attempted_triggering_op_but_still_not_detected": n_triggered_anyway,
    }
    print(f"{mutant} (relevant feature(s): {feats}):")
    print(f"  Traces with feature present AND classification=NOT_DETECTED: {n_total}")
    print(f"  -> never attempted the real-vs-real triggering operation at all: {n_never_triggered} ({n_never_triggered/n_total*100:.1f}%)" if n_total else "  (none)")
    print(f"  -> DID attempt the triggering operation, but still not detected: {n_triggered_anyway} ({n_triggered_anyway/n_total*100:.1f}%)" if n_total else "")
    print()

with open(os.path.join(HERE, "_q5_summary.json"), "w") as f:
    json.dump(summary, f, indent=2)
print("Written _q5_summary.json")
