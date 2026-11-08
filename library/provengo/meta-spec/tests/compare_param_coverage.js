// Phase 6 real-data comparison: old parameterCoverageFunction vs new
// requestOutcomeCoverageFunction, old combinedCoverageFunction vs new combinedCoverageFunctionV2,
// on the SAME real, freshly-generated 10-trace pool (products/paramcov_sample10.json).
// Exhaustively enumerates all C(10,5)=252 five-trace ensembles locally in Node (fast, no Java
// heap risk - the project's own established pattern for exact tie-tier/discrimination analysis).
// Run with: node compare_param_coverage.js <sample.json>
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const SRC = path.join(__dirname, "..", "ensemble-code.js");
const samplePath = process.argv[2];
if (!samplePath) { console.error("usage: node compare_param_coverage.js <sample.json>"); process.exit(1); }

const sandbox = { console, NUMBER_OF_USERS: 4, NUMBER_OF_BOOKS: 4 };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });

const raw = JSON.parse(fs.readFileSync(samplePath, "utf8"));
// Provengo sample files are an array of {events:[...]} (or similar) - normalize to arrays of events.
const traces = (Array.isArray(raw) ? raw : raw.samples || raw.scenarios || raw.traces || [])
    .map(function (t) { return Array.isArray(t) ? t : (t.events || t.trace || t); });
console.log("Loaded " + traces.length + " traces from " + samplePath);

function combinations(n, k) {
    const result = [];
    const combo = [];
    function helper(start) {
        if (combo.length === k) { result.push(combo.slice()); return; }
        for (let i = start; i < n; i++) { combo.push(i); helper(i + 1); combo.pop(); }
    }
    helper(0);
    return result;
}

const n = traces.length;
const k = 5;
const idxCombos = combinations(n, k);
console.log("Enumerating all C(" + n + "," + k + ")=" + idxCombos.length + " ensembles...");

// ---- Whole-pool (union of all n traces) scores, for reference ----
console.log("\n=== Whole-pool (all " + n + " traces as one ensemble) scores ===");
console.log("rankingFunction (State):          " + sandbox.rankingFunction([traces.length ? traces : []].flat ? traces : traces));
const poolEnsemble = traces;
console.log("rankingFunction (State):          " + sandbox.rankingFunction(poolEnsemble).toFixed(3));
console.log("parameterCoverageFunction (OLD):  " + sandbox.parameterCoverageFunction(poolEnsemble).toFixed(3));
console.log("requestOutcomeCoverageFunction(NEW): " + sandbox.requestOutcomeCoverageFunction(poolEnsemble).toFixed(3));
console.log("combinedCoverageFunction (OLD):   " + sandbox.combinedCoverageFunction(poolEnsemble).toFixed(3));
console.log("combinedCoverageFunctionV2 (NEW): " + sandbox.combinedCoverageFunctionV2(poolEnsemble).toFixed(3));

const oldDetails = sandbox.parameterCoverageDetails(poolEnsemble);
const newUnits = sandbox.requestOutcomeCoverageDetails(poolEnsemble);
console.log("\nOld metric's distinct units hit (loan pairs): " + oldDetails.loanPairs.size + "/16, (hold pairs): " + oldDetails.holdPairs.size + "/16, out-of-range: " + oldDetails.outOfRangePairs.size);
console.log("New metric's distinct units hit (" + newUnits.size + "/24): " + Array.from(newUnits).sort().join(", "));

// ---- Exhaustive per-ensemble scoring ----
let oldScores = [], newScores = [];
let oldMax = -1, newMax = -1;
for (const combo of idxCombos) {
    const ensemble = combo.map(function (i) { return traces[i]; });
    const oldS = sandbox.parameterCoverageFunction(ensemble);
    const newS = sandbox.requestOutcomeCoverageFunction(ensemble);
    oldScores.push(oldS);
    newScores.push(newS);
    if (oldS > oldMax) oldMax = oldS;
    if (newS > newMax) newMax = newS;
}

const oldTopTierSize = oldScores.filter(function (s) { return Math.abs(s - oldMax) < 1e-9; }).length;
const newTopTierSize = newScores.filter(function (s) { return Math.abs(s - newMax) < 1e-9; }).length;

console.log("\n=== Exhaustive 5-trace ensemble analysis (" + idxCombos.length + " ensembles) ===");
console.log("OLD parameterCoverageFunction: max=" + oldMax.toFixed(3) + ", top-tied-tier size=" + oldTopTierSize + "/" + idxCombos.length + " (" + (100 * oldTopTierSize / idxCombos.length).toFixed(1) + "%)");
console.log("NEW requestOutcomeCoverageFunction: max=" + newMax.toFixed(3) + ", top-tied-tier size=" + newTopTierSize + "/" + idxCombos.length + " (" + (100 * newTopTierSize / idxCombos.length).toFixed(1) + "%)");

// Distinct-value counts (discrimination: how many different score VALUES does each metric
// actually produce across all 252 ensembles - a metric that only ever returns 2-3 distinct
// values is barely discriminating regardless of its universe size).
const oldDistinctVals = new Set(oldScores.map(function (s) { return s.toFixed(6); })).size;
const newDistinctVals = new Set(newScores.map(function (s) { return s.toFixed(6); })).size;
console.log("OLD distinct score values across all ensembles: " + oldDistinctVals);
console.log("NEW distinct score values across all ensembles: " + newDistinctVals);

// Does the ensemble selected by maximizing OLD also maximize NEW, and vice versa? (ranking
// difference - does the new metric pick a DIFFERENT ensemble than the old one would?)
let bestOldIdx = -1, bestNewIdx = -1;
for (let i = 0; i < idxCombos.length; i++) {
    if (Math.abs(oldScores[i] - oldMax) < 1e-9 && bestOldIdx === -1) bestOldIdx = i;
    if (Math.abs(newScores[i] - newMax) < 1e-9 && bestNewIdx === -1) bestNewIdx = i;
}
console.log("\nFirst (deterministic-tiebreak) old-optimal ensemble (trace indices): " + idxCombos[bestOldIdx]);
console.log("  -> its OLD score: " + oldScores[bestOldIdx].toFixed(3) + ", its NEW score: " + newScores[bestOldIdx].toFixed(3) + " (NEW max is " + newMax.toFixed(3) + ")");
console.log("First (deterministic-tiebreak) new-optimal ensemble (trace indices): " + idxCombos[bestNewIdx]);
console.log("  -> its NEW score: " + newScores[bestNewIdx].toFixed(3) + ", its OLD score: " + oldScores[bestNewIdx].toFixed(3) + " (OLD max is " + oldMax.toFixed(3) + ")");
console.log("Same ensemble chosen by both metrics' first-tiebreak pick? " + (JSON.stringify(idxCombos[bestOldIdx]) === JSON.stringify(idxCombos[bestNewIdx])));

// Pearson correlation between old and new scores across all 252 ensembles.
function pearson(a, b) {
    const n = a.length;
    const meanA = a.reduce(function (x, y) { return x + y; }, 0) / n;
    const meanB = b.reduce(function (x, y) { return x + y; }, 0) / n;
    let num = 0, denA = 0, denB = 0;
    for (let i = 0; i < n; i++) {
        const da = a[i] - meanA, db = b[i] - meanB;
        num += da * db; denA += da * da; denB += db * db;
    }
    return num / Math.sqrt(denA * denB);
}
console.log("\nPearson correlation (old score, new score) across all " + idxCombos.length + " ensembles: " + pearson(oldScores, newScores).toFixed(4));

console.log("\nDone.");
