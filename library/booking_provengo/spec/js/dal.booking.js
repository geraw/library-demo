//////////////////////////////////////////////////////////////////////////
// Data access layer for the booking Context model. Mirrors library-demo's dal.js layering: owns
// entities, queries, and effects; knows nothing about REST paths or status codes.
//
// Entity design note: unlike library-demo (which never mutates a field after insert - users,
// books, loans, holds have no mutable attributes), this domain has two attributes that change
// over an entity's lifetime: an employee's active flag and an appointment's active/cancelled
// status. Rather than mutating fields in place, both are modeled by entity PRESENCE, matching
// COBP's query-driven re-evaluation style: an "inactive-flag" entity exists iff that employee is
// currently inactive (inserted/removed by the active toggle); an "appointment" entity exists iff
// it is currently active (removed - not status-flipped - on cancellation, so cancelled
// appointments simply disappear from every query that matters for INV-1/INV-2/INV-4/INV-6).
//////////////////////////////////////////////////////////////////////////

function customerId(id) { return "customer:" + id; }
function employeeId(id) { return "employee:" + id; }
function resourceId(id) { return "resource:" + id; }
function inactiveFlagId(empId) { return "inactive:" + empId; }
// Booking combo entity keys on ALL THREE referenced entities (customer, employee, resource) plus
// slot - not just employee+resource - specifically so COBP's own "a ctx.bthread ends at the very
// event that removes its entity from the query it was spawned for" guarantee (see
// library-demo's lib_stories.js header comment) also protects against the *customer* being
// deleted between this combo matching CanCreateAppointment and the resulting request actually
// being sent. An earlier draft keyed only on (employeeId, resourceId, slot) and picked a random
// customer inside the ctx.bthread callback as an independent side-query; that let a concurrent
// customer deletion race the still-in-flight appointment-create request (observed directly: a
// live `provengo run` produced "Create appointment ... 400 expected 201" because the chosen
// customer had already been deleted by the time the request fired). Folding customer into the
// combo key removes the race the same way library-demo's own UserBook combo already does for
// user/book.
function bookingId(custId, empId, resId, slot) { return "booking:" + custId + ":" + empId + ":" + resId + ":" + slot; }
function appointmentId(id) { return "appointment:" + id; }

function sameId(left, right) { return String(left) === String(right); }

function entityExists(queryName, id) {
  return ctx.runQuery(queryName).some(function (e) { return sameId(e.id, id); });
}

function removeWhere(queryName, predicate) {
  for (let e of ctx.runQuery(queryName)) {
    if (!predicate || predicate(e)) ctx.removeEntity(e.id);
  }
}

function isEmployeeInactive(empId) {
  return ctx.runQuery('Employee.InactiveFlags').some(function (f) { return sameId(f.empid, empId); });
}

function hasActiveAppointmentForCustomer(custId) {
  return ctx.runQuery('Appointment.All').some(function (a) { return sameId(a.custid, custId); });
}

function hasActiveAppointmentForEmployee(empId) {
  return ctx.runQuery('Appointment.All').some(function (a) { return sameId(a.empid, empId); });
}

function hasActiveAppointmentForResource(resId) {
  return ctx.runQuery('Appointment.All').some(function (a) { return sameId(a.resid, resId); });
}

function hasActiveAppointmentForEmployeeSlot(empId, slot) {
  return ctx.runQuery('Appointment.All').some(function (a) { return sameId(a.empid, empId) && sameId(a.slot, slot); });
}

function hasActiveAppointmentForResourceSlot(resId, slot) {
  return ctx.runQuery('Appointment.All').some(function (a) { return sameId(a.resid, resId) && sameId(a.slot, slot); });
}

//////////////////////////////////////////////////////////////////////////
// Entity creation/removal (effects).
//////////////////////////////////////////////////////////////////////////

