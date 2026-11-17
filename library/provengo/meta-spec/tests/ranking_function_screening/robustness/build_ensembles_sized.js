// Generalizes ../build_ensembles.js to (a) any ensemble size, (b) an optional trace-index subset
// of ../dataset_pertrace.json (for the dataset-stability study). Same mulberry32 PRNG, same
// union-of-precomputed-sets logic, same output shape as the original pilot's ensembles.json, plus
// an explicit "ensembleSize" field. Never touches ../dataset_pertrace.json or ../build_ensembles.js.
//
// Usage: node build_ensembles_sized.js <seed> <count> <ensembleSize> <output.json> [traceIndicesCsv]
// traceIndicesCsv: optional comma-separated list of global trace indices to draw from (default:
// all 40). Used by the dataset-stability study to restrict to one pool's 10 traces, etc.
const fs = require("fs");
const path = require("path");

const seed = parseInt(process.argv[2], 10);
const count = parseInt(process.argv[3], 10);
const ensembleSize = parseInt(process.argv[4], 10);
const outFile = process.argv[5];
const subsetArg = process.argv[6];
if (!Number.isFinite(seed) || !Number.isFinite(count) || !Number.isFinite(ensembleSize) || !outFile) {
  console.error("Usage: node build_ensembles_sized.js <seed> <count> <ensembleSize> <output.json> [traceIndicesCsv]");
  process.exit(1);
}

const dataset = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "dataset_pertrace.json"), "utf8"));
const STATE_UNIVERSE_SIZE = 5; // fixed STATE_FEATURES universe size - independent of ensembleSize
const CTD_UNIVERSE_SIZE = 72;  // fixed CTD universe size - independent of ensembleSize

const pool = subsetArg ? subsetArg.split(",").map(Number) : dataset.map(t => t.globalIndex);
const poolTraces = pool.map(i => dataset[i]);
const N = pool.length;
if (ensembleSize > N) {
  console.error("ensembleSize (" + ensembleSize + ") exceeds pool size (" + N + ")");
  process.exit(1);
}

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rng = mulberry32(seed);

function sampleDistinct(size) {
  const picked = new Set();
  while (picked.size < size) picked.add(Math.floor(rng() * N));
  return Array.from(picked).sort((a, b) => a - b);
}

const seenCombos = new Set();
const ensembles = [];
let attempts = 0;
const MAX_ATTEMPTS = count * 50;
while (ensembles.length < count && attempts < MAX_ATTEMPTS) {
  attempts++;
  const localIdx = sampleDistinct(ensembleSize);
  const key = localIdx.join(",");
  if (seenCombos.has(key)) continue;
  seenCombos.add(key);

  const traceIndices = localIdx.map(li => pool[li]); // map back to global trace indices
  const traces = localIdx.map(li => poolTraces[li]);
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
  const perTraceStateCount = traces.map(t => t.stateFeatures.length);
  const perTraceCtdCount = traces.map(t => t.ctdUnits.length);

  ensembles.push({
    ensembleId: ensembles.length,
    seed, drawAttempt: attempts, ensembleSize,
    traceIndices,
    stateFeaturesHit: Array.from(stateUnion).sort(),
    ctdUnitsHit: Array.from(ctdUnion).sort(),
    stateCoveragePct: (stateUnion.size / STATE_UNIVERSE_SIZE) * 100,
    ctdCoveragePct: (ctdUnion.size / CTD_UNIVERSE_SIZE) * 100,
    perFeatureTraceCount,
    perTraceStateCount,
    perTraceCtdCount
  });
}

if (ensembles.length < count) {
  console.error("WARNING: only " + ensembles.length + "/" + count + " distinct " + ensembleSize +
    "-subsets after " + attempts + " attempts (pool size " + N + ").");
}

fs.writeFileSync(outFile, JSON.stringify({
  seed, poolSize: N, poolTraceIndices: pool, ensembleSize, requestedCount: count,
  actualCount: ensembles.length, ensembles
}, null, 2));
console.log("seed:", seed, "pool size:", N, "ensembleSize:", ensembleSize,
  "ensembles generated:", ensembles.length, "(requested " + count + ")");
console.log("wrote:", outFile);
