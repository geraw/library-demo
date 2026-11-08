// Standalone edge-case test harness for library/provengo/meta-spec/ensemble-code.js's redesigned
// Parameter Coverage (classifyRequestOutcome / requestOutcomeCoverageDetails /
// requestOutcomeCoverageFunction / coverageBreakdownV2 / combinedCoverageFunctionV2), run via
// plain Node (not the Provengo CLI), so expected scores can be hand-computed and asserted
// exactly - mirrors ensemble-code.test.js's own harness style.
// Run with: node request-outcome-coverage.test.js
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const SRC = path.join(__dirname, "..", "ensemble-code.js");

const sandbox = { console, NUMBER_OF_USERS: 4, NUMBER_OF_BOOKS: 4 };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });

let pass = 0, fail = 0;
function assertEqual(actual, expected, label) {
  const ok = Math.abs(actual - expected) < 1e-9;
  console.log((ok ? "PASS" : "FAIL") + " - " + label + " (expected " + expected + ", got " + actual + ")");
  if (ok) pass++; else fail++;
}
function assertTrue(cond, label) {
  console.log((cond ? "PASS" : "FAIL") + " - " + label);
  if (cond) pass++; else fail++;
}
function assertNull(actual, label) {
  assertTrue(actual === null, label + " (got " + JSON.stringify(actual) + ")");
}
function assertSame(actual, expected, label) {
  assertTrue(actual === expected, label + " (expected " + JSON.stringify(expected) + ", got " + JSON.stringify(actual) + ")");
}

// Builds a request event exactly matching interfaces.library.js's requestOneOfDirect shape:
// data.model.name carries "<action> (<valid|invalid - reason>): <id>", data.expectedResponseCodes
// carries the codes this specific variant was constructed to expect (already live-verified by
// Provengo's REST actuator during real generation - see the production code's own comment).
function reqEvent(modelName, expectedResponseCodes) {
  return { name: "POST", data: { lib: "REST", model: { name: modelName, valid: true }, expectedResponseCodes: expectedResponseCodes } };
}

// ---------------------------------------------------------------------------------------------
// classifyRequestOutcome: unit classification correctness
// ---------------------------------------------------------------------------------------------

assertSame(
  sandbox.classifyRequestOutcome(reqEvent("createLoan (valid-standard): 1/2", [201])),
  "createLoan:ACCEPTED",
  "T1a: valid-shape createLoan, 201 -> ACCEPTED"
);

assertSame(
  sandbox.classifyRequestOutcome(reqEvent("createLoan (valid-swapped-order): 1/2", [400])),
  "createLoan:REJECTED_BY_RULE",
  "T1b: valid-shape createLoan, but expectedResponseCodes=[400] (e.g. cap conflict) -> REJECTED_BY_RULE, not ACCEPTED"
);

assertSame(
  sandbox.classifyRequestOutcome(reqEvent("createLoan (invalid - userId is zero): 1/2", [400])),
  "createLoan:REJECTED_MALFORMED",
  "T1c: invalid-shape createLoan -> REJECTED_MALFORMED regardless of the specific invalid reason"
);

assertSame(
  sandbox.classifyRequestOutcome(reqEvent("deleteBook (valid): 5", [200])),
  "deleteBook:ACCEPTED",
  "T1d: valid-shape deleteBook, 200 -> ACCEPTED"
);

assertSame(
  sandbox.classifyRequestOutcome(reqEvent("deleteBook (invalid - negative): 5", [400])),
  "deleteBook:REJECTED_MALFORMED",
  "T1e: invalid-shape deleteBook -> REJECTED_MALFORMED"
);

assertSame(
  sandbox.classifyRequestOutcome(reqEvent("deleteBook (valid): 5", [404])),
  "deleteBook:REJECTED_BY_RULE",
  "T1f: valid-shape deleteBook, 404 (not-found/already-deleted) -> REJECTED_BY_RULE"
);

