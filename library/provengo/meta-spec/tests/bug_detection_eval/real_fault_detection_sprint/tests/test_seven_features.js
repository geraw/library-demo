// Unit tests for src/seven_feature_evaluator.js. Synthetic, hand-built REST event sequences in
// the same shape real generated traces use (data.lib="REST", data.method, data.url,
// data.parameters, data.expectedResponseCodes) -- field names confirmed against
// research_analysis/state_feature_discovery/scripts/simulate_state_features.js's own usage of
// the real trace schema. No live SUT, no model files touched.
"use strict";

const assert = require("assert");
const {
    evaluateTrace,
    evaluateEnsemble,
    configCoverage,
    SEVEN_FEATURES,
} = require("../src/seven_feature_evaluator.js");

let passed = 0, failed = 0;
function test(name, fn) {
    try {
        fn();
        passed++;
        console.log(`PASS ${name}`);
    } catch (e) {
        failed++;
        console.log(`FAIL ${name}: ${e.message}`);
    }
}

function rest(method, url, params, codes) {
    return { data: { lib: "REST", method, url, parameters: params, expectedResponseCodes: codes } };
}
const OK = [200, 201];
const REJECTED = [400];

function createUser(id) { return rest("POST", `http://x/users`, { id }, OK); }
function createBook(id) { return rest("POST", `http://x/books`, { id }, OK); }
function loan(userId, bookId, codes = OK) { return rest("POST", `http://x/loans`, { userId, bookId }, codes); }
function returnLoan(userId, bookId, codes = OK) { return rest("DELETE", `http://x/loans/${userId}`, { userId, bookId }, codes); }
function hold(userId, bookId, id, codes = OK) { return rest("POST", `http://x/holds`, { userId, bookId, id }, codes); }
function cancelHold(id, codes = OK) { return rest("DELETE", `http://x/holds/${id}`, { id }, codes); }

// ---------- Existing-feature sanity (regression guard: must still fire exactly as before) ----------

test("LOAN_BLOCKED fires on a rejected loan against a real active loan (positive)", () => {
    const trace = [
        createUser("u1"), createUser("u2"), createBook("b1"),
        loan("u1", "b1"),
        loan("u2", "b1", REJECTED), // b1 already loaned -> rejected
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.LOAN_BLOCKED, true);
});

test("LOAN_BLOCKED does NOT fire on a rejection unrelated to an active loan (negative)", () => {
    const trace = [
        createUser("u1"),
        loan("u1", "nonexistent-book", REJECTED), // rejected for a reason with no active-loan cause
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.LOAN_BLOCKED, false);
});

test("BOOK_WITH_MULTIPLE_ACTIVE_HOLDS boundary: exactly 2 holds fires, 1 hold does not", () => {
    const oneHold = [createUser("u1"), createBook("b1"), hold("u1", "b1", "h1")];
    assert.strictEqual(evaluateTrace(oneHold).BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, false);

    const twoHolds = [
        createUser("u1"), createUser("u2"), createBook("b1"),
        hold("u1", "b1", "h1"), hold("u2", "b1", "h2"),
    ];
    assert.strictEqual(evaluateTrace(twoHolds).BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, true);
});

// ---------- The explicit regression test the brief requires ----------

test("REGRESSION GUARD: a rejected (negative-test) request is never counted as a state change", () => {
    // Every single request in this trace is rejected. If the evaluator incorrectly treated
    // rejected requests as successful (the exact bug the brief calls out), activeLoans/
    // activeHolds would become non-empty and several features would incorrectly fire.
    const trace = [
        createUser("u1"), createUser("u2"), createBook("b1"), createBook("b2"),
        loan("u1", "b1", REJECTED),
        loan("u2", "b2", REJECTED),
        hold("u1", "b2", "h1", REJECTED),
        hold("u2", "b1", "h2", REJECTED),
    ];
    const hit = evaluateTrace(trace);
    for (const f of SEVEN_FEATURES) {
        assert.strictEqual(hit[f], false, `feature ${f} incorrectly fired from rejected-only requests`);
    }
});

test("REGRESSION GUARD: a rejected return/cancel leaves the relationship active (no phantom removal)", () => {
    const trace = [
        createUser("u1"), createBook("b1"),
        loan("u1", "b1"),
        returnLoan("u1", "b1", REJECTED), // rejected -- loan must remain active
        // a second loan attempt by a different user must still be blocked, proving the first
        // loan was never actually removed by the rejected return
        createUser("u2"),
        loan("u2", "b1", REJECTED),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.LOAN_BLOCKED, true, "the active loan should still have blocked the second attempt");
});

