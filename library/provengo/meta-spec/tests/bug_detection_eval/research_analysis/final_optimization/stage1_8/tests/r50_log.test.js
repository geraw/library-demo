"use strict";

// Offline research-contract tests. This file never starts a SUT or a sampler.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createRequire } = require("node:module");
const { test } = require("node:test");

const fo = path.resolve(__dirname, "../..");
const selectFile = path.join(fo, "stage1_6/scripts/select.js");
const source = fs.readFileSync(selectFile, "utf8");
const boundary = "if (names.length!==12 || arms.length!==104";
const end = source.indexOf(boundary);
assert(end > 0 && source.indexOf(boundary, end + 1) === -1);
const env = { require: createRequire(selectFile), __dirname: path.dirname(selectFile), module: {} };
vm.runInNewContext(source.slice(0, end) + "\nmodule.exports={arms,score,selection};", env);
const { arms, score, selection } = env.module.exports;
const frozen = arms[42];
const features = [4, 5, 9];
const native = { bp: { EventSet: (name, contains) => ({ name, contains }) } };
vm.runInNewContext(fs.readFileSync(path.resolve(fo, "../../../../ensemble-code.js"), "utf8") +
    "\n;this.units=CTD_UNIVERSE;", native);
const universe = Array.from(native.units);
const allowed = new Set(universe);

function fixture(frequencies, covered) {
    return Array.from({ length: 5 }, (_, i) => ({
        states: Object.fromEntries(features.map((id, k) => [id, i < frequencies[k]])),
        units: universe.slice(0, covered),
    }));
}

function scoreAtTestBoundary(rows, weights = [1, 1, 1]) {
    // This is the proposed strict input contract, exercised only in the test
    // harness. The historical scorer was designed for prevalidated rows.
    if (!Array.isArray(rows) || rows.length !== 5 || !Array.isArray(weights)
        || weights.length !== 3 || !Array.from(weights).every(w => w === 1)) {
        throw new TypeError("Expected five traces and frozen unit weights");
    }
    const counts = Array(12).fill(0);
    const units = new Set();
    for (const row of rows) {
        if (!row || !row.states || !Array.isArray(row.units)) {
            throw new TypeError("Missing trace observations");
        }
        for (const id of features) {
            const hit = row.states[id];
            if (typeof hit !== "boolean") throw new TypeError("Missing or non-Boolean State observation");
            counts[id - 1] += Number(hit);
        }
        for (const unit of row.units) {
            if (!allowed.has(unit)) throw new TypeError("Unknown CTD unit");
            units.add(unit);
        }
    }
    return score(frozen, { counts, ctd: units.size / 26 });
}

function close(actual, expected) {
    assert(Math.abs(actual - expected) <= 1e-12, `Expected ${expected}, received ${actual}`);
}

