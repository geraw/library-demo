// Stage 4.51 section 9: loads the OFFICIAL, UNMODIFIED ensemble-code.js into a vm sandbox
// (read-only require via vm.Script -- this file never edits ensemble-code.js) and calls its
// real exported-by-name functions (stateCoverageLogScore, ctdParameterCoverageFunction,
// combinedCoverageFunctionV3) directly on a given trace pool, so the "baseline R50 Log" side
// of every comparison in this stage is the actual production function, not a reimplementation.
"use strict";
const fs = require("fs");
const vm = require("vm");

const [, , ensembleCodePath, poolPath] = process.argv;

const code = fs.readFileSync(ensembleCodePath, "utf8");
// `bp` is Provengo's real runtime global, normally injected by the Rhino engine. Outside that
// engine (here) we only need the dead, module-top-level `GOALS = [described(...), ...]`
// construction (see MERGE_RECONCILIATION_REPORT.md: GOALS/countMetGoals is unused by the R50
// Log functions below it) to not throw at load time -- its actual contents are never read by
// stateCoverageLogScore/ctdParameterCoverageFunction/combinedCoverageFunctionV3.
const sandbox = {
    bp: { EventSet: function (name, fn) { return { name: name, contains: fn }; } },
};
vm.createContext(sandbox);
vm.runInContext(code, sandbox, { filename: ensembleCodePath });

const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
// Each trace stored as a flat list of events; ensemble-code.js's `Event[][]` ensemble shape is
// exactly "pool" as loaded (an array of traces, each trace an array of events) -- no reshaping.
const state = sandbox.stateCoverageLogScore(pool);
const parameter = sandbox.ctdParameterCoverageFunction(pool) / 100;
const combined = sandbox.combinedCoverageFunctionV3(pool);

console.log(JSON.stringify({ state, parameter, combined }));
