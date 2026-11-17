"""
Phase 18 -- C3 MutantDiagnosticSpec, plugged into Phase 17's reusable
precondition_trigger_instrumentation module (never touches phase14b_features/).

C3: GET /loans with a non-numeric/zero/negative userId or bookId filter.
Precondition == trigger (the malformed GET request IS the fault-triggering event,
exactly like N1 -- there is no separate earlier "setup" step).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "phase17_sensitivity"))
from precondition_trigger_instrumentation import MutantDiagnosticSpec, PreconditionInfo  # noqa: E402

C3_URL = "http://127.0.0.1:23260"


def _data(ev):
    return ev.get("data", {}) if isinstance(ev, dict) else {}


def scan_c3(events: List[Any], ref_log: List[Any]) -> Optional[PreconditionInfo]:
    for i, ev in enumerate(events):
        d = _data(ev)
        if d.get("method") != "GET" or "loans" not in (d.get("url") or ""):
            continue
        name = (d.get("model") or {}).get("name", "")
        if name.startswith("Req: readLoans (invalid"):
            return PreconditionInfo(precondition_event_index=i, trigger_event_index=i)
    return None


C3_SPEC = MutantDiagnosticSpec(
    name="C3", mutant_url=C3_URL, precondition_scan=scan_c3,
    expected_reference_status_at_trigger=400,
    is_divergence=lambda ref, mut: ref == 400 and mut != 400,
)