test("frozen arm and actual CTD universe", () => {
    assert.equal(frozen.id, 43);
    assert.deepEqual(Array.from(frozen.set), features);
    assert.equal(frozen.stateShare, 0.5);
    assert.equal(frozen.architecture, "log");
    assert.equal(frozen.weights, undefined);
    assert.equal(universe.length, 26);
    assert.equal(allowed.size, 26);
});
test("both score endpoints", () => {
    close(scoreAtTestBoundary(fixture([0, 0, 0], 0)), 0);
    close(scoreAtTestBoundary(fixture([5, 5, 5], 26)), 100);
});
test("one State, and distinct per-State frequencies", () => {
    close(scoreAtTestBoundary(fixture([5, 0, 0], 0)), 50 / 3);
    close(scoreAtTestBoundary(fixture([1, 2, 5], 13)), 25 + 50 * Math.log(36) / Math.log(216));
});
test("CTD is a union and independent of State", () => {
    const rows = fixture([0, 0, 0], 13);
    close(scoreAtTestBoundary(rows), 25);
    rows[4].units = universe.slice(13);
    close(scoreAtTestBoundary(rows), 50);
    close(scoreAtTestBoundary(fixture([5, 5, 5], 0)), 50);
});
test("unselected States do not affect the State term", () => {
    const rows = fixture([1, 3, 4], 3);
    const before = scoreAtTestBoundary(rows);
    for (const row of rows) Object.assign(row.states, { 1: true, 8: true, 12: true });
    close(scoreAtTestBoundary(rows), before);
});
test("equal weights are invariant to permutations of State frequencies", () => {
    const expected = scoreAtTestBoundary(fixture([1, 3, 5], 17));
    close(scoreAtTestBoundary(fixture([5, 1, 3], 17)), expected);
    close(scoreAtTestBoundary(fixture([3, 5, 1], 17)), expected);
});
test("reject missing, unknown, and non-Boolean observations at boundary", () => {
    const rows = fixture([0, 0, 0], 0);
    delete rows[0].states[9];
    assert.throws(() => scoreAtTestBoundary(rows), TypeError);
    for (const invalid of [null, 0, "false"]) {
        rows[0].states[9] = invalid;
        assert.throws(() => scoreAtTestBoundary(rows), TypeError);
    }
    rows[0].states[9] = false;
    delete rows[1].units;
    assert.throws(() => scoreAtTestBoundary(rows), TypeError);
});
test("reject empty, short, sparse, and oversized input at boundary", () => {
    const correct = fixture([1, 1, 1], 3);
    for (const rows of [null, [], correct.slice(1), Array(5), [...correct, correct[0]]]) {
        assert.throws(() => scoreAtTestBoundary(rows), TypeError);
    }
});
test("reject invalid weights and out-of-universe coverage at boundary", () => {
    const rows = fixture([1, 1, 1], 3);
    for (const weights of [[0, 0, 0], [1, NaN, 1], [1, 1, Infinity], [1, -1, 1], [2, 1, 1], Array(3)]) {
        assert.throws(() => scoreAtTestBoundary(rows, weights), TypeError);
    }
    rows[0].units.push("not-a-CTD-unit");
    assert.throws(() => scoreAtTestBoundary(rows), TypeError);
});
test("identical statistics and deterministic original-slot tie break", () => {
    const a = fixture([1, 2, 3], 21);
    const b = a.slice().reverse();
    const top = scoreAtTestBoundary(a);
    close(scoreAtTestBoundary(a), top);
    close(scoreAtTestBoundary(b), top);
    const scores = Array(252).fill(0);
    scores[1] = top;
    scores[0] = top - 5e-13;
    for (let repeat = 0; repeat < 3; repeat++) {
        const result = selection(scores);
        assert.deepEqual(Array.from(result.indices), [0, 1, 2, 3, 4]);
        assert.equal(result.ties, 2);
    }
});
test("all 5,832 valid count and coverage combinations against independent reference", () => {
    let checked = 0;
    let maxError = 0;
    for (let a = 0; a <= 5; a++) for (let b = 0; b <= 5; b++) for (let c = 0; c <= 5; c++) {
        for (let u = 0; u <= 26; u++) {
            const expected = 50 * (Math.log((a + 1) * (b + 1) * (c + 1)) / Math.log(216) + u / 26);
            const actual = scoreAtTestBoundary(fixture([a, b, c], u));
            close(actual, expected);
            assert(actual >= 0 && actual <= 100);
            maxError = Math.max(maxError, Math.abs(actual - expected));
            checked++;
        }
    }
    assert.equal(checked, 5832);
    console.log(`synthetic combinations=${checked} max_absolute_error=${maxError}`);
});
test("historical raw scorer assumes valid inputs; malformed rows can yield NaN", () => {
    assert(Number.isNaN(score(frozen, { counts: [], ctd: 0 })));
    assert(Number.isNaN(score({ ...frozen, weights: [0, 0, 0] }, { counts: Array(12).fill(1), ctd: 0 })));
});
