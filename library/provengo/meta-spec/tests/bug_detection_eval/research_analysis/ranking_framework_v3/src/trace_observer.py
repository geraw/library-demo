"""Section 2.1: reusable write-read observation mechanism for the research-owned fault pipeline.

Phase 2's fault_pipeline_adapter.py handled F2/F5 (BODY-type: the write's OWN response is wrong)
by comparing one response field at one index between healthy/faulty replays. The remaining 9
faults (F3, F4, B2, B3, B4, B5, B6, C1, C3) are STATE or BODY+STATE type per fault_oracles.py's
own docstrings: the bug is only observable in a LATER read (GET) that should or shouldn't still
show the effect of an earlier write. This module factors out the parts that are genuinely shared
across all of them -- entity-key extraction (including the two DIFFERENT encodings actually used
in real trace data, confirmed below) and relating a write event to a later read event by entity
identity -- while deliberately NOT assuming one matching algorithm fits every fault (the brief's
own instruction: "Do not assume that every fault can be evaluated using exactly the same
mechanism"). Each fault's actual precondition shape (which entities, which order, which other
operations are and aren't allowed in between) stays in its own small adapter in
state_fault_adapters.py, built ON TOP of this module's primitives.

Confirmed from real data, not assumed from any docstring (two DIFFERENT entity-reference
encodings exist in the same trace, depending on event role):
  - POST/DELETE events (writes): `data.parameters.<field>` is a PLAIN model-local number
    (e.g. `"bookId": 2`), or >= NONEXISTENT_ID_THRESHOLD for a deliberately-nonexistent reference.
    This is what Phase 2's fault_pipeline_adapter.py already found and fixed for F2/F5.
  - GET events (reads): `data.parameters.<field>` (when used for a query string, e.g. `?userId=`)
    is an "@{TYPE<n>}" RTV PLACEHOLDER STRING (e.g. `"userId": "@{USER1}"`), and a GET on a
    specific resource embeds the same placeholder directly in `data.url`
    (e.g. "/books/@{BOOK3}"), never a plain number -- this is real.build_full_url's own
    substitution target (see replay_driver.py's build_full_url docstring, which the author of
    this module re-verified against real pool JSON rather than trusting the docstring's prose
    alone: real_fault_detection_sprint/data/fresh_pool.json trace 0 has 20 GET events, every
    query-string reference uses "@{...}" and every plain-number reference is a deliberately
    nonexistent id used raw, e.g. "DELETE /holds/1000000001" with no placeholder at all).
  Both encodings resolve to the SAME id_map key format replay_driver.py itself builds
  ("USER1", "BOOK4", ...) -- just by two different parsing rules, unified here.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

NONEXISTENT_ID_THRESHOLD = 1000000  # matches ensemble-code.js CTD_NONEXISTENT_ID_THRESHOLD exactly
PLACEHOLDER_RE = re.compile(r"@\{([A-Z]+)(\d+)\}")
FIELD_TO_TYPE = {"userId": "USER", "bookId": "BOOK", "holdId": "HOLD", "id": None}  # "id" is type-ambiguous; caller supplies type


def entity_key_from_plain_number(raw: Any, entity_type: str) -> Optional[str]:
    """POST/DELETE write-event encoding: a plain model-local number, or None if missing,
    non-numeric, or >= the deliberately-nonexistent-id marker threshold."""
    if raw is None or isinstance(raw, bool):
        return None
    try:
        n = float(raw)
    except (TypeError, ValueError):
        return None
    if n != int(n) or n <= 0 or n >= NONEXISTENT_ID_THRESHOLD:
        return None
    return f"{entity_type}{int(n)}"


def entity_key_from_placeholder(raw: Any) -> Optional[str]:
    """GET read-event encoding: an "@{TYPE<n>}" RTV placeholder string, or None if `raw` isn't
    one (e.g. it's a deliberately-nonexistent raw integer, used unwrapped by GET events too)."""
    if not isinstance(raw, str):
        return None
    m = PLACEHOLDER_RE.fullmatch(raw)
    return f"{m.group(1)}{m.group(2)}" if m else None


def entity_key_from_url_path(url: str) -> List[str]:
    """Every "@{TYPE<n>}" placeholder embedded directly in a URL path (e.g. a GET/DELETE on a
    specific resource, "/books/@{BOOK3}" or "/loans/@{USER1}/@{BOOK2}"), in path order."""
    return [f"{t}{n}" for t, n in PLACEHOLDER_RE.findall(url or "")]


@dataclass
class EntityLifecycle:
    key: str
    created_at: Optional[int] = None       # index into rest_events of the creating POST
    deleted_at: List[int] = field(default_factory=list)   # indices of DELETE events on this key (usually 0 or 1)
    recreated_at: List[int] = field(default_factory=list)  # later creation of a DIFFERENT entity reusing this id, if any


class TraceObserver:
    """Builds a lightweight, read-only view of one trace's REST events: which entities were
    created/deleted when, and utilities to find write/read event pairs by shared entity identity.
    Does not replay anything itself -- callers still use replay_driver.py for the actual
    healthy/faulty SUT execution, exactly as Phase 2's adapter does; this only helps decide WHICH
    (write_index, read_index) pairs are worth replaying for a given fault's precondition.
    """

    CREATE_ROUTES = [("POST", "/users", "USER"), ("POST", "/books", "BOOK"), ("POST", "/holds", "HOLD")]
    # loans have no single numeric id in this model (identified by the (userId,bookId) pair) --
    # callers needing loan identity should correlate by (userId,bookId), not a "LOAN<n>" key.

    def __init__(self, rest_events: List[dict]):
        self.events = rest_events
        self.lifecycles: Dict[str, EntityLifecycle] = {}
        self._scan()

    def _scan(self) -> None:
        for i, ev in enumerate(self.events):
            d = ev.get("data") or {}
            method, url = d.get("method"), d.get("url") or ""
            path = url.split("?")[0]
            params = d.get("parameters") or {}
            for m, suffix, etype in self.CREATE_ROUTES:
                if method == m and path.rstrip("/").endswith(suffix) and "id" in params:
                    key = entity_key_from_plain_number(params.get("id"), etype)
                    if key is None:
                        continue
                    lc = self.lifecycles.setdefault(key, EntityLifecycle(key=key))
                    if lc.created_at is None:
                        lc.created_at = i
                    else:
                        lc.recreated_at.append(i)
            if method == "DELETE":
                for key in entity_key_from_url_path(path):
                    self.lifecycles.setdefault(key, EntityLifecycle(key=key)).deleted_at.append(i)

    def alive_at(self, key: str, idx: int) -> bool:
        """Whether `key` was created at/before `idx` and not yet deleted at/before `idx` (using
        the most recent create <= idx, so a delete-then-recreate-same-id sequence is handled)."""
        lc = self.lifecycles.get(key)
        if lc is None or lc.created_at is None or lc.created_at > idx:
            return False
        last_create = lc.created_at
        for r in lc.recreated_at:
            if r <= idx:
                last_create = r
        return not any(last_create < d <= idx for d in lc.deleted_at)

    def deleted_before(self, key: str, idx: int) -> bool:
        lc = self.lifecycles.get(key)
        return bool(lc and any(d <= idx for d in lc.deleted_at))

    def find(self, method: str, path_suffix: str, after: int = -1, before: Optional[int] = None) -> List[int]:
        """Indices of events matching (method, URL path ending in `path_suffix`) within
        (after, before) exclusive/inclusive bounds, in trace order."""
        out = []
        for i, ev in enumerate(self.events):
            if i <= after or (before is not None and i >= before):
                continue
            d = ev.get("data") or {}
            if d.get("method") == method and (d.get("url") or "").split("?")[0].rstrip("/").endswith(path_suffix):
                out.append(i)
        return out

    def read_param_key(self, idx: int, field_name: str) -> Optional[str]:
        """A GET event's query-string entity reference at `field_name` (placeholder-encoded), or
        None. Separate from `write_param_key` because the two event roles use different
        encodings (see module docstring) -- conflating them would silently never match."""
        d = self.events[idx].get("data") or {}
        return entity_key_from_placeholder((d.get("parameters") or {}).get(field_name))

    def write_param_key(self, idx: int, field_name: str, entity_type: str) -> Optional[str]:
        """A POST/DELETE event's entity reference at `field_name` (plain-number-encoded)."""
        d = self.events[idx].get("data") or {}
        return entity_key_from_plain_number((d.get("parameters") or {}).get(field_name), entity_type)

    def path_keys(self, idx: int) -> List[str]:
        """Every placeholder-encoded entity key embedded directly in event `idx`'s URL path."""
        return entity_key_from_url_path((self.events[idx].get("data") or {}).get("url") or "")
