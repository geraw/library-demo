// Unit tests for the 5 Phase 9 advanced State Feature evaluators. Covers, per the brief's
// section 4 requirement, for every feature: positive occurrence, negative occurrence, boundary
// conditions, multiple relevant entities, invalid/rejected operations, event ordering, duplicate
// events, missing prerequisites. Each test builds a synthetic trace (array of {data:{lib:"REST",
// method,url,parameters,expectedResponseCodes}}) and manually traces the expected outcome before
// asserting, per the brief's "compare against manually traced event sequences" instruction.
"use strict";
const assert = require("assert");
const { evaluateTrace, ADVANCED_FEATURES, LOOSE_FOR_REFERENCE_ONLY } = require("../src/advanced_feature_evaluator");

let passed = 0, failed = 0;
const failures = [];
function test(name, fn) {
    try {
        fn();
        passed++;
    } catch (e) {
        failed++;
        failures.push({ name, error: e.message });
    }
}

function rest(method, url, parameters, expectedResponseCodes) {
    return { data: { lib: "REST", method, url, parameters, expectedResponseCodes } };
}
const OK = [200];
const OK_201 = [201];
const REJECT = [409];
const REJECT_404 = [404];

function allFalseExcept(hit, trueKeys) {
    for (const f of ADVANCED_FEATURES.concat([LOOSE_FOR_REFERENCE_ONLY])) {
        const expected = trueKeys.includes(f);
        assert.strictEqual(hit[f], expected, `expected ${f}=${expected}, got ${hit[f]}`);
    }
}

// ============ DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD ============

test("DELETE_BLOCKED: positive occurrence (book blocked by loan+hold)", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD, true);
});

test("DELETE_BLOCKED: negative occurrence (loan only, no hold -> not blocked-by-both)", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD, false);
});

test("DELETE_BLOCKED: boundary - delete succeeds while both blockers held is impossible, must not fire", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/books/1", { id: 1 }, OK), // model would never emit this, but defend anyway
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD, false);
});

test("DELETE_BLOCKED: multiple entities - user-side blocked independently of book-side", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 2 }, OK_201),
        rest("DELETE", "http://x/users/1", { id: 1 }, REJECT),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD, true);
});

test("DELETE_BLOCKED: invalid/rejected op for unrelated reason (404) does not count as both-blocked signal", () => {
    const trace = [
        rest("DELETE", "http://x/books/99", { id: 99 }, REJECT_404),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD, false);
});

test("DELETE_BLOCKED: duplicate rejected deletes on same entity count once (boolean feature)", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD, true);
});

test("DELETE_BLOCKED: missing prerequisites (no loan, no hold at all) never fires", () => {
    const trace = [rest("DELETE", "http://x/books/1", { id: 1 }, REJECT)];
    const hit = evaluateTrace(trace);
    allFalseExcept(hit, []);
});

// ============ USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS ============

test("USER_MULTI_HOLDS: positive occurrence (1 user, 2 distinct books)", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 2 }, OK_201),
        rest("POST", "http://x/holds", { id: 2, userId: 1, bookId: 4 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS, true);
});

test("USER_MULTI_HOLDS: negative - 2 holds same book by same user does not count (not 'different books')", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 2 }, OK_201),
        rest("POST", "http://x/holds", { id: 2, userId: 1, bookId: 2 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS, false);
});

test("USER_MULTI_HOLDS: boundary - exactly 2 distinct books is the minimum positive case", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 3, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 2, userId: 3, bookId: 3 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS, true);
});

test("USER_MULTI_HOLDS: multiple entities - two different users each holding 2 books independently", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 2, userId: 2, bookId: 2 }, OK_201),
        rest("POST", "http://x/holds", { id: 3, userId: 1, bookId: 3 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS, true); // user 1 only
});

test("USER_MULTI_HOLDS: invalid/rejected hold request never creates a hold", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 2, userId: 1, bookId: 2 }, REJECT),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS, false);
});

test("USER_MULTI_HOLDS: event ordering - cancel first hold before second is created never fires", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/holds/1", { id: 1 }, OK),
        rest("POST", "http://x/holds", { id: 2, userId: 1, bookId: 2 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS, false);
});

test("USER_MULTI_HOLDS: missing prerequisites (single hold only) never fires", () => {
    const trace = [rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201)];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS, false);
});

// ============ HOLD_CREATED_WHILE_BOOK_ON_LOAN (+ sibling) ============

test("HOLD_WHILE_LOAN: positive - different user holds a book already on loan", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_ON_LOAN, true);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED, false);
});

test("HOLD_WHILE_LOAN: negative - same user holds own loaned book (LOAN_AND_HOLD_SAME_PAIR scope, excluded)", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_ON_LOAN, false);
});

test("HOLD_AVAILABLE_THEN_LOANED: positive - hold while free, book loaned later by different user", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/loans", { userId: 2, bookId: 1 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED, true);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_ON_LOAN, false);
});

test("HOLD_AVAILABLE_THEN_LOANED: negative - same user loans the book they hold (not a 'different user' resolution)", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED, false);
});

