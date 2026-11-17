// Investigation script: independently recompute combinedCoverageFunctionV3 (Node/V8) against
// the exact ensemble.json artifact produced by the real CLI run, to compare against the CLI's
// printed rank 51.923. Read-only: does not modify ensemble-code.js.
const vm = require("vm");
const fs = require("fs");
const path = require("path");

const SRC = path.join(__dirname, "..", "..", "ensemble-code.js");
const ENSEMBLE_PATH = path.join(__dirname, "..", "..", "..", "products", "run-source", "ensemble.json");

const sandbox = { console, NUMBER_OF_USERS: 4, NUMBER_OF_BOOKS: 4, bp: { EventSet: function (name, fn) { return { contains: fn }; } } };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });

const ensemble = JSON.parse(fs.readFileSync(ENSEMBLE_PATH, "utf8"));

console.log("ensemble traces:", ensemble.length, "events per trace:", ensemble.map(t => t.length));

const breakdown = sandbox.coverageBreakdownV3(ensemble);
console.log("coverageBreakdownV3:", JSON.stringify(breakdown, null, 2));

const combined = sandbox.combinedCoverageFunctionV3(ensemble);
console.log("combinedCoverageFunctionV3:", combined);

const stateHit = sandbox.distinctStateFeaturesHit(ensemble);
console.log("distinctStateFeaturesHit:", stateHit);

const ctdBreakdown = sandbox.ctdParameterCoverageBreakdown(ensemble);
console.log("ctdParameterCoverageBreakdown.unitsHit:", ctdBreakdown.unitsHit, "/ universeSize:", ctdBreakdown.universeSize);
console.log("outsideUniverse:", ctdBreakdown.outsideUniverse);

const ctdFn = sandbox.ctdParameterCoverageFunction(ensemble);
console.log("ctdParameterCoverageFunction raw:", ctdFn);
