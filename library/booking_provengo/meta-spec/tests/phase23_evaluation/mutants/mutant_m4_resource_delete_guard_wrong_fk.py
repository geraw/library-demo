"""
Booking Management System REST API (Phase 23 — second, independent CRUD evaluation system)

Entities: customers, employees, resources, appointments. See BUSINESS_INVARIANTS.md for the
full invariant specification this file implements (INV-1 through INV-7), written before this
file. Isolated from library/sut/sut.py: separate process, separate port, no shared state or
imports.

Routes:
- /customers   - Customer management
- /employees   - Employee management (has a toggleable `active` flag)
- /resources   - Resource management
- /appointments - Appointment creation/cancellation/listing
"""

import random
import re
from typing import Any, Dict, List, Optional, Tuple

from flask import Flask, Response, jsonify, request

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

SLOT_COUNT = 4

# In-memory storage
customers: List[Dict[str, Any]] = []
employees: List[Dict[str, Any]] = []
resources: List[Dict[str, Any]] = []
appointments: List[Dict[str, Any]] = []


def parse_positive_int(value: Any, field_name: str) -> Tuple[bool, Optional[int], Optional[str]]:
    if isinstance(value, bool):
        return False, None, f"{field_name} must be a positive integer"
    if isinstance(value, int):
        numeric = value
    elif isinstance(value, str):
        value = value.strip()
        if value == "" or not re.fullmatch(r"\d+", value):
            return False, None, f"{field_name} must be a positive integer"
        numeric = int(value)
    else:
        return False, None, f"{field_name} must be a positive integer"
    if numeric <= 0:
        return False, None, f"{field_name} must be a positive integer"
    return True, numeric, None


def parse_slot(value: Any) -> Tuple[bool, Optional[int], Optional[str]]:
    ok, numeric, err = parse_positive_int(value, "slot")
    if not ok:
        return False, None, err
    if numeric > SLOT_COUNT:
        return False, None, f"slot must be between 1 and {SLOT_COUNT}"
    return True, numeric, None


_ID_MIN = 100000
_ID_MAX = 999999
_issued_ids: Dict[str, set] = {"customers": set(), "employees": set(), "resources": set(), "appointments": set()}


def generate_unique_id(id_kind: str) -> int:
    issued = _issued_ids[id_kind]
    while True:
        candidate = random.randint(_ID_MIN, _ID_MAX)
        if candidate not in issued:
            issued.add(candidate)
            return candidate


def _reset_id_pool(id_kind: str, seeded_ids: set) -> None:
    _issued_ids[id_kind] = set(seeded_ids)


def get_json_object() -> Tuple[Optional[Dict[str, Any]], Optional[Response]]:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, (jsonify({"error": "request body must be a JSON object"}), 400)
    return payload, None


def _active_appointments() -> List[Dict[str, Any]]:
    """INV-6: every exclusivity/guard check in this file must read appointments through this
    helper, never the raw `appointments` list, so a cancelled appointment never blocks anything."""
    return [a for a in appointments if a.get("status") == "active"]


# --- Database Management ---
@app.route("/reset", methods=["POST"])
def reset_database() -> Tuple[Response, int]:
    global customers, employees, resources, appointments

    customers = []
    employees = []
    resources = []
    appointments = []

    if request.is_json:
        data = request.get_json(silent=True) or {}
        if isinstance(data, dict):
            if "customers" in data:
                customers.extend(data["customers"])
            if "employees" in data:
                employees.extend(data["employees"])
            if "resources" in data:
                resources.extend(data["resources"])
            if "appointments" in data:
                appointments.extend(data["appointments"])

    _reset_id_pool("customers", {c["id"] for c in customers})
    _reset_id_pool("employees", {e["id"] for e in employees})
    _reset_id_pool("resources", {r["id"] for r in resources})
    _reset_id_pool("appointments", {a["id"] for a in appointments})

    return (
        jsonify(
            {
                "message": "Database reset",
                "status": {
                    "customers": len(customers),
                    "employees": len(employees),
                    "resources": len(resources),
                    "appointments": len(appointments),
                },
            }
        ),
        200,
    )


# --- Customer management ---
@app.route("/customers", methods=["POST"])
def add_customer() -> Tuple[Response, int]:
    payload, error = get_json_object()
    if error is not None:
        return error
    name = payload.get("name")
    if not isinstance(name, str) or name == "":
        return jsonify({"error": "name must be a non-empty string"}), 400
    customer = {"id": generate_unique_id("customers"), "name": name}
    customers.append(customer)
    logger.info(f"Added customer: {customer}")
    return jsonify(customer), 201


