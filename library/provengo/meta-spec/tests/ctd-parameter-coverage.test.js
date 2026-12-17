// Standalone edge-case test harness for library/provengo/meta-spec/ensemble-code.js's CTD
// Parameter Coverage design, redesigned for the single-event-actions event shape (classifyCtdIdValue
// / classifyCtdStringValue / ctdIdentifyAction / ctdExtractFieldValue / ctdExtractRawValues /
// classifyCtdCombination / ctdParameterCoverageDetails / ctdParameterCoverageFunction /
// ctdParameterCoverageBreakdown, and restR50BestMotifSubsetRankingFunction's CTD term) - run via
// plain Node (not the Provengo CLI), mirrors the other *.test.js harnesses here.
// Run with: node ctd-parameter-coverage.test.js
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const SRC = path.join(__dirname, "..", "ensemble-code.js");
const sandbox = { console, NUMBER_OF_USERS: 4, NUMBER_OF_BOOKS: 4, bp: { EventSet: function(name, fn) { return { contains: fn }; } } };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });

let pass = 0, fail = 0;
function assertEqual(actual, expected, label) {
  const ok = actual === expected || (typeof actual === "number" && typeof expected === "number" && Math.abs(actual - expected) < 1e-9);
  console.log((ok ? "PASS" : "FAIL") + " - " + label + " (expected " + JSON.stringify(expected) + ", got " + JSON.stringify(actual) + ")");
  if (ok) pass++; else fail++;
}
function assertTrue(cond, label) {
  console.log((cond ? "PASS" : "FAIL") + " - " + label);
  if (cond) pass++; else fail++;
}
function assertNull(actual, label) {
  assertTrue(actual === null, label + " (got " + JSON.stringify(actual) + ")");
}

// Builds a real single-event-actions REST event exactly as interfaces.library.js actually
// produces it (verified against a live `provengo sample` run on this branch): data.method/url
// carry the verb and full URL (an "@{...}" RTV template or a literal id in the path), data.
// parameters carries the logical ids/description for BOTH create and delete alike, data.body
// (JSON string) carries only title/name - never ids.
function restEvent(method, url, parameters, body, codes) {
  const data = { lib: "REST", method: method, url: url, parameters: parameters, expectedResponseCodes: codes };
  if (body !== undefined) data.body = JSON.stringify(body);
  return { name: method, data: data };
}

const BASE = "http://localhost:23242";

// ---------------------------------------------------------------------------------------------
// 1. Equivalent requests with different concrete IDs produce the same coverage item (symmetry).
// ---------------------------------------------------------------------------------------------
{
  const e1 = restEvent("POST", BASE + "/loans", { description: "Create: Loan 1/1", userId: 1, bookId: 1 }, { userId: "@{USER1}", bookId: "@{BOOK1}" }, [201]);
  const e2 = restEvent("POST", BASE + "/loans", { description: "Create: Loan 3/4", userId: 3, bookId: 4 }, { userId: "@{USER3}", bookId: "@{BOOK4}" }, [201]);
  assertEqual(sandbox.classifyCtdCombination(e1), "createLoan:VALID,VALID", "T1a: createLoan with ids 1/1 classifies to createLoan:VALID,VALID");
  assertEqual(sandbox.classifyCtdCombination(e1), sandbox.classifyCtdCombination(e2), "T1b: ids 1/1 and 3/4 (different concrete ids, same symmetry class) classify identically");

  const h1 = restEvent("DELETE", BASE + "/books/@{BOOK1}", { description: "Delete: Book 1", id: 1 }, undefined, [200]);
  const h2 = restEvent("DELETE", BASE + "/books/@{BOOK4}", { description: "Delete: Book 4", id: 4 }, undefined, [200]);
  assertEqual(sandbox.classifyCtdCombination(h1), sandbox.classifyCtdCombination(h2), "T1c: deleteBook with id 1 vs id 4 (different concrete ids) classify identically");
}

