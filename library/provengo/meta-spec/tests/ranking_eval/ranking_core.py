"""
Phase 11A offline ranking evaluation - core data model and scoring functions.

Reads the FROZEN Phase 10B detection matrix
(../mutation_pilot/reports/phase10b_detection_matrix.json) as input. Does not
touch the SUT, any mutant, the replay driver, dal.js, lib_stories.js, or
ensemble-code.js. Does not generate new traces.

This module is pure, deterministic, offline analysis code.
"""
import json
import itertools
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DETECTION_MATRIX_PATH = os.path.join(
    HERE, "..", "mutation_pilot", "reports", "phase10b_detection_matrix.json"
)

# Phase 5.1's frozen CORE set: all 9 proposed features minus
# DELETE_BLOCKED_BY_HOLD_ONLY (proven logically implied by HOLD_WITHOUT_LOAN,
# Phase 3/4.2/5.1) minus LOAN_BLOCKED_VIA_BOTH (treated as the secondary
# tiebreaker B(E), not part of the primary lexicographic tuple).
CORE_FEATURES = [
    "MULTI_USER_BOOK_RELATIONS",
    "USER_WITH_TWO_BOOKS",
    "HOLD_WITHOUT_LOAN",
    "LOAN_BLOCKED_VIA_USER_ONLY",
    "LOAN_BLOCKED_VIA_BOOK_ONLY",
    "BOOK_LOANED_WITH_ACTIVE_HOLD",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
]
SECONDARY_FEATURE = "LOAN_BLOCKED_VIA_BOTH"

# The actual current production STATE_FEATURES list (ensemble-code.js:5-10),
# unchanged since before this whole research program began.
PRODUCTION_FEATURES = [
    "BOOK_DELETE_ELIGIBLE",
    "USER_DELETE_ELIGIBLE",
    "LOAN_CREATABLE",
    "HOLD_WITHOUT_LOAN",
    "MULTI_USER_BOOK_RELATIONS",
    "USER_WITH_TWO_BOOKS",
]

