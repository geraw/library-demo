"""Shared trace-parsing helpers for the three Stage 4.51 motifs. Reuses
candidate_generation_design/structural_metrics.py's `rest_events` filter verbatim (imported, not
copied) since that module already established the one safe way to pull REST-only events out of a
trace that may also contain Ctrl/marker events.

All three motifs operate on MODEL-LOCAL entity identity (the `id` field already carried in every
create event's own `parameters`, and the `userId`/`bookId` fields on loan/hold events) -- the same
identity space fault_oracles.py's Client and every trace-JSON file in this repo already use. This
is "logical identity", distinct from the real SUT-assigned id a live replay captures into an
id_map; a motif computed here never needs a live SUT at all (this is the "structural preflight"
Stage 4.51 section 8 asks for, kept deliberately SUT-free and cheap).
"""
from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import urlparse

_CGD = Path(__file__).resolve().parents[3] / "candidate_generation_design"
if str(_CGD) not in sys.path:
    sys.path.insert(0, str(_CGD))
from structural_metrics import rest_events  # noqa: E402  (reused verbatim, not duplicated)


def path_of(event: dict) -> str:
    return urlparse(event["data"]["url"]).path


def expects_success(data: dict) -> bool:
    """Gate every state transition on the event's own declared intent, exactly as
    real_fault_detection_sprint/src/seven_feature_evaluator.js's `expectsSuccess` does --
    its header documents the bug this guards against directly: an earlier simulator counted
    REJECTED (negative-test) requests as successful state transitions. Natural Provengo
    samples are full of deliberate negative tests (expectedResponseCodes=[400]/[404]/...), so
    without this gate every interval-tracking helper below would open a Hold/Loan interval for
    a create that never actually happened in the real system."""
    codes = data.get("expectedResponseCodes")
    if not isinstance(codes, list) or not codes:
        return False
    return all(isinstance(c, (int, float)) and 200 <= c < 300 for c in codes)


def classify_entity_type(path: str) -> str | None:
    if "/books" in path:
        return "Book"
    if "/users" in path:
        return "User"
    if "/holds" in path:
        return "Hold"
    if "/loans" in path:
        return "Loan"
    return None


def relationship_events(trace: list[dict]) -> list[dict]:
    """Every loan/hold CREATE or DELETE event, in original trace order, each annotated with
    its own trace index (so later analysis can reason about ordering/overlap without
    re-scanning), entity type, userId, bookId, and whether it is a create or delete."""
    out = []
    for idx, ev in enumerate(trace):
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        path = path_of(ev)
        etype = classify_entity_type(path)
        if etype not in ("Loan", "Hold"):
            continue
        if not expects_success(data):
            continue
        method = data.get("method")
        params = data.get("parameters") or {}
        if method == "POST":
            user_id, book_id = params.get("userId"), params.get("bookId")
            if user_id is None or book_id is None:
                continue
            out.append({"idx": idx, "etype": etype, "op": "create",
                        "userId": user_id, "bookId": book_id})
        elif method == "DELETE":
            user_id, book_id = params.get("userId"), params.get("bookId")
            if etype == "Loan" and user_id is not None and book_id is not None:
                out.append({"idx": idx, "etype": etype, "op": "delete",
                            "userId": user_id, "bookId": book_id})
            elif etype == "Hold":
                # deleteHold only carries the hold's own model-local id, not (user,book) --
                # resolved below by matching back to the most recent still-open create for that id.
                out.append({"idx": idx, "etype": etype, "op": "delete",
                            "holdId": params.get("id")})
    return out


def hold_intervals(trace: list[dict]) -> list[dict]:
    """Resolves each Hold CREATE to its matching DELETE (by the hold's own model-local id,
    carried in the create event's own `parameters.id`), producing one interval per hold:
    {userId, bookId, start_idx, end_idx (None if never closed in this trace)}."""
    open_holds: dict[int, dict] = {}
    intervals = []
    for idx, ev in enumerate(trace):
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        path = path_of(ev)
        if classify_entity_type(path) != "Hold":
            continue
        if not expects_success(data):
            continue
        params = data.get("parameters") or {}
        if data.get("method") == "POST":
            hid = params.get("id")
            if hid is None:
                continue
            rec = {"holdId": hid, "userId": params.get("userId"), "bookId": params.get("bookId"),
                   "start_idx": idx, "end_idx": None}
            open_holds[hid] = rec
            intervals.append(rec)
        elif data.get("method") == "DELETE":
            hid = params.get("id")
            if hid in open_holds:
                open_holds[hid]["end_idx"] = idx
                del open_holds[hid]
    return intervals


def loan_intervals(trace: list[dict]) -> list[dict]:
    """Resolves each Loan CREATE to its matching DELETE by the (userId, bookId) composite key
    the real API itself uses (DELETE /loans/{userId}/{bookId} has no separate loan id) --
    matches the most recent still-open loan for that exact pair."""
    open_loans: dict[tuple, dict] = {}
    intervals = []
    for idx, ev in enumerate(trace):
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        path = path_of(ev)
        if classify_entity_type(path) != "Loan":
            continue
        if not expects_success(data):
            continue
        params = data.get("parameters") or {}
        method = data.get("method")
        if method == "POST":
            key = (params.get("userId"), params.get("bookId"))
            if None in key:
                continue
            rec = {"userId": key[0], "bookId": key[1], "start_idx": idx, "end_idx": None}
            open_loans[key] = rec
            intervals.append(rec)
        elif method == "DELETE":
            key = (params.get("userId"), params.get("bookId"))
            if key in open_loans:
                open_loans[key]["end_idx"] = idx
                del open_loans[key]
    return intervals


def intervals_overlap(a: dict, b: dict, end_default: int) -> bool:
    a_end = a["end_idx"] if a["end_idx"] is not None else end_default
    b_end = b["end_idx"] if b["end_idx"] is not None else end_default
    return a["start_idx"] < b_end and b["start_idx"] < a_end
