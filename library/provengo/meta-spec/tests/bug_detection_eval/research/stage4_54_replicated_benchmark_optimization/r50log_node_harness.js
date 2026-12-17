// Stage 4.54 Part 5 / Arm B: invokes the REAL, unmodified ensemble-code.js ranking/CTD/State
// functions directly via Node's vm module -- the file itself is never edited or copied-with-
// changes; only read (fs.readFileSync) and evaluated in a sandboxed context. The file's only
// external dependency, `bp.EventSet(...)`, is used solely by the top-of-file GOALS/described()
// block (confirmed by grep: the only `bp.` reference in the whole file) which none of the R50 Log
// ranking/State/CTD functions below it call -- so a harmless stub is enough to let the real
// functions load and run unmodified.
//
// Usage: node r50log_node_harness.js <command> <args-json-file>
//   per_trace <traces.json>          -> [{index, stateFeaturesHit:[...], ctdUnitsHit:[...]}]
//   score_ensemble <ensemble.json>   -> {state, parameter, combined}
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ENSEMBLE_CODE_PATH = path.join(__dirname, "..", "..", "..", "..", "ensemble-code.js");

function loadRealFunctions() {
    const source = fs.readFileSync(ENSEMBLE_CODE_PATH, "utf8");
    const sandbox = {
        bp: { EventSet: function () { return { contains: function () { return false; } }; } },
        console: console,
    };
    vm.createContext(sandbox);
    // Append explicit captures so the sandbox's top-level `function` declarations (which don't
    // exist as `sandbox.xxx` properties by default inside vm.createContext) become readable.
    const capture = "\n;this.__exports = {" +
        ["traceHasStateFeature", "distinctStateFeaturesHit", "stateFeatureTraceCounts",
         "classifyCtdCombination", "ctdParameterCoverageFunction", "ctdParameterCoverageBreakdown",
         "r50LogCoverageBreakdown", "rankingFunction", "combinedCoverageFunctionV3",
         "STATE_FEATURES"].join(",") + "};";
    vm.runInContext(source + capture, sandbox, { filename: ENSEMBLE_CODE_PATH });
    return sandbox.__exports;
}

function main() {
    const [, , command, argPath] = process.argv;
    const fns = loadRealFunctions();
    const data = JSON.parse(fs.readFileSync(argPath, "utf8"));

    if (command === "per_trace") {
        const traces = data; // array of traces (each an array of events)
        const out = traces.map(function (trace, i) {
            const stateHits = fns.STATE_FEATURES.filter(function (f) { return fns.traceHasStateFeature(trace, f); });
            const ctdHits = new Set();
            for (const event of trace) {
                const combo = fns.classifyCtdCombination(event);
                if (combo !== null) ctdHits.add(combo);
            }
            return { index: i, stateFeaturesHit: stateHits, ctdUnitsHit: Array.from(ctdHits) };
        });
        console.log(JSON.stringify(out, null, 2));
    } else if (command === "score_ensemble") {
        const ensemble = data; // array of traces (the 5-trace candidate)
        const breakdown = fns.r50LogCoverageBreakdown(ensemble);
        const real_ranking_fn_score = fns.rankingFunction(ensemble);
        console.log(JSON.stringify({ breakdown, real_ranking_fn_score }, null, 2));
    } else {
        console.error("Unknown command:", command);
        process.exit(1);
    }
}

main();
