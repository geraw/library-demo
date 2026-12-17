"""Stage 4.51 section 5: an independent, fresh port of the OFFICIAL State 4/5/9 marker
conditions, read directly from library/provengo/spec/js/lib_stories.js lines 418-502 (read,
NOT modified) -- the actual bthread logic ensemble-code.js's R50 Log depends on:

  State 4 (BOOK_WITH_MULTIPLE_ACTIVE_HOLDS):
      markBookWithMultipleActiveHolds -- >=2 currently-open holds on the same book at once.
  State 5 (USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS):
      hasUserLoanPlusHoldDifferentBooks -- one user has an open loan on book X and an open
      hold on a different book Y at the same time.
  State 9 (USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS):
      hasUserMultipleActiveHoldsDifferentBooks -- one user has >=2 currently-open holds on
      >=2 distinct books at once.

This is deliberately NOT a reuse of research_analysis/.../reconstruct_original5_from_rest.py
(Stage 4.47 flagged that script's State 9 reconstruction as unverified -- see Stage 4.50's
report) and NOT a reuse of real_fault_detection_sprint/src/seven_feature_evaluator.js (that
evaluator's own "7 features" list does not include State 9 at all -- it covers a different,
overlapping-but-distinct set). This module exists so State 9 has at least one independently
re-derived, auditable detector for this stage's own measurements, ported mechanically from the
bthread conditions themselves rather than from any other stage's prior reconstruction.

All three conditions are "ever-true" (ctx's markStateFeatureOnce semantics: once the condition
is observed true at any point, the feature is marked and stays marked for the rest of the
run) -- not "currently true at the end". This module reports both the ever-true verdict and the
first trace index at which it became true, for every fault/arm trace this stage examines.

Uses the SAME success-gating (`expects_success`) as motifs/common.py's corrected interval
trackers, for the identical reason: a rejected (negative-test) POST/DELETE must never be
treated as a real Hold/Loan state change.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "motifs"))
from common import rest_events, path_of, classify_entity_type, expects_success  # noqa: E402


def _open_intervals_timeline(trace: list[dict]):
    """Replays the trace, yielding (idx, open_holds, open_loans) after every successful
    create/delete -- open_holds: dict[holdId -> (userId,bookId)], open_loans: dict[(userId,
    bookId) -> True]. Rejected events never change these dicts (expects_success gate)."""
    open_holds: dict = {}
    open_loans: dict = {}
    for idx, ev in enumerate(trace):
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        path = path_of(ev)
        etype = classify_entity_type(path)
        if etype not in ("Hold", "Loan"):
            continue
        if not expects_success(data):
            continue
        params = data.get("parameters") or {}
        method = data.get("method")
        if etype == "Hold":
            if method == "POST":
                hid = params.get("id")
                u, b = params.get("userId"), params.get("bookId")
                if hid is not None and u is not None and b is not None:
                    open_holds[hid] = (u, b)
            elif method == "DELETE":
                hid = params.get("id")
                open_holds.pop(hid, None)
        elif etype == "Loan":
            if method == "POST":
                u, b = params.get("userId"), params.get("bookId")
                if u is not None and b is not None:
                    open_loans[(u, b)] = True
            elif method == "DELETE":
                u, b = params.get("userId"), params.get("bookId")
                open_loans.pop((u, b), None)
        yield idx, open_holds, open_loans


def detect_state4(trace: list[dict]) -> dict:
    """State 4: a single book with >=2 currently-open holds at once (markBookWithMultipleActiveHolds)."""
    for idx, open_holds, _ in _open_intervals_timeline(trace):
        by_book: dict = {}
        for u, b in open_holds.values():
            by_book[b] = by_book.get(b, 0) + 1
        if any(count >= 2 for count in by_book.values()):
            book = next(b for b, c in by_book.items() if c >= 2)
            return {"present": True, "first_idx": idx, "book_id": book}
    return {"present": False, "first_idx": None}


def detect_state5(trace: list[dict]) -> dict:
    """State 5: one user with an open loan on book X and an open hold on a different book Y
    at the same time (hasUserLoanPlusHoldDifferentBooks)."""
    for idx, open_holds, open_loans in _open_intervals_timeline(trace):
        loan_book_by_user: dict = {}
        for (u, b) in open_loans:
            loan_book_by_user.setdefault(u, b)  # JS takes the first matching loan found
        for hid, (u, b) in open_holds.items():
            if u in loan_book_by_user and loan_book_by_user[u] != b:
                return {"present": True, "first_idx": idx, "user_id": u}
    return {"present": False, "first_idx": None}


def detect_state9(trace: list[dict]) -> dict:
    """State 9: one user with >=2 currently-open holds spanning >=2 distinct books at once
    (hasUserMultipleActiveHoldsDifferentBooks)."""
    for idx, open_holds, _ in _open_intervals_timeline(trace):
        books_by_user: dict = {}
        for hid, (u, b) in open_holds.items():
            books_by_user.setdefault(u, set()).add(b)
        for u, books in books_by_user.items():
            if len(books) >= 2:
                return {"present": True, "first_idx": idx, "user_id": u}
    return {"present": False, "first_idx": None}


STATE_DETECTORS = {"state4": detect_state4, "state5": detect_state5, "state9": detect_state9}


if __name__ == "__main__":
    import json
    STAGE_DIR = HERE.parent
    seed_dir = STAGE_DIR / "generation" / "seeded_traces"
    for fault in ["b1", "b2", "b3", "b4", "b5", "b6"]:
        trace = json.loads((seed_dir / f"{fault}_canonical_pool.json").read_text())[0]
        print(fault.upper(), {name: fn(trace)["present"] for name, fn in STATE_DETECTORS.items()})