@app.route("/customers/<customer_id>", methods=["DELETE"])
def delete_customer(customer_id: str) -> Tuple[Response, int]:
    global customers
    ok, parsed_id, err = parse_positive_int(customer_id, "customerId")
    if not ok:
        return jsonify({"error": err}), 400

    if any(a.get("customerId") == parsed_id for a in _active_appointments()):
        return jsonify({"error": "Cannot delete customer with active appointments"}), 400

    customer = next((c for c in customers if c.get("id") == parsed_id), None)
    if customer is None:
        return jsonify({"error": "Customer not found"}), 404

    customers = [c for c in customers if c.get("id") != parsed_id]
    logger.info(f"Deleted customer: {parsed_id}")
    return jsonify({"message": "Customer deleted"}), 200


@app.route("/customers", methods=["GET"])
def search_customers() -> Response:
    query = request.args.get("q", "").lower()
    results = [c for c in customers if query in str(c).lower()] if query else customers
    return jsonify(results)


# --- Employee management ---
@app.route("/employees", methods=["POST"])
def add_employee() -> Tuple[Response, int]:
    payload, error = get_json_object()
    if error is not None:
        return error
    name = payload.get("name")
    if not isinstance(name, str) or name == "":
        return jsonify({"error": "name must be a non-empty string"}), 400
    active = payload.get("active", True)
    if not isinstance(active, bool):
        return jsonify({"error": "active must be a boolean"}), 400
    employee = {"id": generate_unique_id("employees"), "name": name, "active": active}
    employees.append(employee)
    logger.info(f"Added employee: {employee}")
    return jsonify(employee), 201


@app.route("/employees/<employee_id>", methods=["PATCH"])
def update_employee_active(employee_id: str) -> Tuple[Response, int]:
    ok, parsed_id, err = parse_positive_int(employee_id, "employeeId")
    if not ok:
        return jsonify({"error": err}), 400
    payload, error = get_json_object()
    if error is not None:
        return error
    if "active" not in payload or not isinstance(payload["active"], bool):
        return jsonify({"error": "active (boolean) is required"}), 400

    employee = next((e for e in employees if e.get("id") == parsed_id), None)
    if employee is None:
        return jsonify({"error": "Employee not found"}), 404

    employee["active"] = payload["active"]
    logger.info(f"Updated employee {parsed_id} active={employee['active']}")
    return jsonify(employee), 200


@app.route("/employees/<employee_id>", methods=["DELETE"])
def delete_employee(employee_id: str) -> Tuple[Response, int]:
    global employees
    ok, parsed_id, err = parse_positive_int(employee_id, "employeeId")
    if not ok:
        return jsonify({"error": err}), 400

    if any(a.get("employeeId") == parsed_id for a in _active_appointments()):
        return jsonify({"error": "Cannot delete employee with active appointments"}), 400

    employee = next((e for e in employees if e.get("id") == parsed_id), None)
    if employee is None:
        return jsonify({"error": "Employee not found"}), 404

    employees = [e for e in employees if e.get("id") != parsed_id]
    logger.info(f"Deleted employee: {parsed_id}")
    return jsonify({"message": "Employee deleted"}), 200


@app.route("/employees", methods=["GET"])
def search_employees() -> Response:
    query = request.args.get("q", "").lower()
    results = [e for e in employees if query in str(e).lower()] if query else employees
    return jsonify(results)


# --- Resource management ---
@app.route("/resources", methods=["POST"])
def add_resource() -> Tuple[Response, int]:
    payload, error = get_json_object()
    if error is not None:
        return error
    name = payload.get("name")
    if not isinstance(name, str) or name == "":
        return jsonify({"error": "name must be a non-empty string"}), 400
    resource = {"id": generate_unique_id("resources"), "name": name}
    resources.append(resource)
    logger.info(f"Added resource: {resource}")
    return jsonify(resource), 201


@app.route("/resources/<resource_id>", methods=["DELETE"])
def delete_resource(resource_id: str) -> Tuple[Response, int]:
    global resources
    ok, parsed_id, err = parse_positive_int(resource_id, "resourceId")
    if not ok:
        return jsonify({"error": err}), 400

    # MUTANT M4: wrong foreign key checked (customerId instead of resourceId) - a copy-paste
    # referential-integrity defect. A resource with active appointments can now be deleted
    # (unless, coincidentally, its id also happens to match some customer's id).
    if any(a.get("customerId") == parsed_id for a in _active_appointments()):
        return jsonify({"error": "Cannot delete resource with active appointments"}), 400

    resource = next((r for r in resources if r.get("id") == parsed_id), None)
    if resource is None:
        return jsonify({"error": "Resource not found"}), 404

    resources = [r for r in resources if r.get("id") != parsed_id]
    logger.info(f"Deleted resource: {parsed_id}")
    return jsonify({"message": "Resource deleted"}), 200


@app.route("/resources", methods=["GET"])
def search_resources() -> Response:
    query = request.args.get("q", "").lower()
    results = [r for r in resources if query in str(r).lower()] if query else resources
    return jsonify(results)


