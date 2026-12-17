//@provengo summon ctrl
//////////////////////////////////////////////////////////////////////////
// Story layer for the booking model (Phase 23). Mirrors library-demo's lib_stories.js: describes
// which operations to attempt under which domain states, using the DAL's query API and the
// interface layer's action functions.
//////////////////////////////////////////////////////////////////////////

const NUMBER_OF_CUSTOMERS = 3;
const NUMBER_OF_EMPLOYEES = 3;
const NUMBER_OF_RESOURCES = 3;
const SLOT_COUNT = 4;

const RANDOM = new java.util.Random();
const nextCustomerId = new java.util.concurrent.atomic.AtomicInteger(1);
const nextEmployeeId = new java.util.concurrent.atomic.AtomicInteger(1);
const nextResourceId = new java.util.concurrent.atomic.AtomicInteger(1);
const nextAppointmentId = new java.util.concurrent.atomic.AtomicInteger(1);

function randomInt() { return RANDOM.nextInt(999999); }
function generateCustomerId() { return nextCustomerId.getAndIncrement(); }
function generateEmployeeId() { return nextEmployeeId.getAndIncrement(); }
function generateResourceId() { return nextResourceId.getAndIncrement(); }
function generateAppointmentId() { return nextAppointmentId.getAndIncrement(); }
function generateCustomerName() { return "Customer " + randomInt(); }
function generateEmployeeName() { return "Employee " + randomInt(); }
function generateResourceName() { return "Resource " + randomInt(); }

/////////////////////////////////////////////////////////////////////////
// Bthreads that create the fixed population of customers/employees/resources.
/////////////////////////////////////////////////////////////////////////

bthread("createRandomCustomers", function () {
  for (let i = 0; i < NUMBER_OF_CUSTOMERS; i++) createCustomer(generateCustomerId(), generateCustomerName());
});

bthread("createRandomEmployees", function () {
  for (let i = 0; i < NUMBER_OF_EMPLOYEES; i++) createEmployee(generateEmployeeId(), generateEmployeeName());
});

bthread("createRandomResources", function () {
  for (let i = 0; i < NUMBER_OF_RESOURCES; i++) createResource(generateResourceId(), generateResourceName());
});

/////////////////////////////////////////////////////////////////////////
// Appointment creation/cancellation, driven by BookingSlot eligibility (INV-1/INV-2/INV-3).
/////////////////////////////////////////////////////////////////////////

// Spawned per (customer, employee, resource, slot) combo - not per (employee, resource, slot) -
// so COBP's own end-on-query-exit guarantee covers a concurrent deletion of ANY of the three
// referenced entities, not just the employee/resource pair. See dal.booking.js:bookingId's
// comment for the race this fixed.
ctx.bthread("createAppointment", "Booking.CanCreateAppointment", function (b) {
  createAppointment(generateAppointmentId(), b.custid, b.empid, b.resid, b.slot);
});

ctx.bthread("verifyCannotCreateAppointment", "Booking.CannotCreateAppointment", function (b) {
  tryToCreateAppointmentAndExpectError(b.custid, b.empid, b.resid, b.slot, 400);
});

// Cancels every active appointment exactly once (one-shot per appointment, same pattern as
// library-demo's deleteUser/deleteBook - see its own documented "eager deletion" trade-off,
// reproduced here deliberately rather than engineering an unverified probabilistic variant).
ctx.bthread("cancelAppointment", "Appointment.All", function (appt) {
  cancelAppointment(appt.apptid);
});

// Verifies INV-5 (cancellation validity) via a PLAIN bthread listening on the
// AnyAppointmentCancelled EventSet, not a second statement inside the ctx.bthread above. An
// earlier draft called cancelAppointment(id); cancelAppointment(id, 400); as two statements in
// the SAME ctx.bthread callback - that silently never ran the second call: COBP ends a
// ctx.bthread "at the very event that removes its entity from the query it was spawned for"
// (see library-demo's lib_stories.js header comment), and the first cancel's own effect removes
// this appointment from 'Appointment.All', killing the bthread mid-function before its second
// statement executed. Confirmed empirically, not assumed: a live reachability run against the
// real diagnostic pool showed DOUBLE_CANCEL_ATTEMPTED at 0/15 before this fix. Mirrors
// library-demo's own verifyHoldDeletion/verifyBookDeletion idiom (bthread + on(EventSet, ...)),
// which is immune to this because it is not itself spawned against the query the effect removes
// the entity from.
bthread("verifyDoubleCancelRejected", function () {
  on(AnyAppointmentCancelled, function (e) {
    let id = extractEventData(e).id;
    cancelAppointment(id, 400);
  });
});

/////////////////////////////////////////////////////////////////////////
// Employee active-flag toggling (INV-3).
/////////////////////////////////////////////////////////////////////////

ctx.bthread("deactivateEmployee", "Employee.CurrentlyActive", function (emp) {
  setEmployeeActive(emp.empid, false);
});

ctx.bthread("reactivateEmployee", "Employee.CurrentlyInactive", function (emp) {
  setEmployeeActive(emp.empid, true);
});

/////////////////////////////////////////////////////////////////////////
// Deletion, guarded by INV-4 (per-entity-type, active-appointments-only).
/////////////////////////////////////////////////////////////////////////

ctx.bthread("deleteCustomer", "Customer.CanDelete", function (c) { deleteCustomer(c.custid); });
ctx.bthread("deleteEmployee", "Employee.CanDelete", function (e) { deleteEmployee(e.empid); });
ctx.bthread("deleteResource", "Resource.CanDelete", function (r) { deleteResource(r.resid); });

ctx.bthread("verifyCannotDeleteCustomer", "Customer.CannotDelete", function (c) { deleteCustomer(c.custid, 400); });
ctx.bthread("verifyCannotDeleteEmployee", "Employee.CannotDelete", function (e) { deleteEmployee(e.empid, 400); });
ctx.bthread("verifyCannotDeleteResource", "Resource.CannotDelete", function (r) { deleteResource(r.resid, 400); });
