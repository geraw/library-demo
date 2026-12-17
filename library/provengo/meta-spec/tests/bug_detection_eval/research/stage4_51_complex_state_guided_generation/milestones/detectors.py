"""Stage 4.51 section 8: per-fault B1-B6 detection logic applied to a REPLAYED trace (real HTTP
responses from a real healthy or faulty SUT, via replay_driver.replay_full_trace), not to a
hard-coded Client-call sequence. This is what makes it reusable against generated variants
(Arm B/C traces with filler events inserted at arbitrary positions) rather than only the one
canonical seed trace each was built from.

Each detect_* function mirrors the EXACT final assertion already used by fault_oracles.py's own
check_B1/B4/B5/B6 (same comparison, same invariant) and by the validated standalone B2/B3 scripts
(research_analysis/final_optimization/full_15_fault_reassessment/scripts/
b2_three_book_chain.py, b3_deferred_repair_chain.py) -- reimplemented here only because those
either call Client methods directly (no generic trace to replay) or, for B2/B3, the trace JSON
has no Python assertion attached to it at all.

Matching is done by each event's own recorded `description` text (never by fixed index), so a
filler-event-bearing variant (parameterized_trigger_generator.py) is detected identically to the
unmodified seed -- filler events are always tagged "(filler)" and are skipped.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class DetectionResult:
    fault_id: str
    reachable: bool = False
    activated: Optional[bool] = None
    detected: bool = False
    note: str = ""
    evidence: dict = field(default_factory=dict)


def _desc(event: dict) -> str:
    return ((event.get("data") or {}).get("parameters") or {}).get("description", "")


def _is_filler(event: dict) -> bool:
    return "(filler)" in _desc(event)


def _find_last(events: list[dict], log: list, method: str, url_suffix: str, desc_contains: str) -> Optional[tuple]:
    """Returns (event, log_entry) for the LAST non-filler event matching method + a URL suffix
    (checked against the ORIGINAL, pre-substitution event url, since that is stable across
    filler insertion and across different real id substitutions) + a description substring."""
    best = None
    for ev, entry in zip(events, log):
        if _is_filler(ev):
            continue
        data = ev.get("data", {})
        if data.get("method") != method:
            continue
        if url_suffix not in data.get("url", ""):
            continue
        if desc_contains not in _desc(ev):
            continue
        best = (ev, entry)
    return best


def detect_B1(events: list[dict], log: list, id_map: dict) -> DetectionResult:
    r = DetectionResult("B1")
    match = _find_last(events, log, "POST", "/loans", "")
    # the terminal event is the LAST "Create: Loan" whose description does not correspond to an
    # earlier setup loan -- for the canonical B1 sequence (and any filler-only variant of it)
    # this is unambiguously the final loan(u3, b) call, since no later POST /loans exists.
    if match is None:
        r.note = "no terminal loan(u3,b) event found"
        return r
    ev, entry = match
    r.reachable = True
    status = entry.detail.get("actual_status")
    r.evidence = {"terminal_description": _desc(ev), "actual_status": status}
    r.activated = status == 400
    r.detected = r.activated is True
    r.note = "healthy expects 201; B1 faulty wrongly returns 400 (stale ticket owner blocks the fresh loan)"
    return r


def detect_B4(events: list[dict], log: list, id_map: dict) -> DetectionResult:
    r = DetectionResult("B4")
    match = _find_last(events, log, "GET", "/loans", "Read: Loans filtered")
    if match is None:
        r.note = "no terminal filtered GET /loans event found"
        return r
    ev, entry = match
    r.reachable = True
    body = entry.detail.get("actual_body")
    loan1_id = id_map.get("LOAN1")
    loan2_id = id_map.get("LOAN2")
    r.evidence = {"actual_body": body, "loan1_id": loan1_id, "loan2_id": loan2_id}
    obsolete = (isinstance(body, list) and len(body) == 1 and body[0].get("id") == loan1_id
                and loan1_id is not None and loan1_id != loan2_id)
    r.activated = obsolete
    r.detected = obsolete
    r.note = "cache merge must return the CURRENT loan id (loan2), not the obsolete first loan (loan1)"
    return r


def detect_B5(events: list[dict], log: list, id_map: dict) -> DetectionResult:
    r = DetectionResult("B5")
    match = _find_last(events, log, "GET", "/loans", "Read: Loans filtered")
    if match is None:
        r.note = "no terminal filtered GET /loans event found"
        return r
    ev, entry = match
    r.reachable = True
    body = entry.detail.get("actual_body")
    r.evidence = {"actual_body": body}
    still_present = isinstance(body, list) and len(body) > 0
    r.activated = still_present
    r.detected = still_present
    r.note = "GET /loans?userId=u1&bookId=b1 must be [] after the 200 delete; still-present means the obsolete-id delete silently failed"
    return r


def detect_B6(events: list[dict], log: list, id_map: dict) -> DetectionResult:
    r = DetectionResult("B6")
    match = _find_last(events, log, "GET", "/books", "Read: Books search")
    if match is None:
        r.note = "no terminal GET /books search event found"
        return r
    ev, entry = match
    r.reachable = True
    body = entry.detail.get("actual_body")
    book1_id = id_map.get("BOOK1")
    r.evidence = {"actual_body": body, "book1_id": book1_id}
    resurrected = isinstance(body, list) and any(row.get("id") == book1_id for row in body)
    r.activated = resurrected
    r.detected = resurrected
    r.note = "a deleted book must not reappear in a later catalog search after the last lease releases"
    return r


def detect_B2(events: list[dict], log: list, id_map: dict) -> DetectionResult:
    """STAGE 4.52 CORRECTION NOTE: this detector's "(before)"/"(after)" description-text match
    only ever fires on traces descended from THIS research module's own canonical seed script
    (generation/build_seed_traces.py), never on genuinely natural or motif-guided traces -- this
    is the exact description-string coupling defect Stage 4.51's own section 8 diagnosed.
    Investigation in Stage 4.52 found that the REAL, already-production-integrated detector
    (research_analysis/final_optimization/full_15_fault_reassessment/scripts/
    b2_generalized_adapter.py::find_b2_chain_candidates/_b2_chain_detected, wired into
    evaluate_selected_ensemble_v3/v4.py and reachable via cached_evaluate_v4.py) is ALREADY
    identity-based (model-local id + RTV-placeholder tracking via TraceObserver), not
    description-coupled at all -- this function was a redundant, inferior reimplementation, not
    the actual bottleneck. See research/stage4_52_detector_decoupling/ for the corrected
    re-evaluation; this function is kept only for Stage 4.51's own canonical-seed regression
    test and should not be used for natural/motif-guided trace evaluation."""
    r = DetectionResult("B2")
    before = _find_last(events, log, "GET", "/loans", "(before)")
    after = _find_last(events, log, "GET", "/loans", "(after)")
    if before is None or after is None:
        r.note = "no before/after GET /loans pair found"
        return r
    r.reachable = True
    before_body = before[1].detail.get("actual_body")
    after_body = after[1].detail.get("actual_body")
    r.evidence = {"before": before_body, "after": after_body}
    present_before = isinstance(before_body, list) and len(before_body) == 1
    vanished_after = isinstance(after_body, list) and len(after_body) == 0
    r.activated = present_before and vanished_after
    r.detected = r.activated is True
    r.note = "u1's unrelated loan must survive deleting a different, cycle-closing book"
    return r


def detect_B3(events: list[dict], log: list, id_map: dict) -> DetectionResult:
    """STAGE 4.52 CORRECTION NOTE: same defect class as detect_B2 above -- "Delete: Hold 2" only
    matches this module's own canonical seed script. The real, already-production-integrated
    detector (full_15_fault_reassessment/scripts/b3_deferred_repair_adapter.py::
    find_b3_deferred_repair_candidates/_b3_deferred_repair_detected, wired into
    evaluate_selected_ensemble_v4.py) already resolves the target/wrong-victim hold by real
    id_map identity, never by description text. Kept only for Stage 4.51's own canonical-seed
    regression; see research/stage4_52_detector_decoupling/ for the corrected re-evaluation."""
    r = DetectionResult("B3")
    delete_match = _find_last(events, log, "DELETE", "/holds/", "Delete: Hold 2")
    final_match = _find_last(events, log, "GET", "/holds", "")
    if delete_match is None or final_match is None:
        r.note = "no target-hold delete or final GET /holds event found"
        return r
    r.reachable = True
    delete_status = delete_match[1].detail.get("actual_status")
    final_body = final_match[1].detail.get("actual_body")
    target_id = id_map.get("HOLD2")
    r.evidence = {"delete_status": delete_status, "final_holds": final_body, "target_hold_id": target_id}
    present_ids = {h.get("id") for h in final_body} if isinstance(final_body, list) else set()
    target_survived = target_id in present_ids
    r.activated = (delete_status == 200) and target_survived
    r.detected = r.activated is True
    r.note = "a 200 delete of the targeted hold must actually remove it; survival means a different hold was removed by stale-position bookkeeping"
    return r


DETECTORS = {
    "B1": detect_B1, "B2": detect_B2, "B3": detect_B3,
    "B4": detect_B4, "B5": detect_B5, "B6": detect_B6,
}