MUTANTS = ["M1", "M2", "M3", "M4"]
# Defect families per Phase 7/8/10B: M2 and M3 are the user-side/book-side
# instances of the SAME deletion-guard invariant - one family, not two.
FAMILIES = {
    "F1_loan_exclusivity": ["M1"],
    "F2_deletion_guard": ["M2", "M3"],
    "F3_hold_multiplicity": ["M4"],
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
    """Load all traces from the frozen Phase 10B detection matrix, grouped
    into independent pools keyed by source trace_file (each trace_file is one
    independent `provengo sample` invocation of 10 traces - confirmed in
    Phases 4/4.2/10B)."""
    with open(DETECTION_MATRIX_PATH) as f:
        data = json.load(f)
    rows = data["rows"]
    traces_by_file = {}
    for row in rows:
        traces_by_file.setdefault(row["trace_file"], []).append(Trace(row))
    for fn, traces in traces_by_file.items():
        traces.sort(key=lambda t: t.trace_index)
    return data, traces_by_file


# ---------------------------------------------------------------------------
# Ensemble-level coverage statistics (ground truth, CORE features)
# ---------------------------------------------------------------------------

def core_counts(ensemble_traces, features=CORE_FEATURES):
    """c_i(E) for i in `features`: number of the 5 traces whose
    ground-truth-observed feature set contains feature i."""
    return {f: sum(1 for t in ensemble_traces if f in t.features_gt) for f in features}


def L_vector(ensemble_traces):
    counts = core_counts(ensemble_traces)
    return tuple(sorted(counts[f] for f in CORE_FEATURES))


def B_value(ensemble_traces):
    return sum(1 for t in ensemble_traces if SECONDARY_FEATURE in t.features_gt)


def breadth(ensemble_traces):
    counts = core_counts(ensemble_traces)
    return sum(1 for f in CORE_FEATURES if counts[f] >= 1)


def total_repeated(ensemble_traces):
    counts = core_counts(ensemble_traces)
    return sum(counts[f] for f in CORE_FEATURES)


def production_marker_score(ensemble_traces):
    """Exact reimplementation of ensemble-code.js's distinctStateFeaturesHit/
    rankingFunction: a SET union of markers actually fired anywhere in the
    ensemble (not a per-trace count), restricted to the 6 production
    PRODUCTION_FEATURES, as a 0-100 score. Deliberately uses `.markers`
    (actual emitted Ctrl.doMark events), not `.features_gt` (independent
    ground-truth reconstruction) - this is what the real production function
    reads, so Method E must use the same input the real code would."""
    hit = set()
    for t in ensemble_traces:
        hit |= (t.markers & set(PRODUCTION_FEATURES))
    return (len(hit) / len(PRODUCTION_FEATURES)) * 100.0


# ---------------------------------------------------------------------------
# Detection metrics - computed ONLY after an ensemble has been selected
# ---------------------------------------------------------------------------

def mutants_detected(ensemble_traces):
    """Union: a mutant counts as detected by the ensemble if ANY of its 5
    traces individually detected it (Phase 10B's per-trace classification)."""
    return {m for m in MUTANTS if any(t.mutant_detected[m] for t in ensemble_traces)}


def D_mutant(ensemble_traces):
    return len(mutants_detected(ensemble_traces))


def families_detected(ensemble_traces, mutants_set=None, families=FAMILIES):
    if mutants_set is None:
        mutants_set = mutants_detected(ensemble_traces)
    return {fam for fam, ms in families.items() if any(m in mutants_set for m in ms)}


def D_family(ensemble_traces, families=FAMILIES):
    return len(families_detected(ensemble_traces, families=families))


# ---------------------------------------------------------------------------
# Tie-breaking - deterministic, mutation-blind, documented, fixed in advance
# ---------------------------------------------------------------------------

def tiebreak_key_primary(ensemble_traces):
    """Primary documented tie-break rule: prefer the ensemble with the LOWEST
    sum of trace_index (an arbitrary but fixed, mutation-blind, deterministic
    rule - never touches mutant_detected)."""
    return sum(t.trace_index for t in ensemble_traces)


def tiebreak_key_alternative(ensemble_traces):
    """Alternative tie-break rule used ONLY for the Section 15A sensitivity
    check: prefer the HIGHEST sum of trace_index instead. Still mutation-
    blind and deterministic - just a different arbitrary convention, to test
    whether the primary results are an artifact of the specific tie-break
    chosen."""
    return -sum(t.trace_index for t in ensemble_traces)


def all_ensembles(pool_traces, size=5):
    for combo in itertools.combinations(pool_traces, size):
        yield combo


def select_by(pool_traces, score_fn, tiebreak_fn=tiebreak_key_primary, size=5):
    """Exhaustively score every C(len(pool),size) ensemble by score_fn
    (higher preferred), break ties with tiebreak_fn (lower preferred), and
    return (selected_ensemble, selected_score). Use count_ties_at_top
    separately to find out how many ensembles tied at the best score before
    the tiebreak was applied."""
    best = None
    best_score = None
    best_tb = None
    for combo in all_ensembles(pool_traces, size):
        score = score_fn(combo)
        tb = tiebreak_fn(combo)
        if best is None or score > best_score or (score == best_score and tb < best_tb):
            best = combo
            best_score = score
            best_tb = tb
    return best, best_score


def count_ties_at_top(pool_traces, score_fn, size=5):
    """Count how many distinct ensembles achieve the single best score under
    score_fn, before any tie-break is applied - a measure of how much the
    tie-break rule actually had to do."""
    best_score = None
    count = 0
    for combo in all_ensembles(pool_traces, size):
        score = score_fn(combo)
        if best_score is None or score > best_score:
            best_score = score
            count = 1
        elif score == best_score:
            count += 1
    return best_score, count