// ---------------------------------------------------------------------------------------------
// Missing / malformed / unrecognized trace entries - must be ignored (return null), not throw
// ---------------------------------------------------------------------------------------------

assertNull(sandbox.classifyRequestOutcome({}), "T2a: empty event object");
assertNull(sandbox.classifyRequestOutcome({ data: {} }), "T2b: event with no model field at all");
assertNull(sandbox.classifyRequestOutcome({ data: { model: {} } }), "T2c: model present but no name field");
assertNull(sandbox.classifyRequestOutcome({ data: { model: { name: 12345 } } }), "T2d: non-string model.name");
assertNull(sandbox.classifyRequestOutcome(reqEvent("readBookDetail (valid-standard): 5", [200])), "T2e: action not in OUTCOME_ACTIONS (read-only action) -> ignored, not counted");
assertNull(sandbox.classifyRequestOutcome(reqEvent("someUnrecognizedAction (valid): 1", [200])), "T2f: unrecognized action name -> ignored");
assertNull(sandbox.classifyRequestOutcome(reqEvent("createLoan (valid-standard): 1/2", undefined)), "T2g: valid-shape event missing expectedResponseCodes entirely -> ignored, not crashed");
assertNull(sandbox.classifyRequestOutcome(reqEvent("createLoan (valid-standard): 1/2", "not-an-array")), "T2h: expectedResponseCodes present but not an array -> ignored");
assertNull(sandbox.classifyRequestOutcome(reqEvent("createLoan weirdly formatted name without parens", [201])), "T2i: model.name with no parenthesized label at all -> ignored");
assertNull(sandbox.classifyRequestOutcome(reqEvent("createLoan (something-else): 1/2", [201])), "T2j: label neither 'valid' nor 'invalid' prefixed -> ignored");
assertNull(sandbox.classifyRequestOutcome(stateFeatureEventForTest()), "T2k: an unrelated State-Coverage marker event -> ignored (noise-independence)");

function stateFeatureEventForTest() {
  return { name: "marker: LOAN_BLOCKED_VIA_BOTH", data: { lib: "Ctrl", verb: "marker", value: "LOAN_BLOCKED_VIA_BOTH", eventPriority: 1010 } };
}

// ---------------------------------------------------------------------------------------------
// requestOutcomeCoverageDetails / requestOutcomeCoverageFunction: trace/ensemble-level semantics
// ---------------------------------------------------------------------------------------------

assertEqual(sandbox.requestOutcomeCoverageFunction([]), 0, "T3a: empty ensemble (zero traces) -> 0");
assertEqual(sandbox.requestOutcomeCoverageFunction([[]]), 0, "T3b: one trace, zero events -> 0");

const oneAccepted = [[reqEvent("createBook (valid-standard): 1", [201])]];
assertEqual(sandbox.requestOutcomeCoverageFunction(oneAccepted), 100 / 24, "T3c: one trace, one ACCEPTED unit -> 1/24");

const duplicateUnit = [
  [reqEvent("createBook (valid-standard): 1", [201]), reqEvent("createBook (valid-unexpected-field): 2", [201])]
];
assertEqual(sandbox.requestOutcomeCoverageFunction(duplicateUnit), 100 / 24, "T3d: two events mapping to the SAME unit (createBook:ACCEPTED) within one trace -> still 1/24, not double-counted");

const multiTraceDistinct = [
  [reqEvent("createBook (valid-standard): 1", [201])],
  [reqEvent("deleteBook (valid): 1", [200])],
  [reqEvent("createLoan (invalid - userId is zero): 1/1", [400])]
];
assertEqual(sandbox.requestOutcomeCoverageFunction(multiTraceDistinct), 300 / 24, "T3e: three traces, three distinct units, union across traces -> 3/24");

