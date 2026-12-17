"""Stage 4.52.1 Part 3: an INDEPENDENT, read-only structural scanner for B2/B3, built directly
from the real mutant source (`library/mutants-v003/mutants.py`, the `add_loan`/`delete_loan`/
`delete_book`/`add_hold`/`delete_hold` branches, lines ~89-214) and from the base CRUD validation
in `original.py` (specifically: `delete_book` at original.py:199-219 rejects with 400 whenever
any live loan or hold still references the book -- confirmed by direct read, which is why
mutants.py's own `if task and not book_holds(b):` guard is redundant on any REST-successful
delete and need not be reproduced here as a separate gate).

This module imports NOTHING from `b2_generalized_adapter.py`, `b3_deferred_repair_adapter.py`,
or `trace_observer.py`. Its own entity-identity parsing (plain-number write-side references,
"@{TYPE<n>}" placeholder read/path-side references) is written from scratch against the raw
event JSON, intentionally duplicating effort rather than trusting the production utilities, so
that an agreement between the two implementations is real corroboration and not a bug shared by
a common import.

IMPORTANT SCOPE NOTE: pool traces (Arm A/B/C) are request-side only -- no SUT replay evidence
exists for them unless explicitly recorded elsewhere (e.g. revalidate_arm_c_production_detector.py
for 6 Arm C candidates). This scanner therefore only ever reports a STATIC STRUCTURAL CANDIDATE
(the business-rule precondition shape is present in the event sequence); it never claims verified
runtime activation or a confirmed real-SUT detection for Arm A/B. The "read_idx" field marks only
whether the request-side sequence also contains the final observation read, which is a stronger
structural condition than candidacy alone but still not proof of actual server-side divergence
without a replay.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parent.parent
STAGE51_POOLS = EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation" / "data" / "pools"

PLACEHOLDER_RE = re.compile(r"@\{([A-Z]+)(\d+)\}")
NONEXISTENT_ID_THRESHOLD = 1000000


def _plain_key(raw: Any, etype: str) -> Optional[str]:
    if raw is None or isinstance(raw, bool):
        return None
    try:
        n = float(raw)
    except (TypeError, ValueError):
        return None
    if n != int(n) or n <= 0 or n >= NONEXISTENT_ID_THRESHOLD:
        return None
    return f"{etype}{int(n)}"


def _placeholder_key(raw: Any) -> Optional[str]:
    if not isinstance(raw, str):
        return None
    m = PLACEHOLDER_RE.fullmatch(raw)
    return f"{m.group(1)}{m.group(2)}" if m else None


def _path_keys(url: str) -> List[str]:
    return [f"{t}{n}" for t, n in PLACEHOLDER_RE.findall(url or "")]


def _rest_events(trace: list) -> List[dict]:
    return [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]


# ---------------------------------------------------------------------------
# B2: mirrors mutants.py add_loan (lines 101-105), delete_loan's retired-recording
# (line 130: `if book_holds(b): st['retired'][b]=deepcopy(removed)`), and delete_book's
# cascade-cycle walk (lines 193-214), independently re-derived from that source, not from
# b2_generalized_adapter.py's own paraphrase of it.
# ---------------------------------------------------------------------------

def scan_b2(events: List[dict]) -> List[Dict[str, Any]]:
    current_loan: Dict[str, Dict[str, Any]] = {}   # user -> {book, created_at}
    hold_count: Dict[str, int] = {}                 # book -> live hold count
    hold_to_book: Dict[str, str] = {}
    retired: Dict[str, Dict[str, Any]] = {}         # book -> {owner, loan_created_at}
    handoffs: Dict[str, Dict[str, Any]] = {}        # book -> {retired, successor}
    candidates: List[Dict[str, Any]] = []

    for i, ev in enumerate(events):
        d = ev.get("data") or {}
        method = d.get("method")
        path = (d.get("url") or "").split("?")[0].rstrip("/")
        params = d.get("parameters") or {}

        if method == "POST" and path.endswith("/loans"):
            u = _plain_key(params.get("userId"), "USER")
            b = _plain_key(params.get("bookId"), "BOOK")
            if u is None or b is None:
                continue
            r = retired.get(b)
            if r is not None and r["owner"] != u:
                successor = current_loan.get(r["owner"])
                if successor is not None and successor["book"] != b:
                    handoffs[b] = {"retired": dict(r), "successor": dict(successor)}
            current_loan[u] = {"book": b, "created_at": i}

        elif method == "POST" and path.endswith("/holds"):
            b = _plain_key(params.get("bookId"), "BOOK")
            h = _plain_key(params.get("id"), "HOLD")
            if b is not None:
                hold_count[b] = hold_count.get(b, 0) + 1
            if h is not None and b is not None:
                hold_to_book[h] = b

        elif method == "DELETE" and "/holds/" in (d.get("url") or ""):
            keys = _path_keys(d.get("url") or "")
            if len(keys) == 1:
                b = hold_to_book.get(keys[0])
                if b is not None and hold_count.get(b, 0) > 0:
                    hold_count[b] -= 1

        elif method == "DELETE" and "/loans/" in (d.get("url") or ""):
            keys = _path_keys(d.get("url") or "")
            if len(keys) == 2:
                u, b = keys[0], keys[1]
                # mutants.py line 130: `if book_holds(b): st['retired'][b]=deepcopy(removed)`
                if hold_count.get(b, 0) > 0:
                    lc = current_loan.get(u)
                    retired[b] = {"owner": u, "loan_created_at": lc["created_at"] if lc else None}
                lc = current_loan.get(u)
                if lc is not None and lc["book"] == b:
                    del current_loan[u]

        elif method == "DELETE" and "/books/" in (d.get("url") or ""):
            keys = _path_keys(d.get("url") or "")
            if len(keys) != 1:
                continue
            b = keys[0]
            task = handoffs.pop(b, None)
            if task is None:
                continue
            # mutants.py's own `not book_holds(b)` gate on a SUCCESSFUL delete_book is always
            # true (original.py rejects the delete with 400 while any hold/loan still references
            # the book) -- see module docstring. No separate check is needed here.
            visited = {b}
            cursor = task
            cycle = False
            while True:
                next_book = cursor["successor"]["book"]
                if next_book in visited:
                    cycle = True
                    break
                visited.add(next_book)
                nxt = handoffs.get(next_book)
                if nxt is None:
                    break
                if nxt["retired"].get("loan_created_at") != cursor["successor"].get("created_at"):
                    break
                cursor = nxt
            if not cycle:
                continue
            owner = task["retired"]["owner"]
            active = current_loan.get(owner)
            if active is not None and active.get("created_at") == cursor["successor"].get("created_at"):
                candidates.append({
                    "deleted_book": b, "owner": owner,
                    "surviving_book": cursor["successor"]["book"],
                    "surviving_loan_created_at": cursor["successor"]["created_at"],
                    "delete_idx": i,
                })

    for cand in candidates:
        cand["read_idx"] = None
        for j in range(cand["delete_idx"] + 1, len(events)):
            d = events[j].get("data") or {}
            if d.get("method") != "GET":
                continue
            path = (d.get("url") or "").split("?")[0].rstrip("/")
            if not path.endswith("/loans"):
                continue
            params = d.get("parameters") or {}
            if (_placeholder_key(params.get("userId")) == cand["owner"]
                    and _placeholder_key(params.get("bookId")) == cand["surviving_book"]):
                cand["read_idx"] = j
                break
    return candidates


# ---------------------------------------------------------------------------
# B3: mirrors mutants.py's positions/pins/pending_repairs machinery (lines 37-44, 116-118,
# 143-163), independently re-derived.
# ---------------------------------------------------------------------------

def scan_b3(events: List[dict]) -> List[Dict[str, Any]]:
    holds: List[str] = []             # true creation order
    hold_owner: Dict[str, str] = {}
    hold_book: Dict[str, str] = {}
    user_loan_book: Dict[str, str] = {}
    positions: Dict[str, int] = {}    # mirrors mutants.py's single st['positions'] dict
    pins: set = set()
    pending_repairs: Dict[str, Dict[str, Any]] = {}
    candidates: List[Dict[str, Any]] = []

    def rebuild():
        by_user: Dict[str, set] = {}
        for h in holds:
            by_user.setdefault(hold_owner[h], set()).add(hold_book[h])
        grouped = {u for u, bks in by_user.items() if len(bks) > 1}
        pinned = set(user_loan_book) & grouped
        for idx, h in enumerate(holds):
            if hold_owner[h] not in pinned:
                positions[h] = idx
            else:
                positions.setdefault(h, idx)
        pins.clear()
        pins.update(pinned)

    for i, ev in enumerate(events):
        d = ev.get("data") or {}
        method = d.get("method")
        path = (d.get("url") or "").split("?")[0].rstrip("/")
        params = d.get("parameters") or {}

        expected = d.get("expectedResponseCodes")
        if method in ("POST", "DELETE") and expected != ([201] if method == "POST" else [200]):
            continue

        if method == "POST" and path.endswith("/holds"):
            u = _plain_key(params.get("userId"), "USER")
            b = _plain_key(params.get("bookId"), "BOOK")
            h = _plain_key(params.get("id"), "HOLD")
            if u and b and h:
                holds.append(h)
                hold_owner[h] = u
                hold_book[h] = b
                positions[h] = len(holds) - 1
                rebuild()

        elif method == "POST" and path.endswith("/loans"):
            u = _plain_key(params.get("userId"), "USER")
            b = _plain_key(params.get("bookId"), "BOOK")
            if u and b:
                if u in pending_repairs:
                    pending_repairs[u]["superseded"] = True
                user_loan_book[u] = b
                rebuild()

        elif method == "DELETE" and "/loans/" in (d.get("url") or ""):
            keys = _path_keys(d.get("url") or "")
            if len(keys) == 2:
                u, b = keys[0], keys[1]
                if user_loan_book.get(u) == b:
                    old_pins = set(pins)
                    stale = {h: positions.get(h) for h in holds if hold_owner.get(h) == u and u in old_pins}
                    del user_loan_book[u]
                    rebuild()
                    if stale and pins:
                        pending_repairs.setdefault(u, {"positions": {k: v for k, v in stale.items() if v is not None},
                                                        "superseded": False})
                    if not pins and pending_repairs:
                        for repair in pending_repairs.values():
                            if repair["superseded"]:
                                positions.update(repair["positions"])
                        pending_repairs.clear()

        elif method == "DELETE" and "/holds/" in (d.get("url") or ""):
            keys = _path_keys(d.get("url") or "")
            if len(keys) == 1 and keys[0] in holds:
                h = keys[0]
                u = hold_owner[h]
                buggy_pos = positions.get(h)
                true_idx = holds.index(h)
                if u not in pins and buggy_pos is not None and buggy_pos != true_idx and 0 <= buggy_pos < len(holds):
                    wrong_victim = holds[buggy_pos]
                    candidates.append({
                        "target": h, "buggy_pos": buggy_pos, "true_idx": true_idx,
                        "wrong_victim_if_faulty": wrong_victim, "event_idx": i,
                    })
                holds.remove(h)
                positions.pop(h, None)
                rebuild()

    for cand in candidates:
        cand["read_idx"] = None
        for j in range(cand["event_idx"] + 1, len(events)):
            d = events[j].get("data") or {}
            if d.get("method") in {"POST", "DELETE", "PUT", "PATCH"}:
                break
            path, _, query = (d.get("url") or "").partition("?")
            if (d.get("method") == "GET" and path.rstrip("/").endswith("/holds")
                    and not query and not (d.get("parameters") or {}).get("q")):
                cand["read_idx"] = j
                break
    return candidates


def load_arm_traces(arm: str):
    out = []
    for pool_idx in range(1, 6):
        pool_path = STAGE51_POOLS / f"arm_{arm}" / f"pool_{pool_idx}.json"
        traces = json.loads(pool_path.read_text(encoding="utf-8"))
        for t_idx, trace in enumerate(traces):
            out.append((pool_idx, t_idx, trace))
    return out


def main():
    report = {}
    for arm in ("A", "B"):
        entries = load_arm_traces(arm)
        b2_hits, b3_hits = [], []
        for pool_idx, t_idx, trace in entries:
            events = _rest_events(trace)
            b2c = scan_b2(events)
            b3c = scan_b3(events)
            if b2c:
                b2_hits.append({"pool": pool_idx, "trace_idx": t_idx, "n_candidates": len(b2c),
                                 "n_with_read_idx": sum(1 for c in b2c if c["read_idx"] is not None)})
            if b3c:
                b3_hits.append({"pool": pool_idx, "trace_idx": t_idx, "n_candidates": len(b3c),
                                 "n_with_read_idx": sum(1 for c in b3c if c["read_idx"] is not None)})
        report[arm] = {
            "n_traces": len(entries),
            "b2_structural_candidate_traces": len(b2_hits), "b2_hits": b2_hits,
            "b3_structural_candidate_traces": len(b3_hits), "b3_hits": b3_hits,
        }
    out_path = HERE / "data_independent_scanner_arm_ab.json"
    out_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print("Independent (non-production-import) structural scan, Arm A/B, static candidates only:\n")
    for arm in ("A", "B"):
        r = report[arm]
        print(f"  Arm {arm} (n={r['n_traces']}): B2={r['b2_structural_candidate_traces']} "
              f"B3={r['b3_structural_candidate_traces']}")
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()