// ---------------------------------------------------------------------------------------------
// 2. Meaningfully different parameter combinations produce different items.
// ---------------------------------------------------------------------------------------------
{
  const valid = restEvent("POST", BASE + "/loans", { description: "Create: Loan 1/1", userId: 1, bookId: 1 }, { userId: "@{USER1}", bookId: "@{BOOK1}" }, [201]);
  const nonexistentBook = restEvent("POST", BASE + "/loans",
    { description: "Verify: create Loan 1/1000000002 is rejected because the book does not exist", userId: 1, bookId: 1000000002 },
    { userId: "@{USER1}", bookId: 1000000002 }, [400]);
  const deletedBook = restEvent("POST", BASE + "/loans",
    { description: "Verify: create Loan 1/1 is rejected because the book no longer exists", userId: 1, bookId: 1 },
    { userId: "@{USER1}", bookId: "@{BOOK1}" }, [400]);
  assertEqual(sandbox.classifyCtdCombination(valid), "createLoan:VALID,VALID", "T2a: a fully valid createLoan classifies to VALID,VALID");
  assertEqual(sandbox.classifyCtdCombination(nonexistentBook), "createLoan:VALID,VALID_NONEXISTENT", "T2b: a never-created bookId classifies to VALID,VALID_NONEXISTENT");
  assertEqual(sandbox.classifyCtdCombination(deletedBook), "createLoan:VALID,DELETED", "T2c: a deleted bookId (same numeric id as a valid one) classifies to VALID,DELETED");
  assertTrue(sandbox.classifyCtdCombination(valid) !== sandbox.classifyCtdCombination(nonexistentBook) &&
    sandbox.classifyCtdCombination(nonexistentBook) !== sandbox.classifyCtdCombination(deletedBook),
    "T2d: three behaviorally different combinations all classify to three different units");
}

// ---------------------------------------------------------------------------------------------
// 3. Generic value classifiers (unchanged - no concrete failing case required a change here).
// ---------------------------------------------------------------------------------------------
{
  assertEqual(sandbox.classifyCtdIdValue("@{USER1}"), "VALID", "T3a: an RTV template is VALID");
  assertEqual(sandbox.classifyCtdIdValue(0), "OUT_OF_RANGE", "T3b: 0 is OUT_OF_RANGE");
  assertEqual(sandbox.classifyCtdIdValue(-5), "OUT_OF_RANGE", "T3c: a negative number is OUT_OF_RANGE");
  assertEqual(sandbox.classifyCtdIdValue(undefined), "MISSING", "T3d: an absent field is MISSING");
  assertEqual(sandbox.classifyCtdIdValue(null), "NULL", "T3e: an explicit null is NULL");
  assertEqual(sandbox.classifyCtdIdValue(true), "WRONG_TYPE", "T3f: a boolean is WRONG_TYPE");
  assertEqual(sandbox.classifyCtdIdValue({ val: 1 }), "WRONG_TYPE", "T3g: a plain object is WRONG_TYPE");
  assertEqual(sandbox.classifyCtdIdValue("bad-user-id"), "WRONG_TYPE", "T3h: a non-numeric, non-template string is WRONG_TYPE");
  assertEqual(sandbox.classifyCtdIdValue(1000000000), "VALID_NONEXISTENT", "T3i: a generateMissingId-scale number (>= 1e6) is VALID_NONEXISTENT");
  assertEqual(sandbox.classifyCtdIdValue(999999), "VALID", "T3j: the SUT's own real id ceiling (999999) is still VALID, not VALID_NONEXISTENT");
  assertEqual(sandbox.classifyCtdStringValue(""), "EMPTY", "T3k: an empty string is EMPTY (string classifier)");
  assertEqual(sandbox.classifyCtdStringValue("My Book"), "VALID", "T3l: a non-empty string is VALID");
  assertEqual(sandbox.classifyCtdStringValue(12345), "WRONG_TYPE", "T3m: a number where a string is expected is WRONG_TYPE");
  assertEqual(sandbox.classifyCtdIdValue(1000000), "VALID_NONEXISTENT", "T3n: the threshold value itself (1000000) is VALID_NONEXISTENT, not VALID");
}

