"""Stage 3.5, Task 1: a GENERALIZED, trace_observer-based FINDER/DETECTOR for B2's REAL
precondition (the 3+-book handoff-CHAIN-cycle, hand-derived and empirically confirmed in Stage 3's
`b2_three_book_chain.py`), replacing the existing `find_b2_candidates`/`_b2_detected` in
`state_fault_adapters.py` (which scans for the WRONG 2-user-cross shape -- proven in Stage 3 to be
structurally incapable of ever triggering the mutation; see `B2_ACTIVATION_INVESTIGATION.md`).

This file is ADDITIVE research-layer code: `state_fault_adapters.py` itself is left byte-identical
(confirmed by git diff); this module can be imported BY a future pipeline version in its place,
exactly how `b456_fault_adapters.py` was added alongside rather than edited in.

Algorithm, traced directly from `mutants.py`'s `add_loan`/`delete_loan`/`delete_book` handlers
(lines ~89-214, same source Stage 3 read for the hand-derived script -- this is a GENERALIZATION
of that one concrete 17-step sequence into a pattern matcher over ANY trace's event order):

  current_loan[user] : that user's most-recently-created loan (book, creating event index) --
    cleared on that user's own delete_loan for the same book.
  hold_count[book] : how many active holds currently exist on that book (incremented on
    POST /holds, decremented on DELETE /holds/<id> via a hold_id->book lookup built at creation).
  retired[book] : set on DELETE /loans/<u>/<b> IFF hold_count[book] > 0 at that moment
    ("book_holds(b)" in the real handler) -- records {owner: u, loan_idx: u's loan-creation index}.
  handoffs[book] : set on POST /loans/<u2>/<b> IFF retired[book] exists, its owner != u2, AND that
    owner currently still has ANY live loan elsewhere -- records {retired: retired[book],
    successor: that owner's CURRENT loan (book, loan_idx)}. This mirrors `add_loan`'s own
    `if retired and retired['userId']!=u: successor=live_loan(u=retired['userId']); if successor
    and successor['bookId']!=b: handoffs[b]={...}` exactly.
  On DELETE /books/<b>: if handoffs[b] exists, pop it and walk the chain (cursor.successor.book ->
    next_book; if visited, cycle=True; else keep following handoffs[next_book] only while its own
    `retired.loan_idx` matches cursor.successor.loan_idx, exactly as `mutants.py`'s own walk does).
    If cycle=True AND the ORIGINAL retired owner's CURRENT loan matches the last cursor's
    successor, record a candidate: {owner, surviving_book, surviving_loan_idx, delete_idx}.

A later GET /loans filtered to (owner, surviving_book) is the observation point: healthy must show
the loan present (len==1); faulty must show it silently gone (len==0) -- same assertion shape as
the EXISTING (wrong-shape) `_b2_detected`, reused unmodified in spirit.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
RESEARCH_ANALYSIS = HERE.parents[2]  # .../research_analysis
V3_SRC = RESEARCH_ANALYSIS / "ranking_framework_v3" / "src"
sys.path.insert(0, str(V3_SRC))
from trace_observer import TraceObserver, entity_key_from_placeholder  # noqa: E402


def find_b2_chain_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    current_loan: Dict[str, Dict[str, Any]] = {}
    hold_count: Dict[str, int] = {}
    hold_book: Dict[str, str] = {}
    retired: Dict[str, Dict[str, Any]] = {}
    handoffs: Dict[str, Dict[str, Any]] = {}
    out: List[Dict[str, Any]] = []

    for i, ev in enumerate(obs.events):
        d = ev.get("data") or {}
        method = d.get("method")
        url = (d.get("url") or "").split("?")[0]
        suffix = url.rstrip("/")

        # Stage 4.52.1 Part 4: a rejected write must never contribute to the relationship graph --
        # same gate as b3_deferred_repair_adapter.py's find_b3_deferred_repair_candidates. Confirmed
        # safe against every real trace in the corpus: all 6159 POST/DELETE events across the
        # Arm A/B/C pools, and the canonical b2_three_book_chain_candidate_trace.json fixture,
        # already carry expectedResponseCodes on every POST/DELETE (never omit it), so this gate
        # changes behavior only for writes a real SUT would actually reject.
        expected = d.get("expectedResponseCodes")
        if method in ("POST", "DELETE") and expected != ([201] if method == "POST" else [200]):
            continue

        if method == "POST" and suffix.endswith("/loans"):
            u = obs.write_param_key(i, "userId", "USER")
            b = obs.write_param_key(i, "bookId", "BOOK")
            if u is None or b is None:
                continue
            r = retired.get(b)
            if r is not None and r["owner"] != u:
                owner_cur = current_loan.get(r["owner"])
                # mutants.py add_loan: `if successor and successor['bookId']!=b:` -- the
                # retired owner's current loan must be on a DIFFERENT book, never this one.
                if owner_cur is not None and owner_cur["book"] != b:
                    handoffs[b] = {"retired": r, "successor": dict(owner_cur)}
            current_loan[u] = {"book": b, "loan_idx": i}

        elif method == "POST" and suffix.endswith("/holds"):
            b = obs.write_param_key(i, "bookId", "BOOK")
            hk = obs.write_param_key(i, "id", "HOLD")
            if b is not None:
                hold_count[b] = hold_count.get(b, 0) + 1
            if hk is not None and b is not None:
                hold_book[hk] = b

        elif method == "DELETE" and "/holds/" in url:
            keys = obs.path_keys(i)
            if len(keys) == 1 and keys[0].startswith("HOLD"):
                b = hold_book.get(keys[0])
                if b is not None and hold_count.get(b, 0) > 0:
                    hold_count[b] -= 1

        elif method == "DELETE" and "/loans/" in url:
            keys = obs.path_keys(i)
            if len(keys) == 2:
                u, b = keys[0], keys[1]
                if hold_count.get(b, 0) > 0:
                    lc = current_loan.get(u)
                    retired[b] = {"owner": u, "loan_idx": lc["loan_idx"] if lc else None}
                lc = current_loan.get(u)
                if lc is not None and lc["book"] == b:
                    current_loan.pop(u, None)

        elif method == "DELETE" and "/books/" in url:
            keys = obs.path_keys(i)
            if len(keys) != 1 or not keys[0].startswith("BOOK"):
                continue
            b = keys[0]
            task = handoffs.pop(b, None)
            if task is None:
                continue
            visited = {b}
            cursor = task
            next_book = cursor["successor"]["book"]
            cycle = False
            while True:
                if next_book in visited:
                    cycle = True
                    break
                visited.add(next_book)
                nt = handoffs.get(next_book)
                if nt is None:
                    break
                if nt["retired"].get("loan_idx") != cursor["successor"].get("loan_idx"):
                    break
                cursor = nt
                next_book = cursor["successor"]["book"]
            if not cycle:
                continue
            owner = task["retired"]["owner"]
            active = current_loan.get(owner)
            if active is not None and active.get("loan_idx") == cursor["successor"].get("loan_idx"):
                out.append({
                    "deleted_book": b, "owner": owner,
                    "surviving_book": cursor["successor"]["book"],
                    "surviving_loan_idx": cursor["successor"]["loan_idx"],
                    "delete_idx": i,
                })

    # attach the observation read: first GET /loans filtered to (owner, surviving_book) after delete_idx
    finalized = []
    for cand in out:
        reads = [r for r in obs.find("GET", "/loans") if r > cand["delete_idx"]]
        for ridx in reads:
            params = (obs.events[ridx].get("data") or {}).get("parameters") or {}
            if (entity_key_from_placeholder(params.get("userId")) == cand["owner"]
                    and entity_key_from_placeholder(params.get("bookId")) == cand["surviving_book"]):
                cand["read_idx"] = ridx
                finalized.append(cand)
                break
    return finalized


def _log_body_at(log, idx: int):
    for entry in log:
        if entry.index == idx and entry.classification == "replayed":
            return entry.detail.get("actual_body")
    return None


def _b2_chain_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    ridx = cand.get("read_idx")
    if ridx is None:
        return None
    h_body, f_body = _log_body_at(healthy["log"], ridx), _log_body_at(faulty["log"], ridx)
    if h_body is None or f_body is None:
        return None
    healthy_correct = isinstance(h_body, list) and len(h_body) == 1
    faulty_wrong = isinstance(f_body, list) and len(f_body) == 0
    return bool(healthy_correct and faulty_wrong)
