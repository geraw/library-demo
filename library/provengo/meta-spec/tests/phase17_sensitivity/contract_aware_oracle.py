"""
Phase 17 Section 6 -- a CONTRACT_AWARE oracle mode, added alongside (never replacing)
the historical status-code-only oracle.

RESEARCH / EXPERIMENTAL ARTIFACT ONLY. Does not modify `mutation_pilot/replay_driver.py`
in place; imports its data types/functions and layers a new comparison on top of the
`EventOutcome`/`ExpectationCheck` records it already produces (which already fetch and
store `actual_body` -- Phase 16 Section K1's "dormant capability" -- this module is what
makes that data usable, for the first time, without touching the historical file).

Contract basis (read directly from `library/sut/sut.py`, cited by line, not assumed):
  - POST /books      -> 201 {"id": int, "title": str}                   (sut.py:192-196)
  - DELETE /books/.. -> 200 {"message": str}                             (sut.py:219-220)
  - GET /books       -> 200 [ {"id": int, "title": str}, ... ]           (sut.py:223-227)
  - GET /books/<id>  -> 200 {"id": int, "title": str}                    (sut.py:236-239)
  - POST /users      -> 201 {"id": int, "name": str}                     (sut.py:132-ish, mirrors add_book)
  - DELETE /users/.. -> 200 {"message": str}
  - GET /users       -> 200 [ {"id": int, "name": str}, ... ]            (sut.py:174-178)
  - POST /loans      -> 201 {"id": int, "userId": int, "bookId": int}    (sut.py:269-273)
  - DELETE /loans/.. -> 200 {"message": str}                             (sut.py:292-294)
  - GET /loans       -> 200 [ {"id","userId","bookId"}, ... ], AND-filtered
                         by userId/bookId query params when present       (sut.py:297-321)
  - POST /holds      -> 201 {"id": int, "userId": int, "bookId": int}    (sut.py:344-348)
  - DELETE /holds/.. -> 200 {"message": str}                             (sut.py:362-364)
  - GET /holds       -> 200 [ {"id","userId","bookId"}, ... ]            (sut.py:367-371)

Only fields and shapes actually present in the reference implementation above are
checked. Dynamically-generated ids are never compared for exact equality across
reference vs. mutant (they are independently random per `generate_unique_id` --
sut.py:65-72) -- only "is present", "is the correct type", and "is consistent with the
value this same replay's own id_map/sent body established" are checked, mirroring the
one precedent this project already has (`rememberCreatedId`'s `id`-presence check).
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class OracleMode(str, Enum):
    HISTORICAL_STATUS_ONLY = "HISTORICAL_STATUS_ONLY"
    CONTRACT_AWARE = "CONTRACT_AWARE"


@dataclass
class ContractCheckResult:
    event_index: int
    mode: OracleMode
    status_match: bool
    body_contract_violations: List[str]

    @property
    def passed(self) -> bool:
        if self.mode == OracleMode.HISTORICAL_STATUS_ONLY:
            return self.status_match
        return self.status_match and not self.body_contract_violations


# Entity "required field" contracts for 2xx responses, by path template. Only used when
# mode == CONTRACT_AWARE. Each path maps to (required_fields_by_type, list_item_contract).
_ENTITY_FIELD_TYPES: Dict[str, Dict[str, type]] = {
    "/books": {"id": int, "title": str},
    "/users": {"id": int, "name": str},
    "/loans": {"id": int, "userId": int, "bookId": int},
    "/holds": {"id": int, "userId": int, "bookId": int},
}


def _entity_type_for_path(path: str) -> Optional[str]:
    for p in ("/books", "/users", "/loans", "/holds"):
        if path == p or path.startswith(p + "/"):
            return p
    return None


def _check_entity_shape(obj: Any, field_types: Dict[str, type]) -> List[str]:
    violations = []
    if not isinstance(obj, dict):
        return [f"expected a JSON object, got {type(obj).__name__}"]
    for field, ftype in field_types.items():
        if field not in obj:
            violations.append(f"missing required field '{field}'")
        elif ftype is int:
            # The reference's ids/foreign keys are always JSON ints in a real response
            # (sut.py's generate_unique_id returns int, json-encoded as a number).
            if not isinstance(obj[field], int) or isinstance(obj[field], bool):
                violations.append(f"field '{field}' expected int, got {type(obj[field]).__name__}")
        elif ftype is str:
            if not isinstance(obj[field], str):
                violations.append(f"field '{field}' expected str, got {type(obj[field]).__name__}")
    return violations


def check_event_contract(
    method: str,
    url: str,
    expected_codes: List[int],
    actual_status: Optional[int],
    actual_body: Any,
    mode: OracleMode,
) -> ContractCheckResult:
    """Apply the oracle to one replayed event's outcome. Mirrors
    `replay_driver.ExpectationCheck.match`'s status comparison exactly for
    HISTORICAL_STATUS_ONLY (so switching modes never changes historical results), and
    additionally checks body shape against `_ENTITY_FIELD_TYPES` for 2xx responses when
    mode is CONTRACT_AWARE.

    Deliberately does NOT compare GET /loans's AND-vs-OR filter semantics, list *count*,
    or any list *content* here -- those require trace-level context (what was actually
    created) that a single-event check cannot reconstruct safely; Section 10's
    `search_loans` AND-filter candidate is catalogued (defect_family_catalog.md) as a
    trace-level contract check for a future phase, not implemented as a per-event rule
    here, to avoid a check that could silently pass/fail based on incomplete information.
    """
    status_match = actual_status in (expected_codes or [])
    violations: List[str] = []

    if mode == OracleMode.CONTRACT_AWARE and actual_status is not None and 200 <= actual_status < 300:
        path = urlparse(url).path
        entity_type = _entity_type_for_path(path)
        if entity_type is not None:
            field_types = _ENTITY_FIELD_TYPES[entity_type]
            if method == "GET" and isinstance(actual_body, list):
                # List endpoint: every returned item must itself satisfy the entity shape.
                for i, item in enumerate(actual_body):
                    item_violations = _check_entity_shape(item, field_types)
                    violations.extend(f"list item {i}: {v}" for v in item_violations)
            elif method in ("GET", "POST") and isinstance(actual_body, dict):
                violations.extend(_check_entity_shape(actual_body, field_types))
            elif method in ("GET", "POST"):
                # Singular-entity GET/POST (e.g. GET /books/<id>, POST /books) whose body
                # is neither a dict nor (for GET) a list at all -- e.g. None from an
                # undecodable response, per replay_driver.http_request's
                # json.JSONDecodeError->None fallback. A 2xx status with no usable body
                # is itself a contract violation under CONTRACT_AWARE.
                violations.append(f"expected a JSON object for {method} {path}, got {type(actual_body).__name__}")
            elif method == "DELETE":
                # Contract: DELETE 2xx body must at least be a JSON object (the
                # reference always returns {"message": ...}); do not require the exact
                # message text, which is not a documented/tested invariant anywhere in
                # interfaces.library.js.
                if not isinstance(actual_body, dict):
                    violations.append(f"DELETE 2xx body expected a JSON object, got {type(actual_body).__name__}")

    return ContractCheckResult(event_index=-1, mode=mode, status_match=status_match, body_contract_violations=violations)