function createCustomerEntity(data) {
  if (entityExists('Customer.All', customerId(data.id))) return;
  ctx.insertEntity(ctx.Entity(customerId(data.id), 'customer', { custid: data.id, name: data.name }));

  let employees = ctx.runQuery('Employee.All');
  let resources = ctx.runQuery('Resource.All');
  for (let e of employees) for (let r of resources) for (let slot = 1; slot <= SLOT_COUNT; slot++) createBookingEntity(data.id, e.empid, r.resid, slot);
}

function deleteCustomerEntity(data) {
  if (!entityExists('Customer.All', customerId(data.id))) return;
  ctx.removeEntity(customerId(data.id));
  removeWhere('Booking.All', function (e) { return sameId(e.custid, data.id); });
}

function createEmployeeEntity(data) {
  if (entityExists('Employee.All', employeeId(data.id))) return;
  ctx.insertEntity(ctx.Entity(employeeId(data.id), 'employee', { empid: data.id, name: data.name }));

  let customers = ctx.runQuery('Customer.All');
  let resources = ctx.runQuery('Resource.All');
  for (let c of customers) for (let r of resources) for (let slot = 1; slot <= SLOT_COUNT; slot++) createBookingEntity(c.custid, data.id, r.resid, slot);
}

function deleteEmployeeEntity(data) {
  if (!entityExists('Employee.All', employeeId(data.id))) return;
  ctx.removeEntity(employeeId(data.id));
  removeWhere('Booking.All', function (e) { return sameId(e.empid, data.id); });
  removeWhere('Employee.InactiveFlags', function (e) { return sameId(e.empid, data.id); });
}

function createResourceEntity(data) {
  if (entityExists('Resource.All', resourceId(data.id))) return;
  ctx.insertEntity(ctx.Entity(resourceId(data.id), 'resource', { resid: data.id, name: data.name }));

  let customers = ctx.runQuery('Customer.All');
  let employees = ctx.runQuery('Employee.All');
  for (let c of customers) for (let e of employees) for (let slot = 1; slot <= SLOT_COUNT; slot++) createBookingEntity(c.custid, e.empid, data.id, slot);
}

function deleteResourceEntity(data) {
  if (!entityExists('Resource.All', resourceId(data.id))) return;
  ctx.removeEntity(resourceId(data.id));
  removeWhere('Booking.All', function (e) { return sameId(e.resid, data.id); });
}

function createBookingEntity(custId, empId, resId, slot) {
  let id = bookingId(custId, empId, resId, slot);
  if (entityExists('Booking.All', id)) return;
  ctx.insertEntity(ctx.Entity(id, 'booking', { custid: custId, empid: empId, resid: resId, slot: slot }));
}

function setEmployeeActiveEntity(data) {
  let id = inactiveFlagId(data.id);
  if (data.active === true) {
    if (entityExists('Employee.InactiveFlags', id)) ctx.removeEntity(id);
  } else if (data.active === false) {
    if (!entityExists('Employee.InactiveFlags', id)) {
      ctx.insertEntity(ctx.Entity(id, 'inactive-flag', { empid: data.id }));
    }
  }
}

function createAppointmentEntity(data) {
  if (entityExists('Appointment.All', appointmentId(data.id))) return;
  ctx.insertEntity(ctx.Entity(appointmentId(data.id), 'appointment', {
    apptid: data.id, custid: data.customerId, empid: data.employeeId, resid: data.resourceId, slot: data.slot
  }));
}

function cancelAppointmentEntity(data) {
  if (!entityExists('Appointment.All', appointmentId(data.id))) return;
  ctx.removeEntity(appointmentId(data.id));
}

//////////////////////////////////////////////////////////////////////////
// Effect dispatch - the only place in the DAL that mentions transport event names, mirroring
// library-demo's dal.js:handleInterfaceEffect.
//////////////////////////////////////////////////////////////////////////

ctx.registerEffect("POST", function (data) {
  var event = bp.Event("POST", data);
  handleInterfaceEffect(event, extractEventData(event));
});