// ---------- New feature: USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK ----------

test("USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: positive case", () => {
    const trace = [
        createUser("u1"), createBook("b1"), createBook("b2"),
        loan("u1", "b1"),
        returnLoan("u1", "b1"),
        loan("u1", "b2"), // different book, after a real return
    ];
    assert.strictEqual(evaluateTrace(trace).USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK, true);
});

test("USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: negative case (no prior return)", () => {
    const trace = [createUser("u1"), createBook("b1"), loan("u1", "b1")];
    assert.strictEqual(evaluateTrace(trace).USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK, false);
});

test("USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: boundary (same book re-loan does not trigger this feature)", () => {
    const trace = [
        createUser("u1"), createBook("b1"),
        loan("u1", "b1"), returnLoan("u1", "b1"), loan("u1", "b1"), // SAME book
    ];
    assert.strictEqual(evaluateTrace(trace).USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK, false);
});

test("USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: rejected second loan must not count", () => {
    const trace = [
        createUser("u1"), createBook("b1"), createBook("b2"),
        loan("u1", "b1"), returnLoan("u1", "b1"),
        loan("u1", "b2", REJECTED), // rejected -- must not count as a re-loan
    ];
    assert.strictEqual(evaluateTrace(trace).USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK, false);
});

// ---------- New feature: CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS ----------

test("CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: positive case (exact mutual cross-relationship)", () => {
    const trace = [
        createUser("u1"), createUser("u2"), createBook("b1"), createBook("b2"),
        loan("u1", "b1"), loan("u2", "b2"),
        hold("u1", "b2", "h1"), hold("u2", "b1", "h2"),
    ];
    assert.strictEqual(evaluateTrace(trace).CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS, true);
});

test("CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: negative case (one-directional hold only, not crossed)", () => {
    const trace = [
        createUser("u1"), createUser("u2"), createBook("b1"), createBook("b2"),
        loan("u1", "b1"), loan("u2", "b2"),
        hold("u1", "b2", "h1"), // only ONE direction -- u2 never holds b1
    ];
    assert.strictEqual(evaluateTrace(trace).CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS, false);
});

test("CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: boundary (a cancelled hold breaks the cross before completion)", () => {
    const trace = [
        createUser("u1"), createUser("u2"), createBook("b1"), createBook("b2"),
        loan("u1", "b1"), loan("u2", "b2"),
        hold("u1", "b2", "h1"),
        cancelHold("h1"), // cancelled before the second hold would complete the cross
        hold("u2", "b1", "h2"),
    ];
    assert.strictEqual(evaluateTrace(trace).CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS, false);
});

test("CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: rejected hold must not complete the cross", () => {
    const trace = [
        createUser("u1"), createUser("u2"), createBook("b1"), createBook("b2"),
        loan("u1", "b1"), loan("u2", "b2"),
        hold("u1", "b2", "h1"),
        hold("u2", "b1", "h2", REJECTED), // rejected -- cross must not register
    ];
    assert.strictEqual(evaluateTrace(trace).CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS, false);
});

// ---------- Ensemble-level aggregation and configuration scoping ----------

test("evaluateEnsemble: ensemble-level union is true if ANY trace reaches the feature", () => {
    const t1 = [createUser("u1"), createBook("b1")]; // reaches nothing
    const t2 = [
        createUser("u1"), createBook("b1"), createBook("b2"),
        loan("u1", "b1"), returnLoan("u1", "b1"), loan("u1", "b2"),
    ];
    const { ensembleUnion } = evaluateEnsemble([t1, t2]);
    assert.strictEqual(ensembleUnion.USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK, true);
});

test("configCoverage: configuration A excludes both new features from its denominator", () => {
    const union = { LOAN_BLOCKED: true, BOOK_LOANED_WITH_ACTIVE_HOLD: false,
        LOAN_AND_HOLD_SAME_PAIR: false, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: false,
        USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: false,
        CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: true, USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: true };
    const covA = configCoverage(union, "A");
    assert.strictEqual(covA.total, 5);
    assert.strictEqual(covA.hitCount, 1);
    const covD = configCoverage(union, "D");
    assert.strictEqual(covD.total, 7);
    assert.strictEqual(covD.hitCount, 3);
});

console.log(`\n${passed} passed, ${failed} failed`);
if (failed > 0) process.exit(1);
