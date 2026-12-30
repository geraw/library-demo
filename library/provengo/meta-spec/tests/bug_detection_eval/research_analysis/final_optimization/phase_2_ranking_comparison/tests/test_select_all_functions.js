// Regression tests for src/select_all_functions.js. Since that script calls the REAL,
// unmodified ensemble-code.js ranking functions directly (not a hand reimplementation), there is
// no "does our reimplementation match the original" gap to test the way Phase 4's Python
// reimplementation of mink5 needed. These tests instead guard the two things that COULD silently
// break the sandbox-exposure mechanism itself: (1) the exposed functions must reproduce a known,
// previously-recorded-by-the-real-CLI score exactly, and (2) ensemble-code.js must remain
// byte-for-byte untouched by this phase's work.
"use strict";
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const { execSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const ENSEMBLE_CODE = path.resolve(ROOT, "../../../../../../ensemble-code.js");

function run(label, fn) {
    try { fn(); console.log(`PASS: ${label}`); }
    catch (e) { console.error(`FAIL: ${label}\n  ${e.message}`); process.exitCode = 1; }
}

// Test 1: ensemble-code.js is untouched (git diff empty for this path).
run("ensemble-code.js is unmodified (git diff empty)", () => {
    const out = execSync(`git diff -- "${ENSEMBLE_CODE}"`, { cwd: ROOT }).toString();
    assert.strictEqual(out.trim(), "", "git diff on ensemble-code.js is not empty");
});

// Test 2: mink5RankingFunction's real score on Phase 4 pool_0's recorded selection [0,1,7,8,9]
// must equal the score Phase 4 actually recorded from the real CLI (100.0, pool_0_select_A.json).
run("mink5 real score matches Phase 4's recorded CLI score on pool_0 selection", () => {
    const { execFileSync } = require("child_process");
    const poolPath = path.resolve(ROOT, "../../ranking_framework_v4/data/pools_v4/pool_0.json");
    const outDir = path.resolve(ROOT, "tmp_regression_check");
    execFileSync("node", [path.resolve(ROOT, "src/select_all_functions.js"), poolPath, outDir, "5"]);
    const mink5 = JSON.parse(fs.readFileSync(path.join(outDir, "select_mink5RankingFunction.json"), "utf8"));
    const recorded = JSON.parse(fs.readFileSync(
        path.resolve(ROOT, "../../ranking_framework_v4/data/pools_v4/pool_0_select_A.json"), "utf8"));
    assert.deepStrictEqual(mink5.selected_indices, recorded.selected_indices,
        `selected indices differ: ${JSON.stringify(mink5.selected_indices)} vs ${JSON.stringify(recorded.selected_indices)}`);
    assert.ok(Math.abs(mink5.score - recorded.score) < 1e-6,
        `score differs: ${mink5.score} vs ${recorded.score}`);
    fs.rmSync(outDir, { recursive: true, force: true });
});

// Test 3: combinedCoverageFunctionV3 and ws1BalancedRankingFunction must select IDENTICALLY on
// every pool (mathematical-equivalence regression guard -- if this ever fails, the two formulas
// have diverged, which would contradict Phase 1's CONFIRMED finding).
run("combinedCoverageFunctionV3 selection-identical to ws1Balanced on pool_0", () => {
    const outDir = path.resolve(ROOT, "tmp_regression_check2");
    const poolPath = path.resolve(ROOT, "../../ranking_framework_v4/data/pools_v4/pool_0.json");
    const { execFileSync } = require("child_process");
    execFileSync("node", [path.resolve(ROOT, "src/select_all_functions.js"), poolPath, outDir, "5"]);
    const a = JSON.parse(fs.readFileSync(path.join(outDir, "select_combinedCoverageFunctionV3.json"), "utf8"));
    const b = JSON.parse(fs.readFileSync(path.join(outDir, "select_ws1BalancedRankingFunction.json"), "utf8"));
    assert.deepStrictEqual(a.selected_indices, b.selected_indices);
    assert.strictEqual(a.score, b.score);
    assert.strictEqual(a.num_exact_ties, b.num_exact_ties);
    fs.rmSync(outDir, { recursive: true, force: true });
});

console.log(process.exitCode ? "\nSOME TESTS FAILED" : "\nALL TESTS PASSED");
