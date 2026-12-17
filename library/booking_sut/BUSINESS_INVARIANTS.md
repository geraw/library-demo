# Booking SUT — Business Invariant Specification (Phase 23, Section 3)

Written BEFORE `sut.py` was implemented, per Phase 23's requirement. Domain: appointment and
resource booking (customers, employees, resources, appointments). Chosen over alternatives
(inventory/warehouse, ticketing) because it offers two *independently* varying exclusivity
dimensions (resource-slot, employee-slot) plus a genuine state transition (cancel) that
library-demo's loan/hold model never had (library-demo only ever created/deleted; it had no
status transitions at all). See `PHASE23_REPORT.md` Section A for the full domain-choice
justification.

Entities: `Customer{id,name}`, `Employee{id,name,active:bool}`, `Resource{id,name}`,
`Appointment{id,customerId,employeeId,resourceId,slot,status:'active'|'cancelled'}`.
`slot` is a small fixed-domain integer in `1..SLOT_COUNT` (SLOT_COUNT=4), mirroring
library-demo's fixed small-population convention (`NUMBER_OF_USERS=4` etc.) so later
exhaustive-ensemble analysis stays tractable.

## INV-1 — Resource-slot exclusivity
**Meaning:** a resource can be double-booked by at most one *active* appointment per slot.
**Entities:** Resource, Appointment. **Precondition for create:** no existing appointment with
the same `resourceId` and `slot` has `status == 'active'`. **Valid op:** create an appointment
on a free resource+slot. **Invalid op:** create on a busy resource+slot → `400`. **Transition:**
cancelling the occupying appointment frees the resource+slot (see INV-6). **Independent
testability:** group all active appointments by `(resourceId, slot)`; any group with size > 1
is a direct invariant violation, checkable without re-deriving business logic.

## INV-2 — Employee-slot exclusivity
Same shape as INV-1, but keyed on `(employeeId, slot)`. Deliberately a **separate, independently
checked** guard in the SUT (not derived from INV-1), so an appointment can be blocked by the
resource dimension only, the employee dimension only, or both simultaneously — mirroring
library-demo's `LOAN_BLOCKED_VIA_*` three-way split, but over a slot axis instead of a loan cap.

## INV-3 — Employee active-status gating (deliberate asymmetry)
**Meaning:** an appointment may only be created for an employee whose `active` flag is `true`.
**Entities:** Employee. Resources have **no** equivalent active/inactive flag check anywhere in
appointment creation — this asymmetry is intentional and mirrors library-demo's loan-capped /
hold-uncapped asymmetry, but via a different mechanism (a toggleable status flag, not a
relationship cap). `PATCH /employees/<id>` is the only way to flip `active`.

## INV-4 — Deletion guard (three entity types, one disjunct each)
**Meaning:** a Customer, Employee, or Resource cannot be deleted while referenced by any
*active* appointment. Each entity type's guard checks only its own foreign key
(`customerId`/`employeeId`/`resourceId` respectively) — a single-disjunct guard per type, unlike
library-demo's two-disjunct (loan-OR-hold) delete guard. **Accepted design characteristic, not a
bug:** a *cancelled* appointment's foreign keys may reference an already-deleted entity (referential
drift is permitted for inert historical records) — this is the deliberate consequence of INV-4
checking only `status == 'active'`, documented here so Phase 23's mutation taxonomy does not
mistake it for an undiscovered defect.

## INV-5 — Cancellation validity (state-transition correctness)
**Meaning:** only an appointment with `status == 'active'` can be cancelled;
`POST /appointments/<id>/cancel` on an already-`cancelled` appointment is a `400`, not a silent
no-op. This is the first genuine state-transition invariant in either SUT in this research
program — library-demo had no status field or transition at all.

## INV-6 — Reassignment after cancellation
**Meaning:** once an appointment is cancelled, its `(resourceId, slot)` and `(employeeId, slot)`
immediately become eligible for a *new* appointment — i.e., INV-1/INV-2's exclusivity checks must
count only `status == 'active'` appointments, never cancelled ones. This is the "cancellation
followed by resource reassignment" interaction the Phase 23 task names explicitly as a candidate
suspicious scenario; it is a cross-cutting correctness requirement on INV-1/INV-2's own query, not
a separate guard.

## INV-7 — Basic CRUD baseline
Ordinary create/read/delete validation: non-empty `name` required for Customer/Employee/Resource;
positive-integer id validation on every path/body id; `404` for operations on a nonexistent
entity id; server-generated ids (random, never reused, same convention as library-demo's
`sut.py:55-72`). These are the invariants the **Basic** feature set (Phase 23 Section 6/9) is
drawn from.

## Independent-testability summary
Every invariant above is checkable by directly inspecting the entity lists the reference SUT
already exposes via `GET` (no private state needed): INV-1/INV-2 by grouping active appointments;
INV-3 by comparing an appointment's `employeeId` against that employee's `active` flag at creation
time; INV-4 by checking for any active appointment referencing a to-be-deleted id; INV-5/INV-6 by
tracking status transitions over the appointment's own lifetime. This is exactly what
`booking_verifier.py` (Section 7) reconstructs independently of the SUT's own internal checks.
