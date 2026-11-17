"""
Phase 17 -- N1/N2/N3 MutantDiagnosticSpec definitions for the generic
precondition_trigger_instrumentation module. Mirrors the precondition logic Phase
15/16 already validated (phase15_mutant_audit.md, n2_n3_failure_mode_audit.py), just
expressed against the reusable Section-5 API instead of one-off per-mutant scripts.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from precondition_trigger_instrumentation import MutantDiagnosticSpec, PreconditionInfo

N1_URL = "http://127.0.0.1:23256"
N2_URL = "http://127.0.0.1:23257"
N3_URL = "http://127.0.0.1:23258"


def _data(ev):
    return ev.get("data", {}) if isinstance(ev, dict) else {}


def _is_genuine(d: Dict[str, Any], verb: str) -> bool:
    p = d.get("parameters") or {}
    desc = p.get("description") or ""
    return d.get("lib") == "REST" and d.get("method") == verb and desc.startswith(
        "Create: " if verb == "POST" else "Delete: "
    )


def scan_n1(events: List[Any], ref_log: List[Any]) -> Optional[PreconditionInfo]:
    """N1: precondition == trigger (an empty-title create IS the fault-triggering
    event); find the first genuine create-book event whose sent body has title=='' ."""
    for i, ev in enumerate(events):
        d = _data(ev)
        if d.get("method") != "POST" or "/books" not in (d.get("url") or ""):
            continue
        if i >= len(ref_log):
            continue
        sent = ref_log[i].detail.get("sent_body") or {}
        if sent.get("title") == "":
            return PreconditionInfo(precondition_event_index=i, trigger_event_index=i)
    return None


def scan_n2(events: List[Any], ref_log: List[Any]) -> Optional[PreconditionInfo]:
    """N2: precondition == a genuine, successful (status 200) loan delete; trigger ==
    a LATER genuine create-loan re-offering the exact same (user,book) pair."""
    precondition_index = None
    precondition_pair = None
    for i, ev in enumerate(events):
        d = _data(ev)
        if i >= len(ref_log):
            continue
        status = ref_log[i].detail.get("actual_status")
        path = d.get("url") or ""
        if precondition_index is None and status == 200 and "/loans/" in path and _is_genuine(d, "DELETE"):
            parts = path.rstrip("/").split("/")
            if len(parts) >= 4:
                try:
                    u, b = int(parts[-2]), int(parts[-1])
                except ValueError:
                    u, b = parts[-2], parts[-1]
                precondition_index, precondition_pair = i, (u, b)
            continue
        if precondition_index is not None and i > precondition_index and status is not None \
                and "/loans" in path and d.get("method") == "POST" and _is_genuine(d, "POST"):
            sent = ref_log[i].detail.get("sent_body") or {}
            if (sent.get("userId"), sent.get("bookId")) == precondition_pair:
                return PreconditionInfo(precondition_index, i, {"pair": precondition_pair})
    if precondition_index is None:
        return None
    return PreconditionInfo(precondition_index, None, {"pair": precondition_pair})


def scan_n3(events: List[Any], ref_log: List[Any]) -> Optional[PreconditionInfo]:
    """N3: precondition == a genuine successful hold-delete whose book has a
    concurrently-active loan (from ANY user) at that moment; trigger coincides with
    the precondition (the delete call itself is what N3 wrongly blocks)."""
    active_loans_by_book: Dict[Any, int] = {}
    active_holds: Dict[Any, Any] = {}
    for i, ev in enumerate(events):
        d = _data(ev)
        if i >= len(ref_log):
            continue
        status = ref_log[i].detail.get("actual_status")
        path = d.get("url") or ""
        if status == 201 and "/loans" in path and _is_genuine(d, "POST"):
            sent = ref_log[i].detail.get("sent_body") or {}
            b = sent.get("bookId")
            if b is not None:
                active_loans_by_book[b] = active_loans_by_book.get(b, 0) + 1
        if status == 200 and "/loans/" in path and _is_genuine(d, "DELETE"):
            parts = path.rstrip("/").split("/")
            if len(parts) >= 4:
                try:
                    b = int(parts[-1])
                except ValueError:
                    b = parts[-1]
                if b in active_loans_by_book:
                    active_loans_by_book[b] = max(0, active_loans_by_book[b] - 1)
        if status == 201 and "/holds" in path and _is_genuine(d, "POST"):
            created = ref_log[i].detail.get("captured_id_mapping") or {}
            sent = ref_log[i].detail.get("sent_body") or {}
            for _key, sid in created.items():
                active_holds[sid] = (sent.get("userId"), sent.get("bookId"))
        if status == 200 and "/holds/" in path and _is_genuine(d, "DELETE"):
            parts = path.rstrip("/").split("/")
            hold_sid = parts[-1]
            try:
                hold_sid = int(hold_sid)
            except ValueError:
                pass
            pair = active_holds.get(hold_sid)
            if pair is not None and active_loans_by_book.get(pair[1], 0) > 0:
                return PreconditionInfo(i, i, {"pair": pair})
    return None


SPECS = {
    "N1": MutantDiagnosticSpec(
        name="N1", mutant_url=N1_URL, precondition_scan=scan_n1,
        expected_reference_status_at_trigger=400,
        is_divergence=lambda ref, mut: ref == 400 and mut == 201,
    ),
    "N2": MutantDiagnosticSpec(
        name="N2", mutant_url=N2_URL, precondition_scan=scan_n2,
        expected_reference_status_at_trigger=201,
        is_divergence=lambda ref, mut: ref == 201 and mut != 201,
    ),
    "N3": MutantDiagnosticSpec(
        name="N3", mutant_url=N3_URL, precondition_scan=scan_n3,
        expected_reference_status_at_trigger=200,
        is_divergence=lambda ref, mut: ref == 200 and mut != 200,
    ),
}
