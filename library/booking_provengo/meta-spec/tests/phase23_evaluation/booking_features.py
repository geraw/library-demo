"""
Phase 23 Section 6/7/9 - Basic and Suspicious State Feature definitions for the booking domain,
plus an INDEPENDENT reconstruction verifier.

Design note on independence (Section 9's "must not simply call the same predicate implementation
under test"): this project's booking model has NO live marker-emission bthreads at all (an
honest, disclosed scope reduction - see PHASE23_REPORT.md Section F) - there is no "same
implementation" to accidentally wrap. `extract_features_from_replay` is the SOLE ground-truth
channel, and it is built by replaying the real recorded HTTP request/response pairs
(booking_replay_driver.EventOutcome.detail) and re-deriving every predicate directly from
BUSINESS_INVARIANTS.md's text, never by importing or calling sut.py's own guard logic.

No feature below was selected, renamed, or dropped using any mutation-detection outcome - at the
point this file was written, no mutant had yet been designed (Section 10 comes after this file
in Phase 23's own execution order).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

BASIC_FEATURES = [
    "CUSTOMER_DELETE_ELIGIBLE",
    "EMPLOYEE_DELETE_ELIGIBLE",
    "RESOURCE_DELETE_ELIGIBLE",
    "APPOINTMENT_CREATABLE",
    "EMPLOYEE_ACTIVE",
]

# All 9 isolate exactly one invariant each except S5/S6/S7/S9, which require a multi-step
# interaction across appointments. See PHASE23_REPORT.md Section F for the full predicate text.
SUSPICIOUS_FEATURES = [
    "APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY",   # INV-2 isolated
    "APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY",   # INV-1 isolated
    "APPOINTMENT_BLOCKED_VIA_BOTH_SLOTS",           # INV-1 AND INV-2 simultaneously
    "APPOINTMENT_BLOCKED_VIA_INACTIVE_EMPLOYEE",    # INV-3 (asymmetric: no resource equivalent)
    "DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT",         # INV-4, unified across entity types
    "RESOURCE_SHARED_BY_COMPETING_EMPLOYEES",       # multi-relationship: >=2 distinct employees booked the same resource
    "EMPLOYEE_DOUBLE_BOOKED_ACROSS_RESOURCES",      # multi-relationship: >=2 distinct resources booked by the same employee
    "REASSIGNMENT_AFTER_CANCELLATION",              # INV-6: same (emp,res,slot) triple create->cancel->create again
    "DOUBLE_CANCEL_ATTEMPTED",                      # INV-5: a second cancel on an already-cancelled appointment
]

# Predeclared, mutation-blind cardinality-matched secondary set (Section 9/Phase 21's established
# convention): the 5 single-invariant-isolating features, chosen by that structural property
# alone, decided before any mutant existed.
SUSPICIOUS_FEATURES_CARDINALITY_MATCHED_5 = [
    "APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY",
    "APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY",
    "APPOINTMENT_BLOCKED_VIA_BOTH_SLOTS",
    "APPOINTMENT_BLOCKED_VIA_INACTIVE_EMPLOYEE",
    "DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT",
]


def _path(url: str) -> List[str]:
    return [p for p in urlparse(url).path.split("/") if p]


@dataclass
class _ApptRecord:
    emp_id: int
    res_id: int
    slot: int
    cust_id: int
    cancelled_once: bool = False


def extract_features_from_replay(log: List[Any]) -> Set[str]:
    """`log` is the list of EventOutcome objects booking_replay_driver.replay_full_trace returns
    (or an equivalent list of objects/dicts exposing the same `.detail`/`.classification` shape).
    Returns the set of feature names observed to become true at any point while replaying."""
    features: Set[str] = set()

    customers: Set[int] = set()
    employees_active: Dict[int, bool] = {}
    resources: Set[int] = set()
    active_appts: Dict[int, _ApptRecord] = {}
    resource_employees_seen: Dict[int, Set[int]] = {}
    employee_resources_seen: Dict[int, Set[int]] = {}
    triples_ever_created: Set[tuple] = set()
    triples_cancelled: Set[tuple] = set()

    def has_active_for_customer(cid: int) -> bool:
        return any(a.cust_id == cid for a in active_appts.values())

    def has_active_for_employee(eid: int) -> bool:
        return any(a.emp_id == eid for a in active_appts.values())

    def has_active_for_resource(rid: int) -> bool:
        return any(a.res_id == rid for a in active_appts.values())

    for entry in log:
        detail = getattr(entry, "detail", None) if not isinstance(entry, dict) else entry.get("detail")
        classification = getattr(entry, "classification", None) if not isinstance(entry, dict) else entry.get("classification")
        if classification != "replayed" or not detail:
            continue

        method = detail.get("method")
        url = detail.get("url") or ""
        status = detail.get("actual_status")
        sent_body = detail.get("sent_body") or {}
        resp_body = detail.get("actual_body") or {}
        segments = _path(url)
        if not segments:
            continue
        resource_kind = segments[0]

        if method == "POST" and resource_kind == "customers" and status == 201:
            cid = resp_body.get("id")
            if cid is not None:
                customers.add(cid)
                features.add("CUSTOMER_DELETE_ELIGIBLE")  # freshly created, no appointment yet

        elif method == "POST" and resource_kind == "employees" and len(segments) == 1 and status == 201:
            eid = resp_body.get("id")
            if eid is not None:
                employees_active[eid] = True
                features.add("EMPLOYEE_ACTIVE")
                features.add("EMPLOYEE_DELETE_ELIGIBLE")

        elif method == "POST" and resource_kind == "resources" and status == 201:
            rid = resp_body.get("id")
            if rid is not None:
                resources.add(rid)
                features.add("RESOURCE_DELETE_ELIGIBLE")

        elif method == "PATCH" and resource_kind == "employees" and len(segments) == 2:
            eid = int(segments[1])
            if status == 200 and "active" in sent_body:
                employees_active[eid] = bool(sent_body["active"])
                if employees_active[eid]:
                    features.add("EMPLOYEE_ACTIVE")

        elif method == "POST" and resource_kind == "appointments" and len(segments) == 1:
            if status == 201:
                aid = resp_body.get("id")
                emp_id, res_id, cust_id, slot = sent_body.get("employeeId"), sent_body.get("resourceId"), sent_body.get("customerId"), sent_body.get("slot")
                if aid is not None and None not in (emp_id, res_id, cust_id, slot):
                    active_appts[aid] = _ApptRecord(emp_id, res_id, slot, cust_id)
                    features.add("APPOINTMENT_CREATABLE")
                    triple = (emp_id, res_id, slot)
                    if triple in triples_cancelled:
                        features.add("REASSIGNMENT_AFTER_CANCELLATION")
                    triples_ever_created.add(triple)
                    resource_employees_seen.setdefault(res_id, set()).add(emp_id)
                    employee_resources_seen.setdefault(emp_id, set()).add(res_id)
                    if len(resource_employees_seen[res_id]) >= 2:
                        features.add("RESOURCE_SHARED_BY_COMPETING_EMPLOYEES")
                    if len(employee_resources_seen[emp_id]) >= 2:
                        features.add("EMPLOYEE_DOUBLE_BOOKED_ACROSS_RESOURCES")
            elif status == 400:
                emp_id, res_id, slot = sent_body.get("employeeId"), sent_body.get("resourceId"), sent_body.get("slot")
                if emp_id is not None and res_id is not None and slot is not None:
                    inactive = not employees_active.get(emp_id, True)
                    emp_busy = any(a.emp_id == emp_id and a.slot == slot for a in active_appts.values())
                    res_busy = any(a.res_id == res_id and a.slot == slot for a in active_appts.values())
                    if inactive:
                        features.add("APPOINTMENT_BLOCKED_VIA_INACTIVE_EMPLOYEE")
                    elif emp_busy and res_busy:
                        features.add("APPOINTMENT_BLOCKED_VIA_BOTH_SLOTS")
                    elif emp_busy:
                        features.add("APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY")
                    elif res_busy:
                        features.add("APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY")
                    # else: unclassified 400 (not expected given the model's own query gating;
                    # left unclassified rather than forced, consistent with this project's
                    # "never force an unresolved case into a clean story" norm).

        elif method == "POST" and resource_kind == "appointments" and len(segments) == 3 and segments[2] == "cancel":
            aid = int(segments[1])
            if status == 200:
                rec = active_appts.pop(aid, None)
                if rec is not None:
                    triples_cancelled.add((rec.emp_id, rec.res_id, rec.slot))
            elif status == 400:
                features.add("DOUBLE_CANCEL_ATTEMPTED")

        elif method == "DELETE" and resource_kind in ("customers", "employees", "resources"):
            eid = int(segments[1])
            if status == 400:
                features.add("DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT")
            elif status == 200:
                if resource_kind == "customers":
                    customers.discard(eid)
                elif resource_kind == "employees":
                    employees_active.pop(eid, None)
                elif resource_kind == "resources":
                    resources.discard(eid)

        # Delete-eligibility is also re-affirmed any time we observe the relevant entity with no
        # active appointment at all (covers the "stayed eligible" / re-became-eligible case, not
        # just the instant of creation).
        if customers and any(not has_active_for_customer(c) for c in customers):
            features.add("CUSTOMER_DELETE_ELIGIBLE")
        if employees_active and any(not has_active_for_employee(e) for e in employees_active):
            features.add("EMPLOYEE_DELETE_ELIGIBLE")
        if resources and any(not has_active_for_resource(r) for r in resources):
            features.add("RESOURCE_DELETE_ELIGIBLE")

    return features
