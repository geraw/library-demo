// Synthesizes 5-trace ensembles from dataset_pertrace.json by sampling trace-index combinations
// with a fixed, documented seed - no re-running provengo ensemble per candidate. Each ensemble's
// coverage is the union of its 5 traces' precomputed state-feature/CTD-unit sets (both already
// Set-based per trace, so within-ensemble duplicate occurrences never inflate anything here).
//
// Usage: node build_ensembles.js <seed> <count> <output.json>
const fs = require("fs");
const path = require("path");

const seed = parseInt(process.argv[2], 10);
const count = parseInt(process.argv[3], 10);
const outFile = process.argv[4];
if (!Number.isFinite(seed) || !Number.isFinite(count) || !outFile) {
  console.error("Usage: node build_ensembles.js <seed> <count> <output.json>");
  process.exit(1);
}

const dataset = JSON.parse(fs.readFileSync(path.join(__dirname, "dataset_pertrace.json"), "utf8"));
const N = dataset.length;
const ENSEMBLE_SIZE = 5;

// mulberry32 - small deterministic PRNG, documented by its seed alone.
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rng = mulberry32(seed);

function sampleFiveDistinct() {
  const picked = new Set();
  while (picked.size < ENSEMBLE_SIZE) {
    picked.add(Math.floor(rng() * N));
  }
  return Array.from(picked).sort((a, b) => a - b);
}

const seenCombos = new Set();
const ensembles = [];
let attempts = 0;
const MAX_ATTEMPTS = count * 50;
while (ensembles.length < count && attempts < MAX_ATTEMPTS) {
  attempts++;
  const traceIndices = sampleFiveDistinct();
  const key = traceIndices.join(",");
  if (seenCombos.has(key)) continue; // duplicate 5-subset - redraw, don't count twice
  seenCombos.add(key);

  const traces = traceIndices.map(i => dataset[i]);
  const stateUnion = new Set();
  const ctdUnion = new Set();
  const perFeatureTraceCount = {};
  for (const t of traces) {
    t.stateFeatures.forEach(f => {
      stateUnion.add(f);
      perFeatureTraceCount[f] = (perFeatureTraceCount[f] || 0) + 1;
    });
    t.ctdUnits.forEach(u => ctdUnion.add(u));
  }
  // Also record, per trace in the ensemble, how many state features / ctd units IT alone carries -
  // needed by hybrid/frequency formulas that look at per-trace richness, not just the union.
  const perTraceStateCount = traces.map(t => t.stateFeatures.length);
  const perTraceCtdCount = traces.map(t => t.ctdUnits.length);

  ensembles.push({
    ensembleId: ensembles.length,
    seed: seed,
    drawAttempt: attempts,
    traceIndices: traceIndices,
    stateFeaturesHit: Array.from(stateUnion).sort(),
    ctdUnitsHit: Array.from(ctdUnion).sort(),
    stateCoveragePct: (stateUnion.size / 5) * 100,
    ctdCoveragePct: (ctdUnion.size / 72) * 100,
    perFeatureTraceCount: perFeatureTraceCount,
    perTraceStateCount: perTraceStateCount,
    perTraceCtdCount: perTraceCtdCount
  });
}

if (ensembles.length < count) {
  console.error("WARNING: only generated " + ensembles.length + " distinct 5-subsets out of " +
    count + " requested after " + attempts + " attempts (pool may be too small for this many " +
    "distinct combinations).");
}

fs.writeFileSync(outFile, JSON.stringify({ seed, poolSize: N, requestedCount: count, actualCount: ensembles.length, ensembles }, null, 2));
console.log("seed:", seed, "pool size:", N, "ensembles generated:", ensembles.length, "(requested " + count + ")");
console.log("distinct 5-subsets seen:", seenCombos.size, "/ theoretical max possible with no repeats: all distinct by construction");
console.log("wrote:", outFile);
