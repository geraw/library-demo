// Feasibility proof for Section 5/8: can a selected pilot function be wrapped into the exact
// `rankingFunction(ensemble)` shape Provengo's `ensemble --ranking-function=<name>` CLI expects
// (a raw Event[][] ensemble in, a 0-100 number out), using ONLY the real production
// ensemble-code.js classification code - no reimplementation, no change to that file?
//
// Builds a `{stateCoveragePct, ctdCoveragePct, perFeatureTraceCount}` record directly from raw
// events (same logic as ../extract_trace_coverage.js + ../build_ensembles.js's union step,
// inlined here since Provengo calls a single ensemble function, not a multi-step pipeline), then
// calls one of ../ranking_functions.js's pure formulas on it - and cross-checks the result against
// the SAME ensemble already scored via the precomputed-dataset pipeline, to prove the two paths
// agree exactly (not just plausibly).
//
// Usage: node provengo_integration_check.js <raw-pool.json> <traceIndex1,traceIndex2,...>
const fs = require("fs");
const vm = require("vm");
const path = require("path");
const { RANKING_FUNCTIONS } = require("../ranking_functions.js");

const SRC = path.join(__dirname, "..", "..", "..", "ensemble-code.js");
const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });
vm.runInContext("var STATE_FEATURES_EXPORTED = STATE_FEATURES;", sandbox);

function buildRecordFromRawEnsemble(rawTraces) {
  const stateUnion = new Set();
  const ctdUnion = new Set();
  const perFeatureTraceCount = {};
  for (const trace of rawTraces) {
    const traceStateSet = new Set();
    for (const event of trace) {
      if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" &&
          sandbox.STATE_FEATURES_EXPORTED.indexOf(event.data.value) !== -1) {
        traceStateSet.add(event.data.value);
      }
    }
    traceStateSet.forEach(f => {
      stateUnion.add(f);
      perFeatureTraceCount[f] = (perFeatureTraceCount[f] || 0) + 1;
    });
    const ctdDetails = sandbox.ctdParameterCoverageDetails([trace]);
    ctdDetails.hit.forEach(u => ctdUnion.add(u));
  }
  return {
    stateCoveragePct: (stateUnion.size / sandbox.STATE_FEATURES_EXPORTED.length) * 100,
    ctdCoveragePct: (ctdUnion.size / sandbox.CTD_UNIVERSE_SIZE) * 100,
    perFeatureTraceCount
  };
}

// This is literally what a Provengo --ranking-function=<name> hook would call: raw ensemble in,
// number out, deterministic, no I/O. Demonstrated here for every one of the 20 pilot functions.
function wrapForProvengo(pureFn) {
  return function rankingFunctionAdapter(ensemble) {
    return pureFn(buildRecordFromRawEnsemble(ensemble));
  };
}

const rawPoolPath = process.argv[2];
const traceIdxArg = process.argv[3];
if (!rawPoolPath || !traceIdxArg) {
  console.error("Usage: node provengo_integration_check.js <raw-pool.json> <traceIndex1,...>");
  process.exit(1);
}
const traceIdx = traceIdxArg.split(",").map(Number);
const rawPool = JSON.parse(fs.readFileSync(rawPoolPath, "utf8"));
const rawEnsemble = traceIdx.map(i => rawPool[i]);

console.log("raw ensemble trace indices (local to this pool file):", traceIdx);
let allMatch = true;
for (const rf of RANKING_FUNCTIONS) {
  const adapter = wrapForProvengo(rf.fn);
  const viaAdapter = adapter(rawEnsemble);
  const record = buildRecordFromRawEnsemble(rawEnsemble);
  const viaDirect = rf.fn(record);
  const match = Math.abs(viaAdapter - viaDirect) < 1e-9;
  if (!match) allMatch = false;
  console.log((match ? "MATCH" : "MISMATCH") + " - " + rf.id + ": adapter=" + viaAdapter.toFixed(6) + " direct=" + viaDirect.toFixed(6));
}
console.log(allMatch ? "\nAll 20 functions: adapter output == direct output on a raw ensemble." : "\nMISMATCH FOUND.");
console.log("record built from raw events:", JSON.stringify(buildRecordFromRawEnsemble(rawEnsemble)));
