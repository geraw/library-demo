"""Phase 4 Approach A/B/C selection.

Reimplements mink5RankingFunction's EXACT mathematical formula from ensemble-code.js (read, not
modified -- see the docstring below for the source lines this mirrors) in the research layer, so
the STATE term can be parameterized by feature set (A=original 5, B=new 2, C=combined 7) while
the CTD term and the 0.5/0.5 weighting stay exactly as in production. This is necessary because
the live `provengo ensemble` CLI's ranking functions read STATE_FEATURES as a hardcoded constant
in the protected ensemble-code.js -- there is no CLI flag to swap feature sets, and that file must
not be edited. mink5 was chosen as the primary function (Phase 4 brief section 6.1) because it is
explicitly documented in ensemble-code.js as "Validated at ensemble size 5 (this repo's production
default)" -- matching this experiment's fixed size=5 -- and is MIN-k/repetition-sensitive, the
mathematical property the brief asked for, not chosen for its historical fault-detection record.

mink5 formula (ensemble-code.js:629-632, pilotMinKState/pilotObservationRecord:516-552):
    state_term = mean over features f of [ min(trace_count_hitting(f), 5) / 5 ]
    ctd_term   = (# CTD units hit) / 26
    score      = 100 * (0.5 * state_term + 0.5 * ctd_term)

Selection: exhaustive search over all C(pool_size, 5) combinations (pool_size=10 -> C(10,5)=252,
trivial) rather than relying on Provengo's own GeneticOptimizer -- this removes optimizer-RNG
tie-breaking entirely from this specific A/B/C comparison (Phase 3 showed the real optimizer's tie-
breaking is itself a confound), and exhaustive enumeration is exactly what Phase 4 section 7 asks
for "where feasible on small pools". Tie-breaking among exact ties (float-equal scores, not
rounded) uses a frozen deterministic rule: lowest trace-index tuple in lexicographic order
(Strategy B from Phase 3's tie_breaking.py family, reimplemented here in the same deterministic
spirit -- not importing that module since its interface is ensemble-id-canonicalization-oriented,
not combination-search-oriented; this is a smaller, self-contained equivalent, documented here
rather than silently duplicated).
"""
from __future__ import annotations
import itertools
import json
import sys


def min_k_state(per_trace_hits: list[dict], features: list[str], k: int = 5) -> float:
    """per_trace_hits: list of {feature: bool} for the traces IN the candidate ensemble only."""
    total = 0.0
    for f in features:
        count = sum(1 for hits in per_trace_hits if hits.get(f))
        total += min(count, k) / k
    return total / len(features)


def ctd_term(per_trace_ctd: list[list[str]], universe_size: int) -> float:
    union = set()
    for units in per_trace_ctd:
        union.update(units)
    return len(union) / universe_size


def score(indices: tuple[int, ...], extraction: dict, features: list[str]) -> float:
    hits = [extraction["perTrace"][i]["stateHits"] for i in indices]
    ctds = [extraction["perTrace"][i]["ctdUnitsHit"] for i in indices]
    state = min_k_state(hits, features, k=5)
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
    # Deterministic tie-break: lowest lexicographic combo among EXACT ties (full float equality
    # within 1e-12, not rounded-score equality -- Phase 4 section 3 explicitly requires this
    # distinction).
    chosen = min(tied_combos)
    return {
        "selected_indices": list(chosen),
        "score": best_score,
        "num_exact_ties": len(tied_combos),
        "tied_combos": [list(c) for c in tied_combos[:50]],  # cap for sanity, rarely more than a few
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
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print(f"Approach {features_key}: selected {result['selected_indices']} score={result['score']:.6f} "
          f"ties={result['num_exact_ties']}")


if __name__ == "__main__":
    main()
