"""Stage 4.51: records a sequence of library-API calls (same call shape as
fault_oracles.Client) as a bare REST-event trace, in exactly the JSON format already used by
the validated standalone B2/B3 candidate traces
(research_analysis/final_optimization/full_15_fault_reassessment/data/
b2_three_book_chain_candidate_trace.json, b3_deferred_repair_candidate_trace.json):
[{"data": {"lib": "REST", "method": ..., "url": "http://localhost:0/...", "parameters": {...},
"expectedResponseCodes": [...], "body": "..." (POST only)}}, ...].

This exists so B1/B4/B5/B6's seed traces can be produced by calling the SAME sequence of
operations fault_oracles.py's check_B1/check_B4/check_B5/check_B6 already use (copied verbatim,
not re-derived), instead of hand-writing JSON -- eliminating transcription error as a source of
disagreement with the already-validated oracles.

Entity ids recorded here are MODEL-LOCAL (1, 2, 3, ... per entity type, matching the convention
already used by the b2/b3 trace builder), never real SUT ids -- replay_driver.substitute() maps
"@{TYPE<n>}" placeholders to real ids captured during live replay.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional


class TraceRecorder:
    def __init__(self):
        self.events: list[dict] = []
        self._next_id = {"USER": 0, "BOOK": 0, "LOAN": 0, "HOLD": 0}

    def _alloc(self, etype: str) -> int:
        self._next_id[etype] += 1
        return self._next_id[etype]

    def _append(self, method: str, path: str, parameters: dict, expected: list[int],
                body: Optional[dict] = None) -> None:
        data: dict[str, Any] = {
            "lib": "REST", "method": method, "url": f"http://localhost:0{path}",
            "parameters": parameters, "expectedResponseCodes": expected,
        }
        if body is not None:
            data["body"] = json.dumps(body)
        self.events.append({"data": data})

    # -- creation, mirroring fault_oracles.Client's own signatures exactly --------------------

    def create_user(self, name: str) -> int:
        uid = self._alloc("USER")
        self._append("POST", "/users", {"id": uid, "description": f"Create: User {uid}"},
                      [201], {"name": name})
        return uid

    def create_book(self, title: str) -> int:
        bid = self._alloc("BOOK")
        self._append("POST", "/books", {"id": bid, "description": f"Create: Book {bid}"},
                      [201], {"title": title})
        return bid

    def loan(self, user_id: int, book_id: int) -> int:
        lid = self._alloc("LOAN")
        self._append(
            "POST", "/loans",
            {"id": lid, "userId": user_id, "bookId": book_id,
             "description": f"Create: Loan {user_id}/{book_id}"},
            [201], {"userId": f"@{{USER{user_id}}}", "bookId": f"@{{BOOK{book_id}}}"},
        )
        return lid

    def hold(self, user_id: int, book_id: int) -> int:
        hid = self._alloc("HOLD")
        self._append(
            "POST", "/holds",
            {"id": hid, "userId": user_id, "bookId": book_id,
             "description": f"Create: Hold {hid} for User {user_id} and Book {book_id}"},
            [201], {"userId": f"@{{USER{user_id}}}", "bookId": f"@{{BOOK{book_id}}}"},
        )
        return hid

    # -- deletion ------------------------------------------------------------------------------

    def delete_loan(self, user_id: int, book_id: int) -> None:
        self._append(
            "DELETE", f"/loans/@{{USER{user_id}}}/@{{BOOK{book_id}}}",
            {"userId": user_id, "bookId": book_id,
             "description": f"Delete: Loan {user_id}/{book_id}"},
            [200],
        )

    def delete_hold(self, hold_id: int) -> None:
        self._append(
            "DELETE", f"/holds/@{{HOLD{hold_id}}}",
            {"id": hold_id, "description": f"Delete: Hold {hold_id}"},
            [200],
        )

    def delete_book(self, book_id: int) -> None:
        self._append(
            "DELETE", f"/books/@{{BOOK{book_id}}}",
            {"id": book_id, "description": f"Delete: Book {book_id}"},
            [200],
        )

    # -- reads (used by B4's cache-read step, B6's catalog read) -------------------------------

    def get_loans(self, user_id: Optional[int] = None, book_id: Optional[int] = None) -> None:
        params: dict[str, Any] = {"description": "Read: Loans filtered"}
        if user_id is not None:
            params["userId"] = f"@{{USER{user_id}}}"
        if book_id is not None:
            params["bookId"] = f"@{{BOOK{book_id}}}"
        self._append("GET", "/loans", params, [200])

    def get_holds(self) -> None:
        self._append("GET", "/holds", {"description": "Read: Holds"}, [200])

    def get_books(self, q_book_id: Optional[int] = None) -> None:
        params: dict[str, Any] = {"description": "Read: Books search"}
        if q_book_id is not None:
            params["q"] = f"@{{BOOK{q_book_id}}}"
        self._append("GET", "/books", params, [200])

    # -- output --------------------------------------------------------------------------------

    def to_trace(self) -> list[dict]:
        return list(self.events)


def write_single_trace_pool(trace: list[dict], out_path: Path) -> None:
    """Writes a 1-trace pool file in the same '[[events...]]' list-of-traces shape every other
    pool JSON in this repo uses (a pool is a list of traces; each trace is a list of events)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps([trace], indent=2), encoding="utf-8")
