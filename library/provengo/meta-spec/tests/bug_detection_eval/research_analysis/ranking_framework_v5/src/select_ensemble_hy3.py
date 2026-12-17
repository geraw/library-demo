"""Phase 5 section 8: second, mathematically-distinct ranking function for the A/B/C cross-check.

Reimplements hy3ProfileALogRankingFunction's EXACT formula from ensemble-code.js (read, not
modified -- ensemble-code.js:663-665, 579-587, 571, 596-599) in the research layer, parameterized
by feature set, for the same reason select_ensemble.py (mink5) was: the live CLI's ranking
functions read STATE_FEATURES as a hardcoded 5-feature constant with no flag to substitute a
different list, and ensemble-code.js must not be edited.

Why hy3ProfileALog (brief section 8 -- "prefer a function with a genuinely different treatment of
repetition/balance/minimum/aggregation", "justify mathematically before running it"):
  - mink5 (primary): per-feature credit is MIN(count,5)/5 -- a HARD CAP, unweighted average over
    features (treats every feature equally).
  - hy3ProfileALog (this file): per-feature credit is log(1+count)/log(1+size) -- a SMOOTH,
    DIMINISHING-RETURNS damping (no hard cap at all), and features are NOT averaged equally -- each
    is scaled by a fixed "importance" weight (PILOT_PROFILE_A) before averaging.
  These are two different mechanisms along two different axes (capping vs. log-damping;
  unweighted vs. importance-weighted), satisfying the brief's distinctness requirement. Chosen
  over hy2ProfileBLinear (the other candidate Phase 4 scoped as a stretch goal) because
  hy2's linear freqFn is mathematically closer to mink5's unsaturating-until-the-cap behavior at
  low counts, whereas log-damping is the more different of the two available alternatives.

CRITICAL DISCLOSED LIMITATION: PILOT_PROFILE_A (ensemble-code.js:596-599) assigns importance
weights to the 5 ORIGINAL features only -- it was authored before the 2 new features existed, so
it has no entries for CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS or
USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK. Approaches B and C therefore cannot use the real,
unmodified PILOT_PROFILE_A as-is -- it must be EXTENDED. The extension rule used here, decided and
frozen BEFORE this script was run against any pool and BEFORE any fault outcome was observed:
each new feature receives the MEAN of PILOT_PROFILE_A's five existing weights
(mean(1,3,3,3,1) = 2.2), a neutral choice that neither privileges nor penalizes the new features
relative to the existing profile's own scale. This is a necessary, disclosed, pre-registered
judgment call -- NOT derived from bug-detection evidence, exactly as PILOT_PROFILE_A's own
docstring already says about the original 5 weights. Unlike mink5 (which has a real CLI run to
validate the reimplementation against for approach A), this extended profile has no production
counterpart for B/C -- there is nothing in ensemble-code.js to validate the extension against,
only the mathematical formula's correct application, which IS validated (see
tests/test_select_ensemble_hy3.py).

hy3ProfileALog formula (ensemble-code.js:663-665 / pilotHybridFrequencyImportance:579-587 /
pilotLogFreq:571):
    freq(count, size) = log(1 + count) / log(1 + size)              [size > 0, else 0]
    state_term(F, w)  = [ sum over f in F of w[f] * freq(count_f, size) ] / [ sum over f in F of w[f] ]
    ctd_term           = (# CTD units hit) / 26                       <- identical code path to mink5's
    score              = 100 * (0.5 * state_term(F, w) + 0.5 * ctd_term)
"""
from __future__ import annotations
import itertools
import json
import math
import sys

# ensemble-code.js:596-599, copied verbatim (read, not modified in its source file).
PILOT_PROFILE_A = {
    "LOAN_BLOCKED": 1,
    "BOOK_LOANED_WITH_ACTIVE_HOLD": 3,
    "LOAN_AND_HOLD_SAME_PAIR": 3,
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS": 3,
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS": 1,
}
_NEUTRAL_WEIGHT = sum(PILOT_PROFILE_A.values()) / len(PILOT_PROFILE_A)  # 2.2, frozen before use
EXTENDED_PROFILE_A = {
    **PILOT_PROFILE_A,
    "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS": _NEUTRAL_WEIGHT,
    "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK": _NEUTRAL_WEIGHT,
}


def log_freq(count: int, size: int) -> float:
    return math.log(1 + count) / math.log(1 + size) if size > 0 else 0.0


def hybrid_state(per_trace_hits: list[dict], features: list[str], weights: dict) -> float:
    size = len(per_trace_hits)
    num = 0.0
    den = 0.0
    for f in features:
        w = weights[f]
        count = sum(1 for hits in per_trace_hits if hits.get(f))
        num += w * log_freq(count, size)
        den += w
    return num / den


def ctd_term(per_trace_ctd: list[list[str]], universe_size: int) -> float:
    union = set()
    for units in per_trace_ctd:
        union.update(units)
    return len(union) / universe_size


def score(indices: tuple[int, ...], extraction: dict, features: list[str]) -> float:
    hits = [extraction["perTrace"][i]["stateHits"] for i in indices]
    ctds = [extraction["perTrace"][i]["ctdUnitsHit"] for i in indices]
    state = hybrid_state(hits, features, EXTENDED_PROFILE_A)
    ctd = ctd_term(ctds, extraction["ctdUniverseSize"])
    return 100.0 * (0.5 * state + 0.5 * ctd)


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
    chosen = min(tied_combos)  # same deterministic tie-break as select_ensemble.py (Strategy B)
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
    result["ranking_function"] = "hy3ProfileALogRankingFunction (research-layer reimpl, extended profile)"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print(f"[hy3] Approach {features_key}: selected {result['selected_indices']} score={result['score']:.6f} "
          f"ties={result['num_exact_ties']}")


if __name__ == "__main__":
    main()