// ---------------------------------------------------------------------------------------------
// 4. DELETED vs VALID_NONEXISTENT with an IDENTICAL numeric id - the core new distinction. The id
//    value alone (1) cannot tell these apart; only the event's own description text can.
// ---------------------------------------------------------------------------------------------
{
  const sameId = 1;
  const validDelete = restEvent("DELETE", BASE + "/books/@{BOOK1}", { description: "Delete: Book 1", id: sameId }, undefined, [200]);
  const deletedAgain = restEvent("DELETE", BASE + "/books/@{BOOK1}",
    { description: "Verify: delete Book 1 is rejected because the book no longer exists", id: sameId }, undefined, [404]);
  const businessBlocked = restEvent("DELETE", BASE + "/books/@{BOOK1}",
    { description: "Verify: delete Book 1 is rejected because the book is on loan or on hold", id: sameId }, undefined, [400]);
  assertEqual(sandbox.classifyCtdCombination(validDelete), "deleteBook:VALID", "T4a: a successful delete (id=1) classifies to VALID");
  assertEqual(sandbox.classifyCtdCombination(deletedAgain), "deleteBook:DELETED", "T4b: the SAME id=1, now already deleted, classifies to DELETED - not VALID, purely from the description text");
  assertEqual(sandbox.classifyCtdCombination(businessBlocked), "deleteBook:VALID",
    "T4c: id=1 rejected for a business reason (not deleted/nonexistent) stays VALID - a business rejection shares the successful-case's class, same design philosophy as before");

  // A never-created id (large, distinct value) must NOT also match a deletedPattern by accident.
  const nonexistent = restEvent("DELETE", BASE + "/books/1000000003",
    { description: "Verify: delete Book 1000000003 is rejected because the book does not exist", id: 1000000003 }, undefined, [404]);
  assertEqual(sandbox.classifyCtdCombination(nonexistent), "deleteBook:VALID_NONEXISTENT", "T4d: a never-created (large) id classifies to VALID_NONEXISTENT, distinct from DELETED");
}

// ---------------------------------------------------------------------------------------------
// 5. Duplicate occurrences do not increase distinct-combination coverage (no repetition bonus).
// ---------------------------------------------------------------------------------------------
{
  const e = restEvent("POST", BASE + "/loans", { description: "Create: Loan 1/1", userId: 1, bookId: 1 }, { userId: "@{USER1}", bookId: "@{BOOK1}" }, [201]);
  const once = sandbox.ctdParameterCoverageFunction([[e]]);
  const fiveTimes = sandbox.ctdParameterCoverageFunction([[e, e, e, e, e]]);
  const acrossTraces = sandbox.ctdParameterCoverageFunction([[e], [e], [e]]);
  assertEqual(once, fiveTimes, "T5a: repeating the identical event 5x in one trace does not change the score");
  assertEqual(once, acrossTraces, "T5b: repeating the identical event across 3 traces does not change the score either");
  assertEqual(once, 100 / sandbox.CTD_UNIVERSE_SIZE, "T5c: one distinct unit hit scores exactly 100/universeSize");
}