const repeatedAcrossTraces = [
  [reqEvent("createBook (valid-standard): 1", [201])],
  [reqEvent("createBook (valid-standard): 2", [201])],
  [reqEvent("createBook (valid-standard): 3", [201])]
];
assertEqual(sandbox.requestOutcomeCoverageFunction(repeatedAcrossTraces), 100 / 24, "T3f: three traces all hitting the same unit -> still 1/24 (union, not sum)");

const allThreeClassesForOneAction = [[
  reqEvent("createHold (valid-standard): 1/2", [201]),
  reqEvent("createHold (valid-standard): 1/3", [400]),
  reqEvent("createHold (invalid - bookId is null): 1/4", [400])
]];
assertEqual(sandbox.requestOutcomeCoverageFunction(allThreeClassesForOneAction), 300 / 24, "T3g: all 3 outcome classes for one action in one trace -> 3/24");

// Full universe saturation: exactly one event per (action, class) cell, no more. The action list
// here is INDEPENDENTLY hardcoded (not read off sandbox.OUTCOME_ACTIONS - a `const` at the vm
// script's top level is a lexical binding, not a sandbox-object property, so it isn't reachable
// as sandbox.OUTCOME_ACTIONS from outside at all; confirmed while writing this test) to match
// this test's own independent understanding of the production design (8 create/delete actions),
// not the implementation's internal list - per the "validate expected semantics, not merely
// repeat the production implementation" requirement.
const EXPECTED_ACTIONS = ["createBook", "createUser", "createLoan", "createHold", "deleteBook", "deleteUser", "deleteLoan", "deleteHold"];
const EXPECTED_UNIVERSE_SIZE = EXPECTED_ACTIONS.length * 3; // 3 outcome classes per action
const fullUniverseEvents = [];
EXPECTED_ACTIONS.forEach(function (action) {
  fullUniverseEvents.push(reqEvent(action + " (valid-standard): 1", [201])); // ACCEPTED
  fullUniverseEvents.push(reqEvent(action + " (valid-standard): 2", [400])); // REJECTED_BY_RULE
  fullUniverseEvents.push(reqEvent(action + " (invalid - x): 3", [400]));    // REJECTED_MALFORMED
});
assertEqual(sandbox.requestOutcomeCoverageFunction([fullUniverseEvents]), 100, "T3h: exactly one event per universe cell, no more -> 100 (full saturation, not overshoot)");
assertEqual(EXPECTED_UNIVERSE_SIZE, 24, "T3i: this test's own independent universe-size expectation (8 actions x 3 classes) is 24, matching the production design as documented");

// Noise-independence: unrelated REST events (e.g. State-Coverage-irrelevant GETs, Ctrl markers)
// mixed in must not change the score.
const withNoise = [[
  reqEvent("createBook (valid-standard): 1", [201]),
  stateFeatureEventForTest(),
  reqEvent("readBookDetail (valid-standard): 1", [200]),
  { name: "GET", data: { lib: "REST", url: "http://localhost:23242/books" } }
]];
assertEqual(sandbox.requestOutcomeCoverageFunction(withNoise), 100 / 24, "T3j: unrelated noise events (markers, reads, bare GETs) alongside one real unit -> noise does not affect the score");

// Monotonicity: adding a trace that contributes a genuinely new unit can only raise (or hold) the
// score, never lower it.
const base = [[reqEvent("createBook (valid-standard): 1", [201])]];
const basePlusOneMore = base.concat([[reqEvent("deleteBook (valid): 1", [200])]]);
assertTrue(sandbox.requestOutcomeCoverageFunction(basePlusOneMore) >= sandbox.requestOutcomeCoverageFunction(base), "T4a: adding a trace with a new distinct unit never lowers the score (monotonicity)");
const basePlusDuplicate = base.concat([[reqEvent("createBook (valid-unexpected-field): 2", [201])]]);
assertEqual(sandbox.requestOutcomeCoverageFunction(basePlusDuplicate), sandbox.requestOutcomeCoverageFunction(base), "T4b: adding a trace that only repeats an existing unit leaves the score exactly unchanged");

