"""Stage 4.51 section 3, Motif A -- MULTI_ENTITY_RELATIONSHIP_CHAIN.

Detects overlapping relationships involving multiple entities and actors, as a true CONNECTED
CHAIN (graph distance through distinct User/Book nodes linked by loan/hold edges), not simple
per-entity fanout (candidate_generation_design/structural_metrics.py's `max_cross_entity_fanout`
already measures fanout -- the number of distinct counterparts one entity touches -- and is
reused below for the fanout field rather than recomputed; chain DEPTH, crossed-relationship
detection, and simultaneity are the genuinely new signal this motif adds, per Stage 4.50's own
redundancy finding that fanout alone is insufficient to distinguish B2/B5's multi-hop handoff
structure from an ordinary star of unrelated pairs).

Tracked explicitly, per the task's own bullet list:
  - active loan/hold relationships (via common.loan_intervals/hold_intervals)
  - entity identity (model-local User/Book ids, never real SUT ids)
  - relationship CHAIN DEPTH (graph distance, structural, time-independent)
  - crossed relationships (the B2/B5-style 2-hop cross: u1-loan-b1/hold-b2, u2-loan-b2/hold-b1)
  - simultaneous vs sequential relationships (interval overlap on the SAME book)
  - relationship creation and removal counts
"""
from __future__ import annotations

from collections import deque

from common import hold_intervals, intervals_overlap, loan_intervals, relationship_events

try:
    import sys
    from pathlib import Path
    _CGD = Path(__file__).resolve().parents[3] / "candidate_generation_design"
    if str(_CGD) not in sys.path:
        sys.path.insert(0, str(_CGD))
    from structural_metrics import analyze as _structural_analyze
except Exception:  # pragma: no cover -- keep the motif usable even if that module ever moves
    _structural_analyze = None


def _edges(trace: list[dict]) -> list[tuple]:
    """One undirected edge per loan OR hold relationship ever created in the trace (deleted or
    not -- chain depth is about the relationship graph's STRUCTURE, which a later delete does
    not erase; a book that WAS part of a handoff chain remains part of that chain's shape)."""
    out = []
    for h in hold_intervals(trace):
        if h["userId"] is not None and h["bookId"] is not None:
            out.append((("User", h["userId"]), ("Book", h["bookId"])))
    for l in loan_intervals(trace):
        if l["userId"] is not None and l["bookId"] is not None:
            out.append((("User", l["userId"]), ("Book", l["bookId"])))
    return out


def _longest_shortest_path(edges: list[tuple]) -> int:
    """Approximate graph diameter (longest shortest path, in EDGE count) over the bipartite
    User-Book relationship graph -- BFS from every node, take the max eccentricity. Exact for
    graphs this small (this model's traces involve at most a few dozen entities)."""
    adj: dict = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    if not adj:
        return 0
    best = 0
    for start in adj:
        dist = {start: 0}
        q = deque([start])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in dist:
                    dist[nxt] = dist[cur] + 1
                    q.append(nxt)
        best = max(best, max(dist.values()))
    return best


def crossed_relationship_pairs(trace: list[dict]) -> list[dict]:
    """Every (u1,b1,u2,b2) where u1 loans b1 & holds b2, and a DIFFERENT u2 loans b2 & holds b1
    -- the exact 2-hop symmetric-cross shape B2 and B5 both depend on. Historical-aware (uses
    every create seen, not just currently-open relationships), since the cross only needs to
    have EXISTED at some point for the chain's bookkeeping dependency to have been exercised."""
    loans_by_user: dict = {}
    holds_by_user: dict = {}
    for l in loan_intervals(trace):
        loans_by_user.setdefault(l["userId"], set()).add(l["bookId"])
    for h in hold_intervals(trace):
        holds_by_user.setdefault(h["userId"], set()).add(h["bookId"])

    crosses = []
    seen = set()
    for u1, b1_set in loans_by_user.items():
        for b1 in b1_set:
            for b2 in holds_by_user.get(u1, set()):
                if b2 == b1:
                    continue
                for u2, b2_loan_set in loans_by_user.items():
                    if u2 == u1 or b2 not in b2_loan_set:
                        continue
                    if b1 in holds_by_user.get(u2, set()):
                        key = tuple(sorted([(u1, b1), (u2, b2)]))
                        if key in seen:
                            continue
                        seen.add(key)
                        crosses.append({"u1": u1, "b1": b1, "u2": u2, "b2": b2})
    return crosses


def simultaneous_hold_pairs_same_book(trace: list[dict]) -> int:
    """Count of hold-interval PAIRS on the SAME book whose [start_idx, end_idx) ranges overlap
    -- distinguishes genuinely SIMULTANEOUS multi-holder windows from holds that merely touch the
    same book at different, non-overlapping times."""
    holds = hold_intervals(trace)
    end_default = len(trace)
    count = 0
    for i in range(len(holds)):
        for j in range(i + 1, len(holds)):
            if holds[i]["bookId"] == holds[j]["bookId"] and intervals_overlap(holds[i], holds[j], end_default):
                count += 1
    return count


def analyze(trace: list[dict]) -> dict:
    edges = _edges(trace)
    rel_events = relationship_events(trace)
    creates = sum(1 for e in rel_events if e["op"] == "create")
    deletes = sum(1 for e in rel_events if e["op"] == "delete")
    crosses = crossed_relationship_pairs(trace)
    sim_pairs = simultaneous_hold_pairs_same_book(trace)
    chain_depth = _longest_shortest_path(edges)

    fanout = 0
    if _structural_analyze is not None:
        try:
            fanout = _structural_analyze(trace).get("max_cross_entity_fanout", 0)
        except Exception:
            fanout = 0

    return {
        "relationship_creates": creates,
        "relationship_deletes": deletes,
        "chain_depth": chain_depth,
        "crossed_relationship_count": len(crosses),
        "crossed_relationship_examples": crosses[:3],
        "simultaneous_hold_pairs_same_book": sim_pairs,
        "max_cross_entity_fanout": fanout,
    }


def present(trace: list[dict]) -> bool:
    """MOTIF_A_PRESENT: a genuine multi-hop chain (>=3 edges, i.e. touches >=4 distinct
    User/Book nodes transitively) OR at least one 2-hop symmetric cross. Fanout alone
    (>=2 counterparts on ONE entity) is deliberately NOT sufficient -- that is what
    `max_cross_entity_fanout`/`MULTI_ACTOR_SHARED_RESOURCE` already measures; this motif requires
    the CHAIN or CROSS shape specifically, per Stage 4.50's redundancy finding."""
    m = analyze(trace)
    return m["chain_depth"] >= 3 or m["crossed_relationship_count"] >= 1