# --- Appointment management ---
@app.route("/appointments", methods=["POST"])
def add_appointment() -> Tuple[Response, int]:
    payload, error = get_json_object()
    if error is not None:
        return error

    cust_ok, customer_id, cust_err = parse_positive_int(payload.get("customerId"), "customerId")
    if not cust_ok:
        return jsonify({"error": cust_err}), 400
    emp_ok, employee_id, emp_err = parse_positive_int(payload.get("employeeId"), "employeeId")
    if not emp_ok:
        return jsonify({"error": emp_err}), 400
    res_ok, resource_id, res_err = parse_positive_int(payload.get("resourceId"), "resourceId")
    if not res_ok:
        return jsonify({"error": res_err}), 400
    slot_ok, slot, slot_err = parse_slot(payload.get("slot"))
    if not slot_ok:
        return jsonify({"error": slot_err}), 400

    if not any(c.get("id") == customer_id for c in customers):
        return jsonify({"error": f"Customer {customer_id} does not exist"}), 400
    employee = next((e for e in employees if e.get("id") == employee_id), None)
    if employee is None:
        return jsonify({"error": f"Employee {employee_id} does not exist"}), 400
    if not any(r.get("id") == resource_id for r in resources):
        return jsonify({"error": f"Resource {resource_id} does not exist"}), 400

    # INV-3: employee active-status gating. Deliberately no equivalent check exists for resources.
    if not employee.get("active", False):
        return jsonify({"error": f"Employee {employee_id} is not active"}), 400

    active = _active_appointments()
    # INV-2: employee-slot exclusivity (checked independently of INV-1).
    if any(a.get("employeeId") == employee_id and a.get("slot") == slot for a in active):
        return jsonify({"error": f"Employee {employee_id} already booked for slot {slot}"}), 400
    # INV-1: resource-slot exclusivity.
    if any(a.get("resourceId") == resource_id and a.get("slot") == slot for a in active):
        return jsonify({"error": f"Resource {resource_id} already booked for slot {slot}"}), 400

    appointment = {
        "id": generate_unique_id("appointments"),
        "customerId": customer_id,
        "employeeId": employee_id,
        "resourceId": resource_id,
        "slot": slot,
        "status": "active",
    }
    appointments.append(appointment)
    logger.info(f"Added appointment: {appointment}")
    return jsonify(appointment), 201


@app.route("/appointments/<appointment_id>/cancel", methods=["POST"])
def cancel_appointment(appointment_id: str) -> Tuple[Response, int]:
    ok, parsed_id, err = parse_positive_int(appointment_id, "appointmentId")
    if not ok:
        return jsonify({"error": err}), 400

    appointment = next((a for a in appointments if a.get("id") == parsed_id), None)
    if appointment is None:
        return jsonify({"error": "Appointment not found"}), 404

    # INV-5: cancellation validity - an already-cancelled appointment cannot be cancelled again.
    if appointment.get("status") == "cancelled":
        return jsonify({"error": "Appointment is already cancelled"}), 400

    appointment["status"] = "cancelled"
    logger.info(f"Cancelled appointment: {parsed_id}")
    return jsonify(appointment), 200


@app.route("/appointments/<appointment_id>", methods=["GET"])
def get_appointment(appointment_id: str) -> Tuple[Response, int]:
    ok, parsed_id, err = parse_positive_int(appointment_id, "appointmentId")
    if not ok:
        return jsonify({"error": err}), 400
    appointment = next((a for a in appointments if a.get("id") == parsed_id), None)
    if appointment is None:
        return jsonify({"error": "Appointment not found"}), 404
    return jsonify(appointment), 200


@app.route("/appointments", methods=["GET"])
def search_appointments() -> Response:
    def _opt_int(name: str) -> Tuple[bool, Optional[int], Optional[Tuple[Response, int]]]:
        raw = request.args.get(name)
        if raw is None:
            return True, None, None
        ok, value, err = parse_positive_int(raw, name)
        if not ok:
            return False, None, (jsonify({"error": err}), 400)
        return True, value, None

    ok, customer_id, early = _opt_int("customerId")
    if not ok:
        return early
    ok, employee_id, early = _opt_int("employeeId")
    if not ok:
        return early
    ok, resource_id, early = _opt_int("resourceId")
    if not ok:
        return early
    status = request.args.get("status")
    if status is not None and status not in ("active", "cancelled"):
        return jsonify({"error": "status must be 'active' or 'cancelled'"}), 400

    results = appointments
    if customer_id is not None:
        results = [a for a in results if a.get("customerId") == customer_id]
    if employee_id is not None:
        results = [a for a in results if a.get("employeeId") == employee_id]
    if resource_id is not None:
        results = [a for a in results if a.get("resourceId") == resource_id]
    if status is not None:
        results = [a for a in results if a.get("status") == status]
    return jsonify(results)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=23356, debug=False)
