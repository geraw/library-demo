"""
Phase 19 -- BodyAwareDiagnosticSpec definitions for C1 and C2, plugged into
`body_aware_instrumentation.py`. Mirrors `phase18_readiness/c3_diagnostic_spec.py`'s
pattern.
"""
from __future__ import annotations

import os
import sys
from typing import Any, List, Optional
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from body_aware_instrumentation import BodyAwareDiagnosticSpec  # noqa: E402
from contract_checks_c1_c2 import check_combined_loan_filter_subset, check_echo_consistency  # noqa: E402

C1_URL = "http://127.0.0.1:23261"
C2_URL = "http://127.0.0.1:23262"


def find_trigger_c1(ref_log: List[Any]) -> Optional[int]:
    """First event that is a GET /loans with BOTH userId and bookId query params
    present in its resolved URL. (Whether a genuinely distinguishing loan exists is
    determined by the check function itself at diagnosis time, per
    body_aware_instrumentation.py's documented design note.)"""
    for i, entry in enumerate(ref_log):
        detail = entry.detail if hasattr(entry, "detail") else {}
        if detail.get("method") != "GET":
            continue
        url = detail.get("url") or ""
        if urlparse(url).path != "/loans":
            continue
        qs = parse_qs(urlparse(url).query)
        if "userId" in qs and "bookId" in qs:
            return i
    return None


def find_trigger_c2(ref_log: List[Any]) -> Optional[int]:
    """First event that is a POST /books or POST /users whose sent title/name has
    leading or trailing whitespace (the genuine precondition AND trigger, coinciding,
    per the catalog's own description of C2)."""
    for i, entry in enumerate(ref_log):
        detail = entry.detail if hasattr(entry, "detail") else {}
        if detail.get("method") != "POST":
            continue
        url = detail.get("url") or ""
        path = urlparse(url).path
        if path not in ("/books", "/users"):
            continue
        sent = detail.get("sent_body")
        if not isinstance(sent, dict):
            continue
        field = "title" if path == "/books" else "name"
        value = sent.get(field)
        if isinstance(value, str) and value.strip() != value:
            return i
    return None


# check_combined_loan_filter_subset's signature is (method, url, actual_status,
# actual_body) -- 4 args, no sent_body -- while BodyAwareDiagnosticSpec.check_fn is
# called uniformly as (method, url, sent_body, actual_status, actual_body) -- 5 args,
# since C2's check needs sent_body. Adapt C1's check to the common 5-arg shape here
# rather than changing either check function's own signature.


def _c1_check_fn(method, url, sent_body, actual_status, actual_body):
    return check_combined_loan_filter_subset(method, url, actual_status, actual_body)


def _c2_check_fn(method, url, sent_body, actual_status, actual_body):
    return check_echo_consistency(method, url, sent_body, actual_status, actual_body)


C1_SPEC = BodyAwareDiagnosticSpec(name="C1", mutant_url=C1_URL, find_trigger=find_trigger_c1, check_fn=_c1_check_fn)
C2_SPEC = BodyAwareDiagnosticSpec(name="C2", mutant_url=C2_URL, find_trigger=find_trigger_c2, check_fn=_c2_check_fn)
