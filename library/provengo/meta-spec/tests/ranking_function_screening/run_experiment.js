// Scores every ensemble in ensembles.json with all 20 ranking_functions.js candidates. Writes:
//   scores.csv            - ensembleId + one column per function
//   ensemble_coverage.csv - ensembleId, traceIndices, stateCoveragePct, ctdCoveragePct, stateFeaturesHit, ctdUnitsHitCount
// Usage: node run_experiment.js
const fs = require("fs");
const path = require("path");
const { RANKING_FUNCTIONS } = require("./ranking_functions.js");

const data = JSON.parse(fs.readFileSync(path.join(__dirname, "ensembles.json"), "utf8"));
const ensembles = data.ensembles;

const header = ["ensembleId"].concat(RANKING_FUNCTIONS.map(rf => rf.id));
const rows = [header.join(",")];
for (const e of ensembles) {
  const row = [e.ensembleId].concat(RANKING_FUNCTIONS.map(rf => rf.fn(e).toFixed(6)));
  rows.push(row.join(","));
}
fs.writeFileSync(path.join(__dirname, "scores.csv"), rows.join("\n") + "\n");

const covHeader = ["ensembleId", "traceIndices", "stateCoveragePct", "ctdCoveragePct", "stateFeaturesHitCount", "ctdUnitsHitCount", "stateFeaturesHit"];
const covRows = [covHeader.join(",")];
for (const e of ensembles) {
  covRows.push([
    e.ensembleId,
    '"' + e.traceIndices.join(";") + '"',
    e.stateCoveragePct.toFixed(4),
    e.ctdCoveragePct.toFixed(4),
    e.stateFeaturesHit.length,
    e.ctdUnitsHit.length,
    '"' + e.stateFeaturesHit.join(";") + '"'
  ].join(","));
}
fs.writeFileSync(path.join(__dirname, "ensemble_coverage.csv"), covRows.join("\n") + "\n");

console.log("scored", ensembles.length, "ensembles with", RANKING_FUNCTIONS.length, "functions");
console.log("wrote scores.csv and ensemble_coverage.csv");