ctx.registerEffect("DELETE", function (data) {
  var event = bp.Event("DELETE", data);
  handleInterfaceEffect(event, extractEventData(event));
});

ctx.registerEffect("PATCH", function (data) {
  var event = bp.Event("PATCH", data);
  handleInterfaceEffect(event, extractEventData(event));
});

function handleInterfaceEffect(event, eventData) {
  if (AnyCustomerAdded.contains(event)) createCustomerEntity(eventData);
  if (AnyEmployeeAdded.contains(event)) createEmployeeEntity(eventData);
  if (AnyResourceAdded.contains(event)) createResourceEntity(eventData);
  // Cancellation is also a POST, to a different path - AnyAppointmentAdded/AnyAppointmentCancelled
  // are mutually exclusive by construction (see their EventSet predicates in interfaces.booking.js).
  if (AnyAppointmentAdded.contains(event)) createAppointmentEntity(eventData);
  if (AnyAppointmentCancelled.contains(event)) cancelAppointmentEntity(eventData);
  if (AnyEmployeeActiveToggled.contains(event)) setEmployeeActiveEntity(eventData);

  if (AnyCustomerDeleted.contains(event)) deleteCustomerEntity(eventData);
  if (AnyEmployeeDeleted.contains(event)) deleteEmployeeEntity(eventData);
  if (AnyResourceDeleted.contains(event)) deleteResourceEntity(eventData);
}

//////////////////////////////////////////////////////////////////////////
// Query API exposed to stories.
//////////////////////////////////////////////////////////////////////////

ctx.registerQuery('Customer.All', function (e) { return e.type === 'customer'; });
ctx.registerQuery('Customer.CanDelete', function (e) { return e.type === 'customer' && !hasActiveAppointmentForCustomer(e.custid); });
ctx.registerQuery('Customer.CannotDelete', function (e) { return e.type === 'customer' && hasActiveAppointmentForCustomer(e.custid); });

ctx.registerQuery('Employee.All', function (e) { return e.type === 'employee'; });
ctx.registerQuery('Employee.CanDelete', function (e) { return e.type === 'employee' && !hasActiveAppointmentForEmployee(e.empid); });
ctx.registerQuery('Employee.CannotDelete', function (e) { return e.type === 'employee' && hasActiveAppointmentForEmployee(e.empid); });
ctx.registerQuery('Employee.InactiveFlags', function (e) { return e.type === 'inactive-flag'; });
ctx.registerQuery('Employee.CurrentlyActive', function (e) { return e.type === 'employee' && !isEmployeeInactive(e.empid); });
ctx.registerQuery('Employee.CurrentlyInactive', function (e) { return e.type === 'employee' && isEmployeeInactive(e.empid); });

ctx.registerQuery('Resource.All', function (e) { return e.type === 'resource'; });
ctx.registerQuery('Resource.CanDelete', function (e) { return e.type === 'resource' && !hasActiveAppointmentForResource(e.resid); });
ctx.registerQuery('Resource.CannotDelete', function (e) { return e.type === 'resource' && hasActiveAppointmentForResource(e.resid); });

ctx.registerQuery('Booking.All', function (e) { return e.type === 'booking'; });

ctx.registerQuery('Booking.CanCreateAppointment', function (e) {
  return e.type === 'booking'
    && !isEmployeeInactive(e.empid)
    && !hasActiveAppointmentForEmployeeSlot(e.empid, e.slot)
    && !hasActiveAppointmentForResourceSlot(e.resid, e.slot);
});

ctx.registerQuery('Booking.CannotCreateAppointment', function (e) {
  return e.type === 'booking'
    && (isEmployeeInactive(e.empid) || hasActiveAppointmentForEmployeeSlot(e.empid, e.slot) || hasActiveAppointmentForResourceSlot(e.resid, e.slot));
});

ctx.registerQuery('Appointment.All', function (e) { return e.type === 'appointment'; });