// Determinism: identical input, called twice, must give the identical result (pure function,
// no hidden mutable state carried between calls).
const detInput = [[reqEvent("createLoan (valid-standard): 1/2", [201]), reqEvent("createHold (invalid - userId is null): 1/3", [400])]];
assertEqual(sandbox.requestOutcomeCoverageFunction(detInput), sandbox.requestOutcomeCoverageFunction(detInput), "T5: deterministic - calling twice on identical input gives the identical score");

// ---------------------------------------------------------------------------------------------
// coverageBreakdownV2 / combinedCoverageFunctionV2
// ---------------------------------------------------------------------------------------------

const mixedEnsemble = [[
  stateFeatureEventForTest(), // 1/8 state features
  reqEvent("createBook (valid-standard): 1", [201]) // 1/24 outcome units
]];
const bd = sandbox.coverageBreakdownV2(mixedEnsemble);
assertEqual(bd.state, 1 / 8, "T6a: coverageBreakdownV2.state matches distinctStateFeaturesHit/8 exactly");
assertEqual(bd.parameter, 1 / 24, "T6b: coverageBreakdownV2.parameter matches requestOutcomeCoverageDetails.size/24 exactly");
assertEqual(bd.combined, 100 * (0.5 * (1 / 8) + 0.5 * (1 / 24)), "T6c: combined is the declared weighted sum, not some other formula");
assertEqual(sandbox.combinedCoverageFunctionV2(mixedEnsemble), bd.combined, "T6d: combinedCoverageFunctionV2 matches coverageBreakdownV2(...).combined exactly");

// Custom weights + validation (mirrors validateCoverageWeights's hard-failure philosophy)
assertEqual(sandbox.coverageBreakdownV2(mixedEnsemble, { state: 0.9, parameter: 0.1 }).combined, 100 * (0.9 * (1 / 8) + 0.1 * (1 / 24)), "T7a: custom weights are honored exactly");
assertTrue(throwsError(function () { sandbox.coverageBreakdownV2(mixedEnsemble, { state: 0.9, parameter: 0.2 }); }), "T7b: weights not summing to 1 -> hard failure, not silent normalization");
assertTrue(throwsError(function () { sandbox.coverageBreakdownV2(mixedEnsemble, { state: "bad", parameter: 0.5 }); }), "T7c: non-numeric weight -> hard failure");
// weights=null falls back to COVERAGE_WEIGHTS_V2 via the same `weights || DEFAULT` idiom the
// pre-existing coverageBreakdown already uses (ensemble-code.js:264) - confirmed intentional,
// consistent prior art, not a gap introduced here.
assertEqual(sandbox.coverageBreakdownV2(mixedEnsemble, null).combined, sandbox.coverageBreakdownV2(mixedEnsemble).combined, "T7d: explicit null weights falls back to COVERAGE_WEIGHTS_V2, matching the pre-existing coverageBreakdown's own weights-arg idiom exactly");

function throwsError(fn) {
  try { fn(); return false; } catch (e) { return true; }
}

// ---------------------------------------------------------------------------------------------
// Old Parameter Coverage (parameterCoverageFunction) must be completely unaffected - this
// redesign is additive, not a replacement, so the pre-existing function/tests stay valid.
// ---------------------------------------------------------------------------------------------

function loanEvent(userId, bookId) {
  return { name: "POST", data: { lib: "REST", method: "POST", parameters: { description: "Create: Loan " + userId + "/" + bookId, userId: userId, bookId: bookId } } };
}
assertEqual(sandbox.parameterCoverageFunction([[loanEvent(1, 2)]]), 100 / 32, "T8: old parameterCoverageFunction is untouched by this redesign (still 1/32 for one loan pair)");

console.log("");
console.log(pass + " passed, " + fail + " failed");
process.exit(fail === 0 ? 0 : 1);
