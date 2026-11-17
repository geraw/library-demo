// Extracts coverage facts + per-trace content hashes from a REAL `provengo ensemble` output file
// (array of selected traces), matches each selected trace back to its pool identity by hash
// against extract_pool.js's output, and scores the selected ensemble with all 7 pilot functions
// plus the production default - all via the real, unmodified ensemble-code.js.
// Usage: node extract_selected.js <ensemble-output.json> <pool-extract.json> <output.json>
const fs = require("fs");
const vm = require("vm");
const path = require("path");
const crypto = require("crypto");

const SRC = path.join(__dirname, "..", "..", "ensemble-code.js");
const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });
vm.runInContext("var STATE_FEATURES_EXPORTED = STATE_FEATURES;", sandbox);

function traceHash(trace) {
  const slim = trace.map(e => ({
    name: e.name,
    lib: e.data && e.data.lib, verb: e.data && e.data.verb, value: e.data && e.data.value,
    method: e.data && e.data.method, url: e.data && e.data.url, body: e.data && e.data.body,
    model: e.data && e.data.model
  }));
  return crypto.createHash("sha256").update(JSON.stringify(slim)).digest("hex");
}

const ensembleFile = process.argv[2];
const poolExtractFile = process.argv[3];
const outFile = process.argv[4];
if (!ensembleFile || !poolExtractFile || !outFile) {
  console.error("Usage: node extract_selected.js <ensemble-output.json> <pool-extract.json> <output.json>");
  process.exit(1);
}

const ensemble = JSON.parse(fs.readFileSync(ensembleFile, "utf8"));
const poolExtract = JSON.parse(fs.readFileSync(poolExtractFile, "utf8"));
const hashToPoolIndex = {};
for (const t of poolExtract.traces) hashToPoolIndex[t.hash] = t.poolIndex;

const selectedHashes = ensemble.map(traceHash);
const poolIndices = selectedHashes.map(h => (h in hashToPoolIndex ? hashToPoolIndex[h] : null));
if (poolIndices.some(i => i === null)) {
  console.error("WARNING: " + poolIndices.filter(i => i === null).length + " selected trace(s) did not match any pool-extract hash.");
}

const ALL_FUNCS = [
  "ws1BalancedRankingFunction", "mink2RankingFunction", "mink3RankingFunction", "mink5RankingFunction",
  "iw2ProfileBRankingFunction", "hy2ProfileBLinearRankingFunction", "hy3ProfileALogRankingFunction",
  "combinedCoverageFunctionV3"
];
const scores = {};
for (const name of ALL_FUNCS) scores[name] = sandbox[name](ensemble);

const record = sandbox.pilotObservationRecord(ensemble);
const stateUnion = new Set();
for (const trace of ensemble) {
  for (const event of trace) {
    if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" &&
        sandbox.STATE_FEATURES_EXPORTED.indexOf(event.data.value) !== -1) {
      stateUnion.add(event.data.value);
    }
  }
}
const ctdHit = sandbox.ctdParameterCoverageDetails(ensemble).hit;

fs.writeFileSync(outFile, JSON.stringify({
  selectedHashes, selectedPoolIndices: poolIndices,
  stateFeaturesHit: Array.from(stateUnion).sort(),
  stateCoveragePct: (stateUnion.size / sandbox.STATE_FEATURES_EXPORTED.length) * 100,
  ctdUnitsHitCount: ctdHit.size,
  ctdCoveragePct: (ctdHit.size / sandbox.CTD_UNIVERSE_SIZE) * 100,
  perFeatureTraceCount: record.perFeatureTraceCount,
  // Pure state-side MIN-k values (0-100, before blending with CTD) - distinct from the full
  // combined ranking scores below, isolates how "deep"/redundant state coverage was.
  minKStateOnly: {
    mink2: sandbox.pilotMinKState(record, 2) * 100,
    mink3: sandbox.pilotMinKState(record, 3) * 100,
    mink5: sandbox.pilotMinKState(record, 5) * 100
  },
  scores
}, null, 2));
console.log("selected pool indices:", poolIndices);
console.log("state coverage:", (stateUnion.size / 5 * 100).toFixed(2) + "%", "ctd coverage:", (ctdHit.size / 72 * 100).toFixed(2) + "%");
console.log("scores:", JSON.stringify(scores));
console.log("wrote:", outFile);
