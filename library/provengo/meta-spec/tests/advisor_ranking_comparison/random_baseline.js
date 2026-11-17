// Offline random-selection baseline from the SAME pool extract.js produced (no new Provengo
// execution needed - reuses the already-extracted per-trace state/CTD sets). Draws N random
// distinct 5-trace subsets, scores each with the pilot's pure formulas
// (ranking_function_screening/ranking_functions.js, unmodified), reports the mean/max per
// function - the optimizer-vs-random comparison (Step 5 Q7) uses this as the "no optimization"
// reference point for the SAME pool a repetition's real `provengo ensemble` runs used.
// Usage: node random_baseline.js <pool-extract.json> <seed> <numDraws> <output.json>
const fs = require("fs");
const path = require("path");
const { RANKING_FUNCTIONS } = require("../ranking_function_screening/ranking_functions.js");

const poolFile = process.argv[2];
const seed = parseInt(process.argv[3], 10);
const numDraws = parseInt(process.argv[4], 10);
const outFile = process.argv[5];

const pool = JSON.parse(fs.readFileSync(poolFile, "utf8")).traces;
const N = pool.length;

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rng = mulberry32(seed);
function drawFive() {
  const picked = new Set();
  while (picked.size < 5) picked.add(Math.floor(rng() * N));
  return Array.from(picked);
}

const draws = [];
for (let d = 0; d < numDraws; d++) {
  const idx = drawFive();
  const traces = idx.map(i => pool[i]);
  const stateUnion = new Set();
  const ctdUnion = new Set();
  const perFeatureTraceCount = {};
  for (const t of traces) {
    t.stateFeatures.forEach(f => { stateUnion.add(f); perFeatureTraceCount[f] = (perFeatureTraceCount[f] || 0) + 1; });
    t.ctdUnits.forEach(u => ctdUnion.add(u));
  }
  const record = { stateCoveragePct: (stateUnion.size / 5) * 100, ctdCoveragePct: (ctdUnion.size / 72) * 100, perFeatureTraceCount };
  const scores = {};
  for (const rf of RANKING_FUNCTIONS) scores[rf.id] = rf.fn(record);
  draws.push({ traceIndices: idx, scores });
}

const funcIds = RANKING_FUNCTIONS.map(rf => rf.id);
const summary = {};
for (const id of funcIds) {
  const vals = draws.map(d => d.scores[id]);
  summary[id] = {
    mean: vals.reduce((a, b) => a + b, 0) / vals.length,
    max: Math.max(...vals),
    min: Math.min(...vals)
  };
}

fs.writeFileSync(outFile, JSON.stringify({ seed, numDraws, poolSize: N, summary, draws }, null, 2));
console.log("random baseline (" + numDraws + " draws, seed " + seed + "):");
for (const id of funcIds) console.log("  " + id + ": mean=" + summary[id].mean.toFixed(2) + " max=" + summary[id].max.toFixed(2));
console.log("wrote:", outFile);
