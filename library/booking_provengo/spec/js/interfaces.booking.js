//@provengo summon rest
//////////////////////////////////////////////////////////////////////////
// Interface layer for the booking REST service (Phase 23's second, independent CRUD evaluation
// system). Mirrors the layering convention of library-demo's interfaces.library.js/dal.js/
// lib_stories.js split (interface = transport, DAL = entities/queries, stories = scenarios), but
// with single-variant actions instead of library-demo's multi-variant fuzz-and-retry loops - a
// deliberate scope reduction for this new model, not a different design philosophy.
//////////////////////////////////////////////////////////////////////////

var host = (typeof host !== 'undefined') ? host : 'localhost';
var port = (typeof port !== 'undefined') ? port : 23252;
var protocol = (typeof protocol !== 'undefined') ? protocol : 'http';

const svc = new RESTSession(protocol + "://" + host + ":" + port, "provengo-client", { headers: { "Content-Type": "application/json" } });

//////////////////////////////////////////////////////////////////////////
// RTV (SUT-id) mapping - same mechanism as library-demo's interfaces.library.js, since the
// booking SUT also assigns its own ids. See that file's "SUT-id mapping (RTV)" section for the
// full rationale; reproduced here, not imported, to keep this project self-contained.
//////////////////////////////////////////////////////////////////////////

function rtvKey(entityType, id) { return entityType + asInteger(id); }

function sutIdRef(entityType, id) { return "@{" + rtvKey(entityType, id) + "}"; }

function sutCustomerIdRef(id) { return sutIdRef("CUSTOMER", id); }
function sutEmployeeIdRef(id) { return sutIdRef("EMPLOYEE", id); }
function sutResourceIdRef(id) { return sutIdRef("RESOURCE", id); }
function sutAppointmentIdRef(id) { return sutIdRef("APPOINTMENT", id); }

function rememberCreatedId(entityType, id) {
  var key = rtvKey(entityType, id);
  return function (response) {
    var body = JSON.parse(response.body);
    if (body.id === undefined || body.id === null) pvg.fail("Create response did not contain id");
    pvg.rtv.set(key, body.id);
  };
}

const pvg = { fail: function (msg) { bp.log.error(msg); throw new Error(msg); } };

//////////////////////////////////////////////////////////////////////////
// Broad event classifiers (EventSets).
//////////////////////////////////////////////////////////////////////////

var AnyCustomerAdded = bp.EventSet("Any Customers Added", function (e) {
  var body = getJsonBody(e);
  return e.name === "POST" && getRequestPath(e) === "/customers" && hasExpectedCode(e, 201) && body && body.name !== undefined;
});

var AnyEmployeeAdded = bp.EventSet("Any Employees Added", function (e) {
  var body = getJsonBody(e);
  return e.name === "POST" && getRequestPath(e) === "/employees" && hasExpectedCode(e, 201) && body && body.name !== undefined;
});

var AnyResourceAdded = bp.EventSet("Any Resources Added", function (e) {
  var body = getJsonBody(e);
  return e.name === "POST" && getRequestPath(e) === "/resources" && hasExpectedCode(e, 201) && body && body.name !== undefined;
});

var AnyAppointmentAdded = bp.EventSet("Any Appointments Added", function (e) {
  var body = getJsonBody(e);
  return e.name === "POST" && getRequestPath(e) === "/appointments" && hasExpectedCode(e, 201) && body && body.slot !== undefined;
});

var AnyAppointmentCancelled = bp.EventSet("Any Appointments Cancelled", function (e) {
  return e.name === "POST" && getRequestPath(e).indexOf("/cancel") !== -1 && hasExpectedCode(e, 200);
});

var AnyCustomerDeleted = bp.EventSet("Any Customers Deleted", function (e) {
  return e.name === "DELETE" && getRequestPath(e).indexOf("/customers/") === 0 && hasExpectedCode(e, 200);
});

var AnyEmployeeDeleted = bp.EventSet("Any Employees Deleted", function (e) {
  return e.name === "DELETE" && getRequestPath(e).indexOf("/employees/") === 0 && hasExpectedCode(e, 200);
});

var AnyResourceDeleted = bp.EventSet("Any Resources Deleted", function (e) {
  return e.name === "DELETE" && getRequestPath(e).indexOf("/resources/") === 0 && hasExpectedCode(e, 200);
});

var AnyEmployeeActiveToggled = bp.EventSet("Any Employee Active Toggles", function (e) {
  return e.name === "PATCH" && getRequestPath(e).indexOf("/employees/") === 0 && hasExpectedCode(e, 200);
});

//////////////////////////////////////////////////////////////////////////
// extractEventData - boundary adapter from concrete REST events to semantic fields, mirroring
// library-demo's interfaces.library.js:extractEventData.
//////////////////////////////////////////////////////////////////////////

