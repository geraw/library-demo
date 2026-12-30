"use strict";

const {test} = require("node:test");
const assert = require("node:assert/strict");
const {STATE_ID, assessTrace} = require("./lifecycle_state");

function event(method, path, status, parameters = {}) {
    return {data: {lib: "REST", method, url: "http://localhost/" + path,
        expectedResponseCodes: [status], parameters}};
}

const hold = (id, userId, bookId) => event("POST", "holds", 201, {id, userId, bookId});
const del = (status, path) => event("DELETE", path, status);
const reject = del(400, "books/1");
const release1 = del(200, "holds/1");
const release2 = del(200, "holds/2");
const permitted = del(200, "books/1");
const base = [hold(1, 1, 1), hold(2, 2, 1), reject, release1, reject, release2, permitted];
const replaced = (index, event) => base.map((original, i) => i === index ? event : original);

test("book lifecycle records exact event identities", () => {
    assert.equal(STATE_ID, 21);
    assert.deepEqual(assessTrace(base), [
        {key: "books:1", start: 2, releases: [3, 5], intermediate: 4, end: 6},
    ]);
});

test("user lifecycle can span books", () => {
    const denied = del(400, "users/1");
    const trace = [hold(1, 1, 1), hold(2, 1, 2), denied, release1, denied,
        release2, del(200, "users/1")];
    assert.equal(assessTrace(trace)[0].key, "users:1");
});

test("failed release does not remove a blocker", () => {
    assert.deepEqual(assessTrace(replaced(3, del(400, "holds/1"))), []);
});
test("missing intermediate rejection leaves the lifecycle unwitnessed", () => {
    assert.deepEqual(assessTrace(base.filter((_, i) => i !== 4)), []);
});
test("a user with the same numeric ID cannot supply the intermediate rejection", () => {
    assert.deepEqual(assessTrace(replaced(4, del(400, "users/1"))), []);
});
test("missing final release leaves a blocker", () => {
    assert.deepEqual(assessTrace(base.filter((_, i) => i !== 5)), []);
});
test("new blocker resets the original lifecycle", () => {
    const trace = [...base.slice(0, 4), hold(3, 3, 1), reject, release2,
        del(200, "holds/3"), permitted];
    assert.deepEqual(assessTrace(trace), []);
});
test("unrelated relationships may interleave", () => {
    assert.equal(assessTrace([...base.slice(0, 4), hold(3, 3, 2), ...base.slice(4)]).length, 1);
});
test("final deletion must target the same entity", () => {
    assert.deepEqual(assessTrace(replaced(6, del(200, "books/2"))), []);
});
test("encoded typed placeholders resolve to the same symbolic identity", () => {
    const trace = base.map((event, i) => [2, 4, 6].includes(i)
        ? del(i === 6 ? 200 : 400, "books/%40%7BBOOK1%7D") : event);
    assert.equal(assessTrace(trace)[0].key, "books:1");
});
test("a loan and a hold can form the initial blocker set", () => {
    const trace = [event("POST", "loans", 201, {userId: 3, bookId: 1}), base[1],
        reject, del(200, "loans/3/1"), reject, release2, permitted];
    assert.equal(assessTrace(trace).length, 1);
});