// ---------------------------------------------------------------------------------------------
// 6. Infeasible combinations: no generator produces DELETED,DELETED or DELETED,VALID_NONEXISTENT
//    for createLoan/createHold (verified against interfaces.library.js: no
//    tryToCreateLoanWithDeletedUserAndBookAndExpectError exists). The classifier still reports
//    them as real, well-defined combinations, but they must stay outside the declared universe.
// ---------------------------------------------------------------------------------------------
{
  const bothDeleted = restEvent("POST", BASE + "/loans",
    { description: "Verify: create Loan 1/1 is rejected because the reader no longer exists and the book no longer exists", userId: 1, bookId: 1 },
    { userId: "@{USER1}", bookId: "@{BOOK1}" }, [400]);
  const details = sandbox.ctdParameterCoverageDetails([[bothDeleted]]);
  assertEqual(sandbox.classifyCtdCombination(bothDeleted), "createLoan:DELETED,DELETED", "T6a: DELETED,DELETED is a real, well-defined combination the classifier can produce");
  assertTrue(details.outsideUniverse.has("createLoan:DELETED,DELETED"), "T6b: but no generator produces it, so it is recorded as outsideUniverse");
  assertTrue(!details.hit.has("createLoan:DELETED,DELETED"), "T6c: and it is NOT counted as a hit");
  assertEqual(sandbox.ctdParameterCoverageFunction([[bothDeleted]]), 0, "T6d: an ensemble containing only an outside-universe combination scores 0, not a phantom positive score");
  assertTrue(sandbox.CTD_UNIVERSE.indexOf("createLoan:DELETED,DELETED") === -1, "T6e: the declared universe itself does not list DELETED,DELETED");
  assertEqual(sandbox.CTD_UNIVERSE_SIZE, 26, "T6f: the total declared universe size is exactly 26 (1+1+6+6+3+3+3+3), derived from the actual generator functions, not assumed");
}

// ---------------------------------------------------------------------------------------------
// 7. The score stays within 0-100, including for an empty ensemble, and hitting all 26 declared
//    units scores exactly 100.
// ---------------------------------------------------------------------------------------------
{
  assertEqual(sandbox.ctdParameterCoverageFunction([[]]), 0, "T7a: an empty ensemble (no events) scores 0");
  assertEqual(sandbox.ctdParameterCoverageFunction([]), 0, "T7b: an ensemble with zero traces scores 0");

  // One event per declared universe unit, built directly from each action's real wire shape.
  function idRawForClass(cls, n) {
    if (cls === "VALID") return n;
    if (cls === "VALID_NONEXISTENT") return 1000000000 + n;
    if (cls === "DELETED") return n; // same numeric range as VALID - see §4
    throw new Error("unexpected id class " + cls);
  }
  function descriptionForField(entityWord, cls) {
    if (cls === "DELETED") return "the " + entityWord + " no longer exists";
    if (cls === "VALID_NONEXISTENT") return "the " + entityWord + " does not exist";
    return "ok";
  }
  const allUnitEvents = [];
  const pairActions = { createLoan: ["reader", "book"], createHold: ["reader", "book"] };
  const singleIdActions = { deleteBook: "book", deleteUser: "reader", deleteHold: "hold" };
  for (const action of Object.keys(sandbox.CTD_FEASIBLE_COMBINATIONS_BY_ACTION)) {
    for (const combo of sandbox.CTD_FEASIBLE_COMBINATIONS_BY_ACTION[action]) {
      if (action === "createBook") { allUnitEvents.push(restEvent("POST", BASE + "/books", { description: "Create: Book 1", id: 1 }, { title: "Book title 1" }, [201])); continue; }
      if (action === "createUser") { allUnitEvents.push(restEvent("POST", BASE + "/users", { description: "Create: User 1", id: 1 }, { name: "User name 1" }, [201])); continue; }
      if (pairActions[action]) {
        const classes = combo.split(",");
        const words = pairActions[action];
        const desc = classes.map(function (c, i) { return descriptionForField(words[i], c); }).join(" and ");
        const url = action === "createLoan" ? "/loans" : "/holds";
        allUnitEvents.push(restEvent("POST", BASE + url, { description: "Verify/Create: " + desc, userId: idRawForClass(classes[0], 1), bookId: idRawForClass(classes[1], 1) },
          { userId: "@{USER1}", bookId: "@{BOOK1}" }, [201]));
        continue;
      }
      if (singleIdActions[action]) {
        const word = singleIdActions[action];
        const desc = descriptionForField(word, combo);
        const urlBase = action === "deleteBook" ? "/books" : action === "deleteUser" ? "/users" : "/holds";
        allUnitEvents.push(restEvent("DELETE", BASE + urlBase + "/@{X1}", { description: "Verify: " + desc, id: idRawForClass(combo, 1) }, undefined, [200]));
        continue;
      }
      // deleteLoan: joint class, driven entirely by description text.
      const jointDesc = combo === "DELETED" ? "the loan no longer exists" : combo === "VALID_NONEXISTENT" ? "the loan does not exist" : "ok";
      allUnitEvents.push(restEvent("DELETE", BASE + "/loans/@{USER1}/@{BOOK1}", { description: "Verify: " + jointDesc, userId: 1, bookId: 1 }, undefined, [200]));
    }
  }
  const fullEnsemble = [allUnitEvents];
  const breakdown = sandbox.ctdParameterCoverageBreakdown(fullEnsemble);
  assertEqual(breakdown.unitsHit, 26, "T7c: a synthetic ensemble built from one event per declared universe unit hits all 26 units");
  assertEqual(sandbox.ctdParameterCoverageFunction(fullEnsemble), 100, "T7d: that same ensemble scores exactly 100");
  assertTrue(sandbox.ctdParameterCoverageFunction(fullEnsemble) <= 100, "T7e: score never exceeds 100 even on a maximal ensemble");
  assertEqual(breakdown.outsideUniverse.length, 0, "T7f: the universe-filling ensemble produces zero outside-universe classifications");
}