function extractEventData(e) {
  var body = getJsonBody(e) || {};
  var data = e && e.data ? e.data : e;
  var parameters = data && data.parameters ? data.parameters : {};
  return {
    id: parameters.id !== undefined ? parameters.id : body.id,
    customerId: parameters.customerId !== undefined ? parameters.customerId : body.customerId,
    employeeId: parameters.employeeId !== undefined ? parameters.employeeId : body.employeeId,
    resourceId: parameters.resourceId !== undefined ? parameters.resourceId : body.resourceId,
    slot: parameters.slot !== undefined ? parameters.slot : body.slot,
    name: body.name,
    active: parameters.active !== undefined ? parameters.active : body.active
  };
}

//////////////////////////////////////////////////////////////////////////
// Action functions.
//////////////////////////////////////////////////////////////////////////

function createCustomer(id, name) {
  id = asInteger(id); name = asString(name);
  var description = createDescription("Customer", id);
  svc.post("/customers", {
    body: JSON.stringify({ name: name }),
    expectedResponseCodes: [201],
    parameters: { description: description, id: id },
    callback: rememberCreatedId("CUSTOMER", id)
  });
}

function createEmployee(id, name) {
  id = asInteger(id); name = asString(name);
  var description = createDescription("Employee", id);
  svc.post("/employees", {
    body: JSON.stringify({ name: name, active: true }),
    expectedResponseCodes: [201],
    parameters: { description: description, id: id },
    callback: rememberCreatedId("EMPLOYEE", id)
  });
}

function createResource(id, name) {
  id = asInteger(id); name = asString(name);
  var description = createDescription("Resource", id);
  svc.post("/resources", {
    body: JSON.stringify({ name: name }),
    expectedResponseCodes: [201],
    parameters: { description: description, id: id },
    callback: rememberCreatedId("RESOURCE", id)
  });
}

function setEmployeeActive(employeeId, active) {
  employeeId = asInteger(employeeId);
  var description = "Toggle employee " + employeeId + " active=" + active;
  svc.patch("/employees/" + sutEmployeeIdRef(employeeId), {
    body: JSON.stringify({ active: active }),
    expectedResponseCodes: [200],
    parameters: { description: description, id: employeeId, active: active }
  });
}

function createAppointment(appointmentId, customerId, employeeId, resourceId, slot, expectedCode) {
  appointmentId = asInteger(appointmentId); customerId = asInteger(customerId);
  employeeId = asInteger(employeeId); resourceId = asInteger(resourceId); slot = asInteger(slot);
  expectedCode = expectedCode === undefined || expectedCode === null ? 201 : asInteger(expectedCode);
  var description = "Create appointment " + appointmentId + " (emp " + employeeId + ", res " + resourceId + ", slot " + slot + ")";
  var options = {
    body: JSON.stringify({
      customerId: sutCustomerIdRef(customerId),
      employeeId: sutEmployeeIdRef(employeeId),
      resourceId: sutResourceIdRef(resourceId),
      slot: slot
    }),
    expectedResponseCodes: [expectedCode],
    parameters: { description: description, id: appointmentId, employeeId: employeeId, resourceId: resourceId, slot: slot, customerId: customerId }
  };
  if (expectedCode === 201) options.callback = rememberCreatedId("APPOINTMENT", appointmentId);
  return svc.post("/appointments", options);
}

function tryToCreateAppointmentAndExpectError(customerId, employeeId, resourceId, slot, expectedCode) {
  expectedCode = expectedCode === undefined || expectedCode === null ? 400 : asInteger(expectedCode);
  return createAppointment(generateMissingId(), customerId, employeeId, resourceId, slot, expectedCode);
}

function cancelAppointment(appointmentId, expectedCode) {
  appointmentId = asInteger(appointmentId);
  expectedCode = expectedCode === undefined || expectedCode === null ? 200 : asInteger(expectedCode);
  var description = "Cancel appointment " + appointmentId;
  svc.post("/appointments/" + sutAppointmentIdRef(appointmentId) + "/cancel", {
    expectedResponseCodes: [expectedCode],
    parameters: { description: description, id: appointmentId }
  });
}

function deleteCustomer(id, expectedCode) {
  id = asInteger(id);
  expectedCode = expectedCode === undefined || expectedCode === null ? 200 : asInteger(expectedCode);
  svc.delete("/customers/" + sutCustomerIdRef(id), {
    expectedResponseCodes: [expectedCode],
    parameters: { description: deleteDescription("Customer", id), id: id }
  });
}

function deleteEmployee(id, expectedCode) {
  id = asInteger(id);
  expectedCode = expectedCode === undefined || expectedCode === null ? 200 : asInteger(expectedCode);
  svc.delete("/employees/" + sutEmployeeIdRef(id), {
    expectedResponseCodes: [expectedCode],
    parameters: { description: deleteDescription("Employee", id), id: id }
  });
}

function deleteResource(id, expectedCode) {
  id = asInteger(id);
  expectedCode = expectedCode === undefined || expectedCode === null ? 200 : asInteger(expectedCode);
  svc.delete("/resources/" + sutResourceIdRef(id), {
    expectedResponseCodes: [expectedCode],
    parameters: { description: deleteDescription("Resource", id), id: id }
  });
}

var _missingIdCounter = new java.util.concurrent.atomic.AtomicInteger(900000000);
function generateMissingId() { return _missingIdCounter.getAndIncrement(); }
