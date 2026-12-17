// Stage 4.55 Part 4.3 (closing the loop): confirms the JS port (restDetectState4/5/9 in the
// experimental ensemble-code.js extension) produces IDENTICAL verdicts to the already-validated
// Python port (official_states_detector.py, 100% TP/FP/FN/TN parity vs native markers -- see
// data/rest_state_parity_validation.json) on the same 50-trace Arm A natural corpus.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const EXPERIMENTAL_JS = path.join(__dirname, "experimental_project", "meta-spec", "ensemble-code.js");
const EVAL_DIR = path.join(__dirname, "..");

function loadRestFunctions() {
    const source = fs.readFileSync(EXPERIMENTAL_JS, "utf8");
    const sandbox = { bp: { EventSet: function () { return { contains: function () { return false; } }; } }, console: console };
    vm.createContext(sandbox);
    const capture = "\n;this.__exports = {traceHasStateFeatureREST, STATE_FEATURES};";
    vm.runInContext(source + capture, sandbox, { filename: EXPERIMENTAL_JS });
    return sandbox.__exports;
}

function main() {
    const { traceHasStateFeatureREST, STATE_FEATURES } = loadRestFunctions();
    let total = 0, mismatches = [];
    for (let i = 1; i <= 5; i++) {
        const poolPath = path.join(EVAL_DIR, "stage4_51_complex_state_guided_generation", "data", "pools", "arm_a", `pool_${i}.json`);
        const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
        pool.forEach((trace, j) => {
            total++;
            STATE_FEATURES.forEach((feature) => {
                const jsVerdict = traceHasStateFeatureREST(trace, feature);
                // native marker ground truth, read directly here too (same as Python script)
                const native = trace.some((e) => e.data && e.data.lib === "Ctrl" && e.data.verb === "marker" && e.data.value === feature);
                if (jsVerdict !== native) {
                    mismatches.push({ pool: i, idx: j, feature, jsVerdict, native });
                }
            });
        });
    }
    console.log("n_traces=" + total, "mismatches=" + mismatches.length);
    if (mismatches.length) console.log(JSON.stringify(mismatches, null, 2));
    else console.log("JS REST port matches native markers EXACTLY on all 50 traces x 3 features = 150 checks.");
}

main();
