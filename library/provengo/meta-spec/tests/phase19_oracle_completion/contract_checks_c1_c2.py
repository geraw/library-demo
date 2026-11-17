"""
Phase 19 Section 1 -- the two missing CONTRACT_AWARE oracle checks Phase 17/18
catalogued but deliberately did not build (`phase17_sensitivity/defect_family_catalog.md`
C1/C2 entries), each flagged there as "a new oracle capability this phase did not
build, not claimed as already supported."

RESEARCH / EXPERIMENTAL ARTIFACT ONLY. Additive only: does NOT import, modify, or call
`phase17_sensitivity/contract_aware_oracle.py` -- that file (and the historical
status-only oracle it wraps) stays byte-for-byte unchanged. These are new, independent
check functions; Section 5's `combined_contract_violations` composes them for callers
that want both the Phase 17 shape/type checks and these two new ones together, without
editing the frozen Phase 17 module.

Contract basis, re-verified fresh from the real `library/sut/sut.py` (not assumed):

C1 -- GET /loans combined filter (sut.py:296-320 `search_loans`): when BOTH `userId`
and `bookId` query params are present, the reference narrows sequentially (AND): every
item in the response must satisfy *both* filters. This is checkable from a single
response alone -- no trace-level reconstruction needed, a simpler, equivalent
formulation of Phase 17's "subset invariant" framing: an AND->OR mutant returns a
strict superset whenever a loan matches only one of the two filters, so "every
returned item satisfies both filters" is violated by exactly the same traces that
would reveal AND-vs-OR divergence, and can never be violated by the real reference
(whose own code already guarantees this).

C2 -- POST /books / POST /users echo-exactness (sut.py:188-196 `add_book` / sut.py
`add_user`, confirmed identical structure): the reference performs no normalization --
the submitted `title`/`name` is stored and echoed back byte-for-byte. A response field
that differs from the exact submitted value (e.g. a "helpful" `.strip()`) violates this.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, parse_qs


def _entity_type_for_path(path: str) -> Optional[str]:
    for p in ("/books", "/users", "/loans", "/holds"):
        if path == p or path.startswith(p + "/"):
            return p
    return None


def check_combined_loan_filter_subset(
    method: str,
    url: str,
    actual_status: Optional[int],
    actual_body: Any,
) -> List[str]:
    """C1's new check. Applies only to `GET /loans` 2xx responses where BOTH `userId`
    and `bookId` query params are present. Every returned item must satisfy both
    filters exactly (int equality) -- violated by an AND->OR mutant whenever at least
    one loan matches only one of the two filters; never violated by a correct AND
    implementation. Returns [] (no violation) for every inapplicable case (wrong
    method/path, missing filter, non-2xx, non-list body) -- this check is silent
    outside its own narrow scope, by design."""
    if method != "GET":
        return []
    path = urlparse(url).path
    if _entity_type_for_path(path) != "/loans":
        return []
    if actual_status is None or not (200 <= actual_status < 300):
        return []
    qs = parse_qs(urlparse(url).query)
    if "userId" not in qs or "bookId" not in qs:
        return []
    try:
        want_user = int(qs["userId"][0])
        want_book = int(qs["bookId"][0])
    except (ValueError, IndexError):
        return []  # malformed filter is C3's territory, not this check's
    if not isinstance(actual_body, list):
        return [f"expected a JSON list for combined-filter GET /loans, got {type(actual_body).__name__}"]

    violations = []
    for i, item in enumerate(actual_body):
        if not isinstance(item, dict):
            continue  # shape defects are the Phase 17 _check_entity_shape's job, not this one's
        if item.get("userId") != want_user or item.get("bookId") != want_book:
            violations.append(
                f"item {i} (userId={item.get('userId')!r}, bookId={item.get('bookId')!r}) "
                f"does not satisfy combined filter userId={want_user}&bookId={want_book} "
                f"-- AND-filter subset invariant violated"
            )
    return violations


def check_echo_consistency(
    method: str,
    url: str,
    sent_body: Any,
    actual_status: Optional[int],
    actual_body: Any,
) -> List[str]:
    """C2's new check. Applies only to `POST /books` / `POST /users` 2xx responses.
    The response's `title` (books) or `name` (users) must equal the exact string that
    was sent -- any difference (e.g. a stripped/normalized value) is a contract
    violation, since the reference performs no normalization at all. Silent ([])
    outside this narrow scope."""
    if method != "POST":
        return []
    path = urlparse(url).path
    entity_type = _entity_type_for_path(path)
    if entity_type not in ("/books", "/users"):
        return []
    if actual_status is None or not (200 <= actual_status < 300):
        return []
    field = "title" if entity_type == "/books" else "name"
    if not isinstance(sent_body, dict) or field not in sent_body or not isinstance(sent_body[field], str):
        return []
    if not isinstance(actual_body, dict) or field not in actual_body:
        return []  # missing-field is Phase 17's _check_entity_shape's job
    sent_value = sent_body[field]
    actual_value = actual_body[field]
    if actual_value != sent_value:
        return [
            f"{entity_type} create echoed '{field}'={actual_value!r}, "
            f"but the exact value sent was {sent_value!r} -- echo-consistency violated"
        ]
    return []


def combined_contract_violations(
    method: str,
    url: str,
    sent_body: Any,
    actual_status: Optional[int],
    actual_body: Any,
) -> List[str]:
    """Convenience composition of both new Phase 19 checks for one event. Does not
    include Phase 17's shape/type checks (`contract_aware_oracle.check_event_contract`)
    -- a caller wanting both runs both functions and concatenates, keeping this module
    independent of the frozen Phase 17 file as stated above."""
    return (
        check_combined_loan_filter_subset(method, url, actual_status, actual_body)
        + check_echo_consistency(method, url, sent_body, actual_status, actual_body)
    )
