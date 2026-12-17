"""Section 4: research-layer tie-breaking strategies A-D. None of these touch Provengo's core
optimizer or the seven ranking-function formulas -- they all operate AFTER the fact, on a set of
candidate ensembles that repeated optimizer invocations (same function/pool/size, section 3)
already discovered to share the same primary objective score. The primary ranking score always
decides which SCORE wins; these strategies only decide WHICH ensemble to keep when more than one
discovered ensemble ties at that score. None of them ever look at a fault/oracle outcome.

Ensembles are canonicalized (sorted tuple of trace ids) so that two runs selecting the same traces
in a different order are correctly treated as the SAME ensemble, not a "different" one.
"""
from __future__ import annotations

import random
from typing import Dict, List, Sequence, Tuple

Ensemble = Tuple[str, ...]  # canonicalized: sorted trace ids


def canonicalize(trace_ids: Sequence[str]) -> Ensemble:
    return tuple(sorted(trace_ids))


def strategy_a_original(discovered: List[Ensemble]) -> Ensemble:
    """Reference configuration: whatever the optimizer actually returned on ITS first
    invocation -- no tie-breaking logic applied at all. Exists so every other strategy's effect
    can be measured against this unmodified baseline, per the brief's "preserve the original
    optimizer behavior as a reference configuration"."""
    if not discovered:
        raise ValueError("strategy_a_original: no discovered ensembles")
    return discovered[0]


def strategy_b_deterministic(tied: List[Ensemble]) -> Ensemble:
    """Among ensembles already confirmed to share the exact primary score (see
    `exact_ties_only` below -- this strategy does not itself check that), pick the
    lexicographically smallest canonical id. Reproducible given the SAME discovered set; it is
    NOT a claim that this is the globally smallest-possible optimal ensemble -- only repeated
    runs can discover candidates to choose among in the first place."""
    if not tied:
        raise ValueError("strategy_b_deterministic: no tied ensembles")
    return min(tied)


def strategy_c_seeded_random(tied: List[Ensemble], seed: int) -> Ensemble:
    """Seeded choice among the DISCOVERED tied ensembles, sorted first so the same seed always
    maps to the same choice given the same discovered set. This is NOT uniform sampling over
    every mathematically optimal ensemble that exists -- only over however many repeated runs
    happened to surface, which is at most as many as the number of repeats performed."""
    if not tied:
        raise ValueError("strategy_c_seeded_random: no tied ensembles")
    rng = random.Random(seed)
    return rng.choice(sorted(tied))


def trace_entity_touch_set(rest_events: List[dict]) -> set:
    """Every entity key (USER/BOOK/HOLD<n>) referenced anywhere in one trace's REST events, by
    either write (plain-number) or read (placeholder) encoding -- see trace_observer.py's module
    docstring for why both encodings must be checked. Used only as a SIMPLE, clearly-labeled
    complementary-coverage proxy for strategy D below -- NOT a reimplementation of
    ensemble-code.js's actual 5/7 State Features or 26-unit CTD universe (that would require
    porting real JS logic to Python, out of scope here; see STATE_FEATURE_CONFIGURATION.md for
    why the real feature/CTD computation stays in Provengo's own JS layer)."""
    from trace_observer import TraceObserver, entity_key_from_placeholder, entity_key_from_url_path
    # A POST create's own "id" field is type-ambiguous by field name alone (could be a user,
    # book, or hold id) -- TraceObserver.lifecycles already resolves it correctly using the
    # route (POST /users vs /books vs /holds), so creates are read from there rather than
    # re-parsing "id" here. Every OTHER reference (GET query placeholders, URL-path-embedded
    # placeholders on any method) is read directly below.
    obs = TraceObserver(rest_events)
    keys = set(obs.lifecycles.keys())
    for ev in rest_events:
        d = ev.get("data") or {}
        for v in (d.get("parameters") or {}).values():
            k = entity_key_from_placeholder(v)
            if k:
                keys.add(k)
        keys.update(entity_key_from_url_path(d.get("url") or ""))
    return keys


def complementary_diversity_score(ensemble_traces: List[List[dict]]) -> float:
    """Strategy D's secondary objective: mean pairwise Jaccard DISTANCE (1 - |A∩B|/|A∪B|) between
    traces' entity-touch sets, i.e. how little each pair of traces in the ensemble overlaps.
    Higher = more complementary/diverse. Mathematically explicit, computed only from information
    available before any fault evaluation (never from oracle outcomes), as the brief requires."""
    sets = [trace_entity_touch_set([e for e in t if (e.get("data") or {}).get("lib") == "REST"]) for t in ensemble_traces]
    n = len(sets)
    if n < 2:
        return 0.0
    total, count = 0.0, 0
    for i in range(n):
        for j in range(i + 1, n):
            a, b = sets[i], sets[j]
            union = len(a | b)
            dist = 1.0 - (len(a & b) / union if union else 0.0)
            total += dist
            count += 1
    return total / count if count else 0.0


def strategy_d_secondary_objective(tied: List[Ensemble], secondary_scores: Dict[Ensemble, float]) -> Ensemble:
    """Among tied ensembles, pick the one with the HIGHEST secondary score (e.g.
    `complementary_diversity_score`). The primary ranking score already decided the tie; this
    only breaks it. Ties within the secondary score itself fall back to strategy B (deterministic)
    for full reproducibility."""
    if not tied:
        raise ValueError("strategy_d_secondary_objective: no tied ensembles")
    best_score = max(secondary_scores.get(e, float("-inf")) for e in tied)
    best = [e for e in tied if secondary_scores.get(e, float("-inf")) == best_score]
    return strategy_b_deterministic(best)


def exact_ties_only(scored: List[Tuple[Ensemble, float]], tolerance: float = 0.0) -> List[Ensemble]:
    """Given (ensemble, exact_full_precision_score) pairs from repeated runs of ONE function on
    ONE pool/size, returns only the ensembles whose score equals the best score within
    `tolerance` (default 0.0 -- bit-for-bit, not rounded). The brief explicitly warns against
    treating ROUNDED score equality as proof of an exact mathematical tie; this defaults to exact
    comparison and requires an explicit nonzero tolerance to relax that."""
    if not scored:
        return []
    best = max(s for _, s in scored)
    return [e for e, s in scored if abs(s - best) <= tolerance]
