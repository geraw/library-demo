// Extracts per-trace state/CTD coverage AND a stable content hash (for matching a selected
// ensemble's traces back to their pool identity) from a raw provengo sample pool. Reuses the
// real production ensemble-code.js classification code via vm - no reimplementation.
// Usage: node extract_pool.js <raw-pool.json> <output.json>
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
  // Hash on name+verb/method/url/body/model.name only - excludes the huge serialized Rhino
  // callback blob some events carry, which is irrelevant to identity and would make hashing slow.
  const slim = trace.map(e => ({
    name: e.name,
    lib: e.data && e.data.lib, verb: e.data && e.data.verb, value: e.data && e.data.value,
    method: e.data && e.data.method, url: e.data && e.data.url, body: e.data && e.data.body,
    model: e.data && e.data.model
  }));
  return crypto.createHash("sha256").update(JSON.stringify(slim)).digest("hex");
}

const inFile = process.argv[2];
const outFile = process.argv[3];
if (!inFile || !outFile) {
  console.error("Usage: node extract_pool.js <raw-pool.json> <output.json>");
  process.exit(1);
}

const traces = JSON.parse(fs.readFileSync(inFile, "utf8"));
const perTrace = traces.map((trace, idx) => {
  const stateSet = new Set();
  for (const event of trace) {
    if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" &&
        sandbox.STATE_FEATURES_EXPORTED.indexOf(event.data.value) !== -1) {
      stateSet.add(event.data.value);
    }
  }
  const ctdHit = sandbox.ctdParameterCoverageDetails([trace]).hit;
  return {
    poolIndex: idx, hash: traceHash(trace),
    stateFeatures: Array.from(stateSet), ctdUnits: Array.from(ctdHit), numEvents: trace.length
  };
});

fs.writeFileSync(outFile, JSON.stringify({ poolSize: traces.length, traces: perTrace }, null, 2));
console.log("pool size:", traces.length, "- wrote", outFile);
console.log("per-trace state count range:", Math.min(...perTrace.map(t => t.stateFeatures.length)), "-", Math.max(...perTrace.map(t => t.stateFeatures.length)));
console.log("per-trace ctd count range:", Math.min(...perTrace.map(t => t.ctdUnits.length)), "-", Math.max(...perTrace.map(t => t.ctdUnits.length)));
