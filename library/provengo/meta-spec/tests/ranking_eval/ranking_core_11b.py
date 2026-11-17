"""
Phase 11B core data model - same CORE/B(E)/L(E) scoring functions as ranking_core.py
(imported, not duplicated), but a separate Trace/load_traces for the Phase 11B
detection matrix, which has FIVE mutants (M1-M5, M5 new this phase) instead of
Phase 11A's four. Kept as a separate module so Phase 11A's own frozen report/schema
(4-mutant phase10b_detection_matrix.json) is never touched or reinterpreted.
"""
import json
import os

from ranking_core import (  # noqa: F401  (re-exported for callers)
    core_counts, L_vector, B_value, breadth, total_repeated,
    production_marker_score, all_ensembles, select_by, count_ties_at_top,
    tiebreak_key_primary, tiebreak_key_alternative,
    CORE_FEATURES, SECONDARY_FEATURE, PRODUCTION_FEATURES,
)

HERE = os.path.dirname(os.path.abspath(__file__))
DETECTION_MATRIX_PATH = os.path.join(
    HERE, "..", "mutation_pilot", "reports", "phase11b_detection_matrix.json"
)

MUTANTS = ["M1", "M2", "M3", "M4", "M5"]
# M2+M3 remain one family (same deletion-guard invariant). M5 (new, Phase 11B) is a
# genuinely distinct referential-integrity family.
FAMILIES = {
    "F1_loan_exclusivity": ["M1"],
    "F2_deletion_guard": ["M2", "M3"],
    "F3_hold_multiplicity": ["M4"],
    "F4_referential_integrity": ["M5"],
}


class Trace:
    __slots__ = ("dataset", "trace_file", "trace_index", "features_gt",
                 "markers", "mutant_detected")

    def __init__(self, row):
        self.dataset = row["dataset"]
        self.trace_file = row["trace_file"]
        self.trace_index = row["trace_index"]
        self.features_gt = set(row["ground_truth_state_features_observed"])
        self.markers = set(row["ground_truth_markers_fired"])
        self.mutant_detected = {
            m: (row["mutants"][m]["classification"] == "DETECTED")
            for m in MUTANTS
        }

    @property
    def id(self):
        return (self.dataset, self.trace_file, self.trace_index)

    def __repr__(self):
        return f"Trace({self.trace_file}#{self.trace_index})"


def load_traces():
    with open(DETECTION_MATRIX_PATH) as f:
        data = json.load(f)
    rows = data["rows"]
    traces_by_file = {}
    for row in rows:
        traces_by_file.setdefault(row["trace_file"], []).append(Trace(row))
    for fn, traces in traces_by_file.items():
        traces.sort(key=lambda t: t.trace_index)
    return data, traces_by_file


def mutants_detected(ensemble_traces):
    return {m for m in MUTANTS if any(t.mutant_detected[m] for t in ensemble_traces)}


def D_mutant(ensemble_traces):
    return len(mutants_detected(ensemble_traces))


def families_detected(ensemble_traces, mutants_set=None, families=FAMILIES):
    if mutants_set is None:
        mutants_set = mutants_detected(ensemble_traces)
    return {fam for fam, ms in families.items() if any(m in mutants_set for m in ms)}


def D_family(ensemble_traces, families=FAMILIES):
    return len(families_detected(ensemble_traces, families=families))
