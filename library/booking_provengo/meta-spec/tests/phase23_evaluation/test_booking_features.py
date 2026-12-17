"""
Phase 23 Section 7/9/10 (test matrix) for booking_features.py's independent verifier, using
hand-built SYNTHETIC replay logs (clearly distinguished from the real generated traces used for
empirical reachability in run_diagnostic_pilot.py). Each test builds the minimal sequence of
fake "replayed" EventOutcome-shaped dicts needed to trigger (or deliberately not trigger) one
feature, so a false positive/negative is directly attributable.

Run: python library/booking_provengo/meta-spec/tests/phase23_evaluation/test_booking_features.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from booking_features import extract_features_from_replay, BASIC_FEATURES, SUSPICIOUS_FEATURES  # noqa: E402

BASE = "http://127.0.0.1:23252"


def ev(method, url, status, sent_body=None, actual_body=None):
    return {"classification": "replayed", "detail": {
        "method": method, "url": url, "actual_status": status,
        "sent_body": sent_body or {}, "actual_body": actual_body or {},
    }}


def create_customer(cid):
    return ev("POST", BASE + "/customers", 201, {"name": "C"}, {"id": cid, "name": "C"})


def create_employee(eid, active=True):
    return ev("POST", BASE + "/employees", 201, {"name": "E", "active": active}, {"id": eid, "name": "E", "active": active})


def create_resource(rid):
    return ev("POST", BASE + "/resources", 201, {"name": "R"}, {"id": rid, "name": "R"})


def create_appt(aid, cust, emp, res, slot, status=201):
    body = {"customerId": cust, "employeeId": emp, "resourceId": res, "slot": slot}
    actual = {"id": aid, **body} if status == 201 else {"error": "blocked"}
    return ev("POST", BASE + "/appointments", status, body, actual)


def cancel_appt(aid, status=200):
    return ev("POST", f"{BASE}/appointments/{aid}/cancel", status)


def patch_employee(eid, active, status=200):
    return ev("PATCH", f"{BASE}/employees/{eid}", status, {"active": active})


def delete_entity(kind, eid, status=200):
    return ev("DELETE", f"{BASE}/{kind}/{eid}", status)


# --- Basic features ---

def test_customer_delete_eligible_positive():
    feats = extract_features_from_replay([create_customer(1)])
    assert "CUSTOMER_DELETE_ELIGIBLE" in feats


def test_customer_delete_eligible_is_true_at_creation_even_if_booked_later():
    # "Eligible at some point in the trace" (this feature's documented semantics, matching
    # library-demo's own existence-based convention) is true here: the customer genuinely WAS
    # eligible for the instant between its own creation and the appointment that later books it.
    # This is correct behavior, not a false positive - a true negative test for this feature
    # would need a customer that is NEVER eligible at any point, which this feature's granularity
    # (existence-based, not "still eligible at the end") cannot produce from a create+book
    # sequence, since creation itself always passes through an eligible instant.
    log = [create_customer(1), create_employee(10), create_resource(20), create_appt(100, 1, 10, 20, 1)]
    feats = extract_features_from_replay(log)
    assert "CUSTOMER_DELETE_ELIGIBLE" in feats


def test_employee_delete_eligible_and_active_positive():
    feats = extract_features_from_replay([create_employee(1)])
    assert "EMPLOYEE_DELETE_ELIGIBLE" in feats
    assert "EMPLOYEE_ACTIVE" in feats


def test_resource_delete_eligible_positive():
    feats = extract_features_from_replay([create_resource(1)])
    assert "RESOURCE_DELETE_ELIGIBLE" in feats


def test_appointment_creatable_positive():
    log = [create_customer(1), create_employee(10), create_resource(20), create_appt(100, 1, 10, 20, 1)]
    feats = extract_features_from_replay(log)
    assert "APPOINTMENT_CREATABLE" in feats


def test_appointment_creatable_absent_with_no_creates():
    feats = extract_features_from_replay([create_customer(1)])
    assert "APPOINTMENT_CREATABLE" not in feats


# --- Suspicious features: single-invariant isolation ---

def test_blocked_via_employee_slot_only():
    log = [create_appt(100, 1, 10, 20, 1), create_appt(101, 1, 10, 21, 1, status=400)]
    feats = extract_features_from_replay(log)
    assert "APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY" in feats
    assert "APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY" not in feats
    assert "APPOINTMENT_BLOCKED_VIA_BOTH_SLOTS" not in feats


def test_blocked_via_resource_slot_only():
    log = [create_appt(100, 1, 10, 20, 1), create_appt(101, 1, 11, 20, 1, status=400)]
    feats = extract_features_from_replay(log)
    assert "APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY" in feats
    assert "APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY" not in feats


def test_blocked_via_both_slots():
    log = [create_appt(100, 1, 10, 20, 1), create_appt(101, 1, 10, 20, 1, status=400)]
    feats = extract_features_from_replay(log)
    assert "APPOINTMENT_BLOCKED_VIA_BOTH_SLOTS" in feats
    assert "APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY" not in feats
    assert "APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY" not in feats


def test_blocked_via_inactive_employee_overrides_slot_state():
    # Employee 10 is inactive AND the slot happens to be free - INACTIVE must still fire, and
    # must fire INSTEAD OF the slot-only features (mirrors the SUT's own check order: INV-3
    # before INV-1/INV-2).
    log = [patch_employee(10, False), create_appt(101, 1, 10, 20, 1, status=400)]
    feats = extract_features_from_replay(log)
    assert "APPOINTMENT_BLOCKED_VIA_INACTIVE_EMPLOYEE" in feats
    assert "APPOINTMENT_BLOCKED_VIA_EMPLOYEE_SLOT_ONLY" not in feats
    assert "APPOINTMENT_BLOCKED_VIA_RESOURCE_SLOT_ONLY" not in feats


def test_delete_blocked_by_active_appointment_any_entity_type():
    for kind in ("customers", "employees", "resources"):
        feats = extract_features_from_replay([delete_entity(kind, 1, status=400)])
        assert "DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT" in feats


def test_delete_not_blocked_when_200():
    feats = extract_features_from_replay([delete_entity("customers", 1, status=200)])
    assert "DELETE_BLOCKED_BY_ACTIVE_APPOINTMENT" not in feats


# --- Suspicious features: multi-step interactions ---

def test_resource_shared_by_competing_employees():
    log = [create_appt(100, 1, 10, 20, 1), create_appt(101, 1, 11, 20, 2)]
    feats = extract_features_from_replay(log)
    assert "RESOURCE_SHARED_BY_COMPETING_EMPLOYEES" in feats


def test_resource_not_shared_single_employee():
    log = [create_appt(100, 1, 10, 20, 1), create_appt(101, 1, 10, 20, 2)]
    feats = extract_features_from_replay(log)
    assert "RESOURCE_SHARED_BY_COMPETING_EMPLOYEES" not in feats


def test_employee_double_booked_across_resources():
    log = [create_appt(100, 1, 10, 20, 1), create_appt(101, 1, 10, 21, 2)]
    feats = extract_features_from_replay(log)
    assert "EMPLOYEE_DOUBLE_BOOKED_ACROSS_RESOURCES" in feats


def test_reassignment_after_cancellation():
    log = [create_appt(100, 1, 10, 20, 1), cancel_appt(100), create_appt(101, 2, 10, 20, 1)]
    feats = extract_features_from_replay(log)
    assert "REASSIGNMENT_AFTER_CANCELLATION" in feats


def test_no_reassignment_without_cancel():
    log = [create_appt(100, 1, 10, 20, 1)]
    feats = extract_features_from_replay(log)
    assert "REASSIGNMENT_AFTER_CANCELLATION" not in feats


def test_double_cancel_attempted():
    log = [create_appt(100, 1, 10, 20, 1), cancel_appt(100), cancel_appt(100, status=400)]
    feats = extract_features_from_replay(log)
    assert "DOUBLE_CANCEL_ATTEMPTED" in feats


def test_single_cancel_does_not_trigger_double_cancel_feature():
    log = [create_appt(100, 1, 10, 20, 1), cancel_appt(100)]
    feats = extract_features_from_replay(log)
    assert "DOUBLE_CANCEL_ATTEMPTED" not in feats


def test_feature_name_lists_are_disjoint_and_complete():
    assert len(BASIC_FEATURES) == 5
    assert len(SUSPICIOUS_FEATURES) == 9
    assert set(BASIC_FEATURES).isdisjoint(set(SUSPICIOUS_FEATURES))


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_") and callable(fn)]
    passed, failed = 0, []
    for name, fn in tests:
        try:
            fn()
            passed += 1
        except AssertionError as e:
            failed.append((name, f"AssertionError: {e}"))
        except Exception as e:  # noqa: BLE001
            failed.append((name, f"{type(e).__name__}: {e}"))
    print(f"{passed}/{len(tests)} passed")
    for name, err in failed:
        print(f"FAIL {name}: {err}")
    sys.exit(1 if failed else 0)
