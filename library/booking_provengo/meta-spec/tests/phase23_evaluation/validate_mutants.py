"""
Phase 23 Section 7 - targeted reference-vs-mutant smoke tests for each accepted mutant family.
Requires the reference SUT (port 23252) and all 6 mutant servers (23253-23258) running live.
Each test performs the MINIMAL valid operation sequence that should trigger the mutant's
specific divergence, verifies the reference's documented behavior, then verifies the mutant
violates it. Run: python validate_mutants.py
"""
import json
import urllib.request
import urllib.error
import sys

REFERENCE = "http://127.0.0.1:23252"
MUTANTS = {
    "M1_resource_slot_removed": "http://127.0.0.1:23353",
    "M2_employee_slot_removed": "http://127.0.0.1:23354",
    "M3_active_check_inverted": "http://127.0.0.1:23355",
    "M4_resource_delete_guard_wrong_fk": "http://127.0.0.1:23356",
    "M5_double_cancel_allowed": "http://127.0.0.1:23357",
    "M6_cancelled_still_blocks_slot": "http://127.0.0.1:23358",
}


def req(method, base, path, body=None):
    url = base + path
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def reset(base):
    req("POST", base, "/reset")


def setup_basic(base):
    reset(base)
    cust = req("POST", base, "/customers", {"name": "C"})[1]["id"]
    emp = req("POST", base, "/employees", {"name": "E", "active": True})[1]["id"]
    res = req("POST", base, "/resources", {"name": "R"})[1]["id"]
    return cust, emp, res


def check(label, condition):
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}")
    return condition


def validate_m1(base, is_reference):
    cust, emp1, res = setup_basic(base)
    emp2 = req("POST", base, "/employees", {"name": "E2", "active": True})[1]["id"]
    req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp1, "resourceId": res, "slot": 1})
    status, _ = req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp2, "resourceId": res, "slot": 1})
    expected = 400 if is_reference else 201
    return check(f"M1 second resource-slot booking -> {status} (expected {expected})", status == expected)


def validate_m2(base, is_reference):
    cust, emp, res1 = setup_basic(base)
    res2 = req("POST", base, "/resources", {"name": "R2"})[1]["id"]
    req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp, "resourceId": res1, "slot": 1})
    status, _ = req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp, "resourceId": res2, "slot": 1})
    expected = 400 if is_reference else 201
    return check(f"M2 second employee-slot booking -> {status} (expected {expected})", status == expected)


def validate_m3(base, is_reference):
    cust, emp, res = setup_basic(base)
    req("PATCH", base, f"/employees/{emp}", {"active": False})
    status, _ = req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp, "resourceId": res, "slot": 1})
    expected = 400 if is_reference else 201
    return check(f"M3 inactive-employee booking -> {status} (expected {expected})", status == expected)


def validate_m4(base, is_reference):
    cust, emp, res = setup_basic(base)
    req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp, "resourceId": res, "slot": 1})
    status, _ = req("DELETE", base, f"/resources/{res}")
    expected = 400 if is_reference else 200
    return check(f"M4 delete booked resource -> {status} (expected {expected})", status == expected)


def validate_m5(base, is_reference):
    cust, emp, res = setup_basic(base)
    appt = req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp, "resourceId": res, "slot": 1})[1]["id"]
    req("POST", base, f"/appointments/{appt}/cancel")
    status, _ = req("POST", base, f"/appointments/{appt}/cancel")
    expected = 400 if is_reference else 200
    return check(f"M5 double-cancel -> {status} (expected {expected})", status == expected)


def validate_m6(base, is_reference):
    cust, emp1, res = setup_basic(base)
    emp2 = req("POST", base, "/employees", {"name": "E2", "active": True})[1]["id"]
    appt = req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp1, "resourceId": res, "slot": 1})[1]["id"]
    req("POST", base, f"/appointments/{appt}/cancel")
    status, _ = req("POST", base, "/appointments", {"customerId": cust, "employeeId": emp2, "resourceId": res, "slot": 1})
    expected = 201 if is_reference else 400
    return check(f"M6 rebook same slot after cancel -> {status} (expected {expected})", status == expected)


VALIDATORS = {
    "M1_resource_slot_removed": validate_m1,
    "M2_employee_slot_removed": validate_m2,
    "M3_active_check_inverted": validate_m3,
    "M4_resource_delete_guard_wrong_fk": validate_m4,
    "M5_double_cancel_allowed": validate_m5,
    "M6_cancelled_still_blocks_slot": validate_m6,
}


def main():
    all_ok = True
    for name, validator in VALIDATORS.items():
        print(f"{name}:")
        ref_ok = validator(REFERENCE, True)
        mut_ok = validator(MUTANTS[name], False)
        # Repeat once more against the mutant to confirm determinism/repeatability.
        mut_ok_repeat = validator(MUTANTS[name], False)
        ok = ref_ok and mut_ok and mut_ok_repeat
        all_ok = all_ok and ok
        print(f"  -> {name}: {'VALID (reference passes, mutant violates, repeatable)' if ok else 'INVALID'}\n")
    print("ALL MUTANTS VALID" if all_ok else "SOME MUTANTS FAILED VALIDATION")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