// ---------------------------------------------------------------------------------------------
// 8. The active ranking function (G2 / restR50BestMotifSubsetRankingFunction) actually uses the
//    CTD Parameter Coverage implementation for its CTD term.
// ---------------------------------------------------------------------------------------------
{
  const oneUnit = [[restEvent("POST", BASE + "/loans", { description: "Create: Loan 1/1", userId: 1, bookId: 1 }, { userId: "@{USER1}", bookId: "@{BOOK1}" }, [201])]];
  const twoUnits = [[
    restEvent("POST", BASE + "/loans", { description: "Create: Loan 1/1", userId: 1, bookId: 1 }, { userId: "@{USER1}", bookId: "@{BOOK1}" }, [201]),
    restEvent("POST", BASE + "/loans", { description: "Verify: create Loan 1/1000000002 is rejected because the book does not exist", userId: 1, bookId: 1000000002 }, { userId: "@{USER1}", bookId: 1000000002 }, [400])
  ]];
  // Neither ensemble ever fires a Snapshot State (4/5/9) or a Motif (B/C), so G2's Business
  // Coverage term is 0 in both cases -- isolating the comparison to the CTD term alone.
  const ctd1 = sandbox.ctdParameterCoverageFunction(oneUnit) / 100;
  const ctd2 = sandbox.ctdParameterCoverageFunction(twoUnits) / 100;
  const g1 = sandbox.restR50BestMotifSubsetRankingFunction(oneUnit);
  const g2 = sandbox.restR50BestMotifSubsetRankingFunction(twoUnits);
  assertEqual(g1, 100 * (0.5 * 0 + 0.5 * ctd1), "T8a: G2's score matches 100*(0.5*0 + 0.5*ctdParameterCoverageFunction/100) exactly when Business Coverage is 0");
  assertTrue(ctd2 > ctd1, "T8b: hitting one more CTD unit strictly increases the parameter sub-score");
  assertTrue(g2 > g1, "T8c: the ACTIVE ranking function (G2) is strictly higher when more CTD combinations are hit, with identical Business Coverage (0 in both)");
}

