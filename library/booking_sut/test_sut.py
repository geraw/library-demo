"""
Direct (no-HTTP) unit/integration tests for booking_sut/sut.py's documented business invariants
(BUSINESS_INVARIANTS.md). Uses Flask's test_client, not live sockets - fast and self-contained.
Run: python library/booking_sut/test_sut.py
(No pytest available in this environment; uses a small built-in runner - plain asserts, same
test functions either tool would collect.)
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import sut  # noqa: E402


def client():
    c = sut.app.test_client()
    c.post("/reset")
    return c


def post(c, url, body):
    return c.post(url, data=json.dumps(body), content_type="application/json")


def mk_customer(c, name="Alice"):
    return post(c, "/customers", {"name": name}).get_json()["id"]


def mk_employee(c, name="Bob", active=True):
    return post(c, "/employees", {"name": name, "active": active}).get_json()["id"]


def mk_resource(c, name="Room 1"):
    return post(c, "/resources", {"name": name}).get_json()["id"]


def mk_appt(c, cust, emp, res, slot):
    return post(c, "/appointments", {"customerId": cust, "employeeId": emp, "resourceId": res, "slot": slot})


# --- INV-1: resource-slot exclusivity ---
def test_inv1_resource_slot_exclusivity_blocks_second_booking():
    c = client()
    cust = mk_customer(c)
    emp1, emp2 = mk_employee(c, "E1"), mk_employee(c, "E2")
    res = mk_resource(c)
    r1 = mk_appt(c, cust, emp1, res, 1)
    assert r1.status_code == 201
    r2 = mk_appt(c, cust, emp2, res, 1)
    assert r2.status_code == 400
    assert "Resource" in r2.get_json()["error"]


def test_inv1_different_slot_is_allowed():
    c = client()
    cust = mk_customer(c)
    emp1, emp2 = mk_employee(c, "E1"), mk_employee(c, "E2")
    res = mk_resource(c)
    assert mk_appt(c, cust, emp1, res, 1).status_code == 201
    assert mk_appt(c, cust, emp2, res, 2).status_code == 201


# --- INV-2: employee-slot exclusivity, independent of INV-1 ---
def test_inv2_employee_slot_exclusivity_blocks_second_booking():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res1, res2 = mk_resource(c, "R1"), mk_resource(c, "R2")
    assert mk_appt(c, cust, emp, res1, 1).status_code == 201
    r2 = mk_appt(c, cust, emp, res2, 1)
    assert r2.status_code == 400
    assert "Employee" in r2.get_json()["error"]


def test_inv1_and_inv2_can_both_block_simultaneously():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res = mk_resource(c)
    assert mk_appt(c, cust, emp, res, 1).status_code == 201
    # same employee AND same resource AND same slot -> both guards would fire; one 400 either way
    r2 = mk_appt(c, cust, emp, res, 1)
    assert r2.status_code == 400


# --- INV-3: employee active-status gating, no equivalent for resources ---
def test_inv3_inactive_employee_blocks_creation():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c, active=False)
    res = mk_resource(c)
    r = mk_appt(c, cust, emp, res, 1)
    assert r.status_code == 400
    assert "not active" in r.get_json()["error"]


def test_inv3_toggling_active_true_unblocks():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c, active=False)
    res = mk_resource(c)
    assert mk_appt(c, cust, emp, res, 1).status_code == 400
    patch = c.patch(f"/employees/{emp}", data=json.dumps({"active": True}), content_type="application/json")
    assert patch.status_code == 200
    assert mk_appt(c, cust, emp, res, 1).status_code == 201


def test_inv3_resources_have_no_active_flag_equivalent():
    # Deliberate asymmetry: resources have no 'active' field at all, and creation never checks one.
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res_resp = post(c, "/resources", {"name": "R"})
    assert "active" not in res_resp.get_json()
    assert mk_appt(c, cust, emp, res_resp.get_json()["id"], 1).status_code == 201


# --- INV-4: deletion guard, per entity type, active-only ---
def test_inv4_cannot_delete_customer_with_active_appointment():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res = mk_resource(c)
    mk_appt(c, cust, emp, res, 1)
    r = c.delete(f"/customers/{cust}")
    assert r.status_code == 400


def test_inv4_cannot_delete_employee_or_resource_with_active_appointment():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res = mk_resource(c)
    mk_appt(c, cust, emp, res, 1)
    assert c.delete(f"/employees/{emp}").status_code == 400
    assert c.delete(f"/resources/{res}").status_code == 400


def test_inv4_cross_entity_isolation_only_own_fk_checked():
    # An appointment referencing employee A/resource B must not block deleting an UNRELATED
    # employee C or resource D - each entity type's guard checks only its own foreign key.
    c = client()
    cust = mk_customer(c)
    emp_a = mk_employee(c, "A")
    emp_c = mk_employee(c, "C")
    res_b = mk_resource(c, "B")
    res_d = mk_resource(c, "D")
    mk_appt(c, cust, emp_a, res_b, 1)
    assert c.delete(f"/employees/{emp_c}").status_code == 200
    assert c.delete(f"/resources/{res_d}").status_code == 200


def test_inv4_cancelled_appointment_does_not_block_deletion():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res = mk_resource(c)
    appt_id = mk_appt(c, cust, emp, res, 1).get_json()["id"]
    c.post(f"/appointments/{appt_id}/cancel")
    assert c.delete(f"/customers/{cust}").status_code == 200
    assert c.delete(f"/employees/{emp}").status_code == 200
    assert c.delete(f"/resources/{res}").status_code == 200


# --- INV-5: cancellation validity (state-transition correctness) ---
def test_inv5_cancel_active_appointment_succeeds():
    c = client()
    cust, emp, res = mk_customer(c), mk_employee(c), mk_resource(c)
    appt_id = mk_appt(c, cust, emp, res, 1).get_json()["id"]
    r = c.post(f"/appointments/{appt_id}/cancel")
    assert r.status_code == 200
    assert r.get_json()["status"] == "cancelled"


def test_inv5_double_cancel_is_rejected():
    c = client()
    cust, emp, res = mk_customer(c), mk_employee(c), mk_resource(c)
    appt_id = mk_appt(c, cust, emp, res, 1).get_json()["id"]
    assert c.post(f"/appointments/{appt_id}/cancel").status_code == 200
    r2 = c.post(f"/appointments/{appt_id}/cancel")
    assert r2.status_code == 400
    assert "already cancelled" in r2.get_json()["error"]


def test_inv5_cancel_nonexistent_is_404():
    c = client()
    assert c.post("/appointments/999999/cancel").status_code == 404


# --- INV-6: reassignment after cancellation ---
def test_inv6_resource_slot_reusable_after_cancel():
    c = client()
    cust = mk_customer(c)
    emp1, emp2 = mk_employee(c, "E1"), mk_employee(c, "E2")
    res = mk_resource(c)
    appt_id = mk_appt(c, cust, emp1, res, 1).get_json()["id"]
    blocked = mk_appt(c, cust, emp2, res, 1)
    assert blocked.status_code == 400
    c.post(f"/appointments/{appt_id}/cancel")
    reassigned = mk_appt(c, cust, emp2, res, 1)
    assert reassigned.status_code == 201


def test_inv6_employee_slot_reusable_after_cancel():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res1, res2 = mk_resource(c, "R1"), mk_resource(c, "R2")
    appt_id = mk_appt(c, cust, emp, res1, 1).get_json()["id"]
    blocked = mk_appt(c, cust, emp, res2, 1)
    assert blocked.status_code == 400
    c.post(f"/appointments/{appt_id}/cancel")
    reassigned = mk_appt(c, cust, emp, res2, 1)
    assert reassigned.status_code == 201


# --- INV-7: basic CRUD baseline ---
def test_inv7_name_required_for_customer_employee_resource():
    c = client()
    assert post(c, "/customers", {}).status_code == 400
    assert post(c, "/employees", {}).status_code == 400
    assert post(c, "/resources", {}).status_code == 400


def test_inv7_delete_nonexistent_is_404():
    c = client()
    assert c.delete("/customers/999999").status_code == 404
    assert c.delete("/employees/999999").status_code == 404
    assert c.delete("/resources/999999").status_code == 404


def test_inv7_malformed_id_is_400_not_404():
    c = client()
    assert c.delete("/customers/abc").status_code == 400


def test_inv7_slot_out_of_range_is_400():
    c = client()
    cust, emp, res = mk_customer(c), mk_employee(c), mk_resource(c)
    r = mk_appt(c, cust, emp, res, sut.SLOT_COUNT + 1)
    assert r.status_code == 400


def test_inv7_reset_clears_all_state():
    c = client()
    mk_customer(c)
    mk_employee(c)
    mk_resource(c)
    r = c.post("/reset")
    assert r.get_json()["status"] == {"customers": 0, "employees": 0, "resources": 0, "appointments": 0}


def test_inv7_appointment_rejects_nonexistent_referenced_entities():
    c = client()
    cust, emp, res = mk_customer(c), mk_employee(c), mk_resource(c)
    assert mk_appt(c, 999999, emp, res, 1).status_code == 400
    assert mk_appt(c, cust, 999999, res, 1).status_code == 400
    assert mk_appt(c, cust, emp, 999999, 1).status_code == 400


def test_inv7_search_filters_by_query_params():
    c = client()
    cust = mk_customer(c)
    emp = mk_employee(c)
    res = mk_resource(c)
    mk_appt(c, cust, emp, res, 1)
    only_cust = c.get(f"/appointments?customerId={cust}").get_json()
    assert len(only_cust) == 1
    none_for_other = c.get(f"/appointments?customerId=999999").get_json()
    assert none_for_other == []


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
