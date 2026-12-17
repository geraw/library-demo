"""Phase 3 Experiment A: secondary primary ranking function hy2ProfileBLinearRankingFunction,
parameterized by feature set (A/B/C), mirroring ranking_framework_v5/src/select_ensemble_hy3.py's
exact approach and disclosure style for the identical reason: the live CLI's ranking functions
read STATE_FEATURES as a hardcoded 5-feature constant with no flag to substitute a different list,
and ensemble-code.js must not be edited, so this is a research-layer reimplementation of
hy2ProfileBLinearRankingFunction's EXACT formula (ensemble-code.js:652-654, 579-587, 570, 592-595),
read not modified, parameterized by feature set.

hy2ProfileBLinear formula:
    freq(count, size) = count / size                                   [size > 0, else 0]
    state_term(F, w)  = [ sum over f in F of w[f] * freq(count_f, size) ] / [ sum over f in F of w[f] ]
    ctd_term           = (# CTD units hit) / 26
    score              = 100 * (0.6 * state_term(F, w) + 0.4 * ctd_term)

CRITICAL DISCLOSED LIMITATION (identical in kind to select_ensemble_hy3.py's): PILOT_PROFILE_B
(ensemble-code.js:592-595) has no entries for the 2 new features. Extension rule, frozen before
this script touched any pool and before any fault outcome was observed: each new feature gets the
MEAN of PILOT_PROFILE_B's five weights (mean(2,1,2,1,4) = 2.0) -- same neutral-mean convention
Phase 5 already used for PROFILE_A, applied consistently here for PROFILE_B.
"""
from __future__ import annotations
import itertools
import json
import sys

PILOT_PROFILE_B = {
    "LOAN_BLOCKED": 2,
    "BOOK_LOANED_WITH_ACTIVE_HOLD": 1,
    "LOAN_AND_HOLD_SAME_PAIR": 2,
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS": 1,
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS": 4,
}
_NEUTRAL_WEIGHT = sum(PILOT_PROFILE_B.values()) / len(PILOT_PROFILE_B)  # 2.0, frozen before use
EXTENDED_PROFILE_B = {
    **PILOT_PROFILE_B,
    "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS": _NEUTRAL_WEIGHT,
    "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK": _NEUTRAL_WEIGHT,
}


def linear_freq(count: int, size: int) -> float:
    return count / size if size > 0 else 0.0


def hybrid_state(per_trace_hits: list[dict], features: list[str], weights: dict) -> float:
    size = len(per_trace_hits)
    num = 0.0
    den = 0.0
    for f in features:
        w = weights[f]
        count = sum(1 for hits in per_trace_hits if hits.get(f))
        num += w * linear_freq(count, size)
        den += w
    return num / den


def ctd_term(per_trace_ctd: list[list[str]], universe_size: int) -> float:
    union = set()
    for units in per_trace_ctd:
        union.update(units)
    return len(union) / universe_size


def score(indices, extraction: dict, features: list[str]) -> float:
    hits = [extraction["perTrace"][i]["stateHits"] for i in indices]
    ctds = [extraction["perTrace"][i]["ctdUnitsHit"] for i in indices]
    state = hybrid_state(hits, features, EXTENDED_PROFILE_B)
    ctd = ctd_term(ctds, extraction["ctdUniverseSize"])
    return 100.0 * (0.6 * state + 0.4 * ctd)


def select(extraction: dict, features: list[str], size: int = 5):
    n = extraction["poolSize"]
    best_score = None
    best_combo = None
    tied_combos = []
    for combo in itertools.combinations(range(n), size):
        s = score(combo, extraction, features)
        if best_score is None or s > best_score + 1e-12:
            best_score = s
            best_combo = combo
            tied_combos = [combo]
        elif abs(s - best_score) <= 1e-12:
            tied_combos.append(combo)
    chosen = min(tied_combos)
    return {
        "selected_indices": list(chosen),
        "score": best_score,
        "num_exact_ties": len(tied_combos),
        "tied_combos": [list(c) for c in tied_combos[:50]],
    }


def main():
    extraction_path, features_key, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(extraction_path, encoding="utf-8") as fh:
        extraction = json.load(fh)
    configs = {
        "A": extraction["originalFeatures"],
        "B": extraction["newFeatures"],
        "C": extraction["originalFeatures"] + extraction["newFeatures"],
    }
    features = configs[features_key]
    result = select(extraction, features, size=5)
    result["approach"] = features_key
    result["features_used"] = features
    result["pool_path"] = extraction["poolPath"]
    result["ranking_function"] = "hy2ProfileBLinearRankingFunction (research-layer reimpl, extended profile)"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print(f"[hy2] Approach {features_key}: selected {result['selected_indices']} score={result['score']:.6f} "
          f"ties={result['num_exact_ties']}")


if __name__ == "__main__":
    main()
