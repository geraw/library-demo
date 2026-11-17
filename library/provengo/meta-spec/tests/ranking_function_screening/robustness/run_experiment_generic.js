// Generalized version of ../run_experiment.js: scores an arbitrary ensembles.json (any ensemble
// size / trace subset) with the SAME 20 ranking_functions.js used by the original pilot - no
// reimplementation. Usage: node run_experiment_generic.js <ensembles.json> <output-prefix>
const fs = require("fs");
const path = require("path");
const { RANKING_FUNCTIONS } = require("../ranking_functions.js");

const inFile = process.argv[2];
const outPrefix = process.argv[3];
if (!inFile || !outPrefix) {
  console.error("Usage: node run_experiment_generic.js <ensembles.json> <output-prefix>");
  process.exit(1);
}

const data = JSON.parse(fs.readFileSync(inFile, "utf8"));
const ensembles = data.ensembles;

const header = ["ensembleId"].concat(RANKING_FUNCTIONS.map(rf => rf.id));
const rows = [header.join(",")];
for (const e of ensembles) {
  const row = [e.ensembleId].concat(RANKING_FUNCTIONS.map(rf => rf.fn(e).toFixed(6)));
  rows.push(row.join(","));
}
fs.writeFileSync(outPrefix + "_scores.csv", rows.join("\n") + "\n");

const covHeader = ["ensembleId", "ensembleSize", "traceIndices", "stateCoveragePct", "ctdCoveragePct", "stateFeaturesHitCount", "ctdUnitsHitCount"];
const covRows = [covHeader.join(",")];
for (const e of ensembles) {
  covRows.push([
    e.ensembleId, e.ensembleSize || data.ensembleSize || e.traceIndices.length,
    '"' + e.traceIndices.join(";") + '"',
    e.stateCoveragePct.toFixed(4), e.ctdCoveragePct.toFixed(4),
    e.stateFeaturesHit.length, e.ctdUnitsHit.length
  ].join(","));
}
fs.writeFileSync(outPrefix + "_coverage.csv", covRows.join("\n") + "\n");

console.log("scored", ensembles.length, "ensembles (size " + (data.ensembleSize || "?") + ") with", RANKING_FUNCTIONS.length, "functions");
console.log("wrote:", outPrefix + "_scores.csv", outPrefix + "_coverage.csv");