test("HOLD_AVAILABLE_THEN_LOANED: boundary/duplicate - counts once per hold instance, not once per later loan", () => {
    const trace = [
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/loans", { userId: 2, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/loans/0", { userId: 2, bookId: 1 }, OK),
        rest("POST", "http://x/loans", { userId: 3, bookId: 1 }, OK_201), // second resolution, must not double count
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED, true); // still true, boolean feature
});

test("HOLD_WHILE_LOAN/AVAILABLE: multiple entities - two books, one each ordering, both fire independently", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201), // while-on-loan on book1
        rest("POST", "http://x/holds", { id: 2, userId: 3, bookId: 2 }, OK_201), // while-free on book2
        rest("POST", "http://x/loans", { userId: 4, bookId: 2 }, OK_201), // resolves available-then-loaned
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_ON_LOAN, true);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED, true);
});

test("HOLD_WHILE_LOAN: invalid/rejected hold request never fires", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, REJECT),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_ON_LOAN, false);
});

test("HOLD_AVAILABLE_THEN_LOANED: missing prerequisite (hold never resolved by a loan) never fires", () => {
    const trace = [rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 1 }, OK_201)];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED, false);
});

// ============ ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT ============

test("STRICT_DELETE: positive - full reject(both)->reject(one)->succeed sequence", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT), // reject(both)
        rest("DELETE", "http://x/holds/1", { id: 1 }, OK), // remove hold -> one blocker left
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT), // reject(one remaining)
        rest("DELETE", "http://x/loans/0", { userId: 1, bookId: 1 }, OK), // remove loan -> none left
        rest("DELETE", "http://x/books/1", { id: 1 }, OK), // succeed
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT, true);
    assert.strictEqual(hit[LOOSE_FOR_REFERENCE_ONLY], true);
});

test("STRICT_DELETE: negative - LOOSE pattern without the intervening one-blocker rejection stays LOOSE-only", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT), // reject(both)
        rest("DELETE", "http://x/holds/1", { id: 1 }, OK),
        rest("DELETE", "http://x/loans/0", { userId: 1, bookId: 1 }, OK),
        rest("DELETE", "http://x/books/1", { id: 1 }, OK), // succeed, no intervening one-blocker rejection
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT, false);
    assert.strictEqual(hit[LOOSE_FOR_REFERENCE_ONLY], true);
});

test("STRICT_DELETE: boundary - a delete that never was blocked at all never fires either variant", () => {
    const trace = [rest("DELETE", "http://x/books/1", { id: 1 }, OK)];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT, false);
    assert.strictEqual(hit[LOOSE_FOR_REFERENCE_ONLY], false);
});

test("STRICT_DELETE: multiple entities - user-entity STRICT sequence fires independently of book-entity", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 1, bookId: 2 }, OK_201),
        rest("DELETE", "http://x/users/1", { id: 1 }, REJECT),
        rest("DELETE", "http://x/holds/1", { id: 1 }, OK),
        rest("DELETE", "http://x/users/1", { id: 1 }, REJECT),
        rest("DELETE", "http://x/loans/0", { userId: 1, bookId: 1 }, OK),
        rest("DELETE", "http://x/users/1", { id: 1 }, OK),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT, true);
});

test("STRICT_DELETE: duplicate events - repeated reject(both) before progressing does not break the sequence", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("POST", "http://x/holds", { id: 1, userId: 2, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT), // duplicate reject(both)
        rest("DELETE", "http://x/holds/1", { id: 1 }, OK),
        rest("DELETE", "http://x/books/1", { id: 1 }, REJECT),
        rest("DELETE", "http://x/loans/0", { userId: 1, bookId: 1 }, OK),
        rest("DELETE", "http://x/books/1", { id: 1 }, OK),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT, true);
});

test("STRICT_DELETE: invalid op (404 on nonexistent id) does not count as a both-blocked rejection", () => {
    const trace = [
        rest("DELETE", "http://x/books/99", { id: 99 }, REJECT_404),
        rest("DELETE", "http://x/books/99", { id: 99 }, REJECT_404),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT, false);
});

test("STRICT_DELETE: missing prerequisite - succeed with no prior rejection at all never fires", () => {
    const trace = [
        rest("POST", "http://x/loans", { userId: 1, bookId: 1 }, OK_201),
        rest("DELETE", "http://x/loans/0", { userId: 1, bookId: 1 }, OK),
        rest("DELETE", "http://x/books/1", { id: 1 }, OK),
    ];
    const hit = evaluateTrace(trace);
    assert.strictEqual(hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT, false);
});

// ============ cross-feature: empty trace ============
test("empty trace: all features false, no crash", () => {
    const hit = evaluateTrace([]);
    allFalseExcept(hit, []);
});

console.log(`\n${passed} passed, ${failed} failed`);
if (failed > 0) {
    for (const f of failures) console.log(`FAIL: ${f.name}\n  ${f.error}`);
    process.exit(1);
}
process.exit(0);
