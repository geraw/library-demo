"""
Phase 14B common, symmetric ensemble-selection rule.

Does NOT modify or import ranking_eval/ranking_core.py's historical L_vector/B_value/select_by -
those stay frozen and untouched. This module defines a NEW, separate rule used only for the
later suspicious-vs-basic comparison (Phase 14B Section 13 / Deliverable J), specifically so
neither feature set gets a structural advantage from a feature-specific secondary bonus the other
set cannot have.

The historical ranking (ranking_core.py) treats CORE_FEATURES as a primary sorted-tuple
lexicographic (MIN-oriented) vector, with LOAN_BLOCKED_VIA_BOTH carved out as a special secondary
tiebreak B(E) available ONLY to that feature set. The basic baseline has no feature that plays an
equivalent role, so reusing that exact two-tier shape here would be asymmetric by construction,
not a fair test of "feature set choice" per Section 13 of the Phase 14B task. This module's rule
instead treats EVERY feature in a given set uniformly, with no carve-out, so it is literally the
same function applied to either feature list.
"""
import itertools


def feature_counts(ensemble_traces, features):
    """c_i(E) for i in `features`: how many of the ensemble's traces have each feature true in
    their ground-truth-observed feature set. `ensemble_traces` items must expose a
    `.features_gt` set-like attribute (or dict with that key) - deliberately duck-typed so this
    works against either phase14b_verifier.py's own trace objects or ranking_eval's Trace class."""
    def has(t, f):
        gt = t.features_gt if hasattr(t, "features_gt") else t["features_gt"]
        return f in gt
    return {f: sum(1 for t in ensemble_traces if has(t, f)) for f in features}


def generic_L_vector(ensemble_traces, features):
    """Sorted tuple of per-feature counts over `features`, generalizing ranking_core.py's
    L_vector to an arbitrary feature list with no secondary/tertiary carve-out. Python tuple
    comparison (lexicographic) prefers the tuple with the higher first-differing element, so
    sorting ascending makes index 0 the current minimum - maximizing that minimum first is the
    MIN-oriented behavior this rule is meant to generalize."""
    counts = feature_counts(ensemble_traces, features)
    return tuple(sorted(counts[f] for f in features))


def generic_breadth(ensemble_traces, features):
    counts = feature_counts(ensemble_traces, features)
    return sum(1 for f in features if counts[f] >= 1)


def tiebreak_sum_trace_index(ensemble_traces):
    """Same deterministic, mutation-blind convention as
    ranking_eval/ranking_core.py's tiebreak_key_primary (lower preferred) - re-declared here
    rather than imported, to keep this module runnable without a path dependency on
    ranking_eval/."""
    def idx(t):
        return t.trace_index if hasattr(t, "trace_index") else t["trace_index"]
    return sum(idx(t) for t in ensemble_traces)


def all_ensembles(pool_traces, size=5):
    for combo in itertools.combinations(pool_traces, size):
        yield combo


def select_by_feature_set(pool_traces, features, size=5):
    """Select the ensemble maximizing generic_L_vector over `features`, tie-broken by the lowest
    sum of trace_index. Exhaustive over all C(len(pool), size) ensembles - same exhaustive-search
    convention as ranking_core.py's select_by, not a heuristic search."""
    best = None
    best_score = None
    best_tb = None
    for combo in all_ensembles(pool_traces, size):
        score = generic_L_vector(combo, features)
        tb = tiebreak_sum_trace_index(combo)
        if best is None or score > best_score or (score == best_score and tb < best_tb):
            best = combo
            best_score = score
            best_tb = tb
    return best, best_score


def count_ties_at_top(pool_traces, features, size=5):
    best_score = None
    count = 0
    for combo in all_ensembles(pool_traces, size):
        score = generic_L_vector(combo, features)
        if best_score is None or score > best_score:
            best_score = score
            count = 1
        elif score == best_score:
            count += 1
    return best_score, count