// ---------------------------------------------------------------------------------------------
// 9. Action identification from verb+URL path (replacing the old data.model.name lookup), and the
//    deleteLoan joint (two-path-segment) action specifically.
// ---------------------------------------------------------------------------------------------
{
  const validDelete = restEvent("DELETE", BASE + "/books/@{BOOK1}", { description: "Delete: Book 1", id: 1 }, undefined, [200]);
  assertEqual(sandbox.classifyCtdCombination(validDelete), "deleteBook:VALID", "T9a: DELETE /books/@{BOOK1} identifies as deleteBook");

  const deleteLoanValid = restEvent("DELETE", BASE + "/loans/@{USER1}/@{BOOK1}", { description: "Delete: Loan 1/1", userId: 1, bookId: 1 }, undefined, [200]);
  const deleteLoanDeleted = restEvent("DELETE", BASE + "/loans/@{USER1}/@{BOOK1}",
    { description: "Verify: delete Loan 1/1 is rejected because the loan no longer exists", userId: 1, bookId: 1 }, undefined, [404]);
  const deleteLoanNonexistent = restEvent("DELETE", BASE + "/loans/1000000001/1000000002",
    { description: "Verify: delete Loan 1000000001/1000000002 is rejected because the loan does not exist", userId: 1000000001, bookId: 1000000002 }, undefined, [404]);
  assertEqual(sandbox.classifyCtdCombination(deleteLoanValid), "deleteLoan:VALID", "T9b: a successful deleteLoan classifies to the single joint class VALID");
  assertEqual(sandbox.classifyCtdCombination(deleteLoanDeleted), "deleteLoan:DELETED", "T9c: deleteLoan 'no longer exists' classifies to the joint DELETED class (not per-field)");
  assertEqual(sandbox.classifyCtdCombination(deleteLoanNonexistent), "deleteLoan:VALID_NONEXISTENT", "T9d: deleteLoan 'does not exist' classifies to the joint VALID_NONEXISTENT class");

  // GET is never a CTD action, regardless of path.
  assertNull(sandbox.classifyCtdCombination(restEvent("GET", BASE + "/books/@{BOOK1}", { description: "Verify: Book 1 exists", id: 1 }, undefined, [200])), "T9e: a GET read never classifies, even on a path that otherwise matches a delete route");
}

// ---------------------------------------------------------------------------------------------
// 10. Missing or malformed event metadata is handled safely - null, never a thrown error.
// ---------------------------------------------------------------------------------------------
{
  assertNull(sandbox.classifyCtdCombination({ data: { lib: "REST" } }), "T10a: an event with no method/url classifies to null");
  assertNull(sandbox.classifyCtdCombination({ data: { lib: "REST", method: "POST" } }), "T10b: a method with no url classifies to null");
  assertNull(sandbox.classifyCtdCombination({ data: { lib: "REST", method: 123, url: BASE + "/books" } }), "T10c: a non-string method classifies to null, not a thrown error");
  assertNull(sandbox.classifyCtdCombination({ data: { lib: "REST", method: "POST", url: 12345 } }), "T10d: a non-string url classifies to null, not a thrown error");
  assertNull(sandbox.classifyCtdCombination(null), "T10e: a null event classifies to null");
  assertNull(sandbox.classifyCtdCombination({}), "T10f: an event with no data at all classifies to null");
  assertNull(sandbox.classifyCtdCombination({ data: { lib: "Ctrl", verb: "marker", value: "LOAN_BLOCKED" } }), "T10g: a State Coverage marker event classifies to null - CTD Parameter Coverage never reads marker events");
  // A create event with no parameters at all (description missing): classifier must not throw,
  // and with no description text no DELETED override can ever apply.
  const noParams = restEvent("POST", BASE + "/loans", undefined, { userId: "@{USER1}", bookId: "@{BOOK1}" }, [201]);
  assertTrue(typeof sandbox.classifyCtdCombination(noParams) === "string" || sandbox.classifyCtdCombination(noParams) === null,
    "T10h: a create event with no parameters object does not throw");
  // A malformed (non-JSON) body for a string-field action must not throw.
  const badBody = { name: "POST", data: { lib: "REST", method: "POST", url: BASE + "/books", parameters: { description: "Create: Book 1", id: 1 }, body: "{not json", expectedResponseCodes: [201] } };
  assertEqual(sandbox.classifyCtdCombination(badBody), "createBook:MISSING", "T10i: unparseable body yields MISSING for the string field, not a thrown error");
}

console.log("\n" + pass + " passed, " + fail + " failed");
