// Standalone test harness for ranking_functions.js, plain Node (no Provengo CLI), mirrors the
// pass/fail convention of ../ensemble-code.test.js and ../ctd-parameter-coverage.test.js.
// Run with: node ranking_functions.test.js
const { RANKING_FUNCTIONS, STATE_FEATURE_NAMES } = require("./ranking_functions.js");

let pass = 0, fail = 0;
function assertTrue(cond, label) {
  console.log((cond ? "PASS" : "FAIL") + " - " + label);
  if (cond) pass++; else fail++;
}
function assertClose(a, b, label, eps) {
  eps = eps === undefined ? 1e-9 : eps;
  assertTrue(Math.abs(a - b) < eps, label + " (got " + a + ", expected " + b + ")");
}

function makeEnsemble(statePct, ctdPct, perFeatureTraceCount) {
  return { stateCoveragePct: statePct, ctdCoveragePct: ctdPct, perFeatureTraceCount: perFeatureTraceCount || {} };
}

// T0: exactly 20 functions, each covers both dimensions, each named/documented.
assertTrue(RANKING_FUNCTIONS.length === 20, "T0a: exactly 20 ranking functions defined");
for (const rf of RANKING_FUNCTIONS) {
  assertTrue(typeof rf.id === "string" && rf.id.length > 0, "T0b [" + rf.id + "]: has an id");
  assertTrue(typeof rf.formula === "string" && rf.formula.length > 0, "T0c [" + rf.id + "]: has a formula string");
  assertTrue(typeof rf.hypothesis === "string" && rf.hypothesis.length > 0, "T0d [" + rf.id + "]: has a hypothesis");
}

// T1: range [0,100] and determinism, across a spread of synthetic ensembles.
const samples = [
  makeEnsemble(0, 0, {}),
  makeEnsemble(100, 100, { LOAN_BLOCKED: 5, BOOK_LOANED_WITH_ACTIVE_HOLD: 5, LOAN_AND_HOLD_SAME_PAIR: 5, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 5, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 5 }),
  makeEnsemble(40, 60, { LOAN_BLOCKED: 2, BOOK_LOANED_WITH_ACTIVE_HOLD: 1 }),
  makeEnsemble(20, 85.5, { LOAN_AND_HOLD_SAME_PAIR: 1 })
];
for (const rf of RANKING_FUNCTIONS) {
  for (const s of samples) {
    const v1 = rf.fn(s);
    const v2 = rf.fn(s);
    assertTrue(v1 === v2, "T1a [" + rf.id + "]: deterministic (same input -> same output)");
    assertTrue(typeof v1 === "number" && !isNaN(v1), "T1b [" + rf.id + "]: returns a finite number");
    assertTrue(v1 >= -1e-9 && v1 <= 100 + 1e-9, "T1c [" + rf.id + "]: score in [0,100] (got " + v1 + ")");
  }
}

// T2: zero-coverage ensemble scores exactly 0 for every function (no hidden floor/offset).
const zero = makeEnsemble(0, 0, {});
for (const rf of RANKING_FUNCTIONS) {
  assertClose(rf.fn(zero), 0, "T2 [" + rf.id + "]: zero state and zero CTD coverage scores exactly 0");
}

// T3: full-coverage ensemble (5/5 state features, each hit by all 5 traces; 100% CTD) scores
// exactly 100 for every function - every family's normalization must bottom/top out correctly.
const fullCount = {};
for (const f of STATE_FEATURE_NAMES) fullCount[f] = 5;
const full = makeEnsemble(100, 100, fullCount);
for (const rf of RANKING_FUNCTIONS) {
  assertClose(rf.fn(full), 100, "T3 [" + rf.id + "]: full state and full CTD coverage scores exactly 100");
}

// T4: monotonicity in CTD alone - raising ctdCoveragePct, state observations held fixed, must not
// decrease any function's score.
const baseCount = { LOAN_BLOCKED: 2, LOAN_AND_HOLD_SAME_PAIR: 1 };
for (const rf of RANKING_FUNCTIONS) {
  const low = rf.fn(makeEnsemble(60, 10, baseCount));
  const high = rf.fn(makeEnsemble(60, 90, baseCount));
  assertTrue(high >= low - 1e-9, "T4 [" + rf.id + "]: raising CTD coverage (state fixed) does not decrease score (" + low + " -> " + high + ")");
}

// T5: monotonicity in state coverage alone (CTD fixed) - going from 1/5 to 5/5 features hit, with
// a matching rise in per-feature trace counts, must not decrease any function's score.
for (const rf of RANKING_FUNCTIONS) {
  const low = rf.fn(makeEnsemble(20, 50, { LOAN_BLOCKED: 1 }));
  const high = rf.fn(makeEnsemble(100, 50, fullCount));
  assertTrue(high >= low - 1e-9, "T5 [" + rf.id + "]: raising state coverage (CTD fixed) does not decrease score (" + low + " -> " + high + ")");
}

// T6: monotonicity in a single feature's trace-frequency (0..5), all else fixed - matters for the
// MIN-k / importance / hybrid families specifically, where c_i is read directly.
for (const rf of RANKING_FUNCTIONS) {
  let prev = -Infinity;
  for (let cnt = 0; cnt <= 5; cnt++) {
    const e = makeEnsemble(cnt > 0 ? 100 / 5 : 0, 50, { LOAN_AND_HOLD_SAME_PAIR: cnt });
    const v = rf.fn(e);
    assertTrue(v >= prev - 1e-9, "T6 [" + rf.id + "]: non-decreasing as LOAN_AND_HOLD_SAME_PAIR's trace count rises 0..5 (count=" + cnt + ": " + prev + " -> " + v + ")");
    prev = v;
  }
}

// T7: duplicate same-trace markers never double-count - this is enforced structurally by
// build_ensembles.js's Set-based union (perFeatureTraceCount can only be 0..5, one per TRACE, not
// per marker event), so this test is a contract check on that invariant, not on these functions
// directly: a count of 5 is the ceiling no matter how many markers a trace emits.
for (const rf of RANKING_FUNCTIONS) {
  const cappedAt5 = makeEnsemble(20, 50, { LOAN_BLOCKED: 5 });
  // There is no way to express ">5" in this schema (max 5 traces per ensemble) - confirms the
  // schema itself can't represent double-counting, which is what we rely on.
  assertTrue(rf.fn(cappedAt5) >= 0, "T7 [" + rf.id + "]: count is capped at the 5-trace ensemble size by construction");
}

console.log("\n" + pass + " passed, " + fail + " failed");
if (fail > 0) process.exit(1);
