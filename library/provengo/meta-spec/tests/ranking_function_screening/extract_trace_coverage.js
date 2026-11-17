// Loads the real production ensemble-code.js (via vm, same pattern as ../ensemble-code.test.js /
// ../ctd-parameter-coverage.test.js) and, for a provengo `sample` output file (array of traces,
// each an array of events), computes each trace's state-feature set and CTD-unit set using the
// REAL production classification logic - never reimplemented here.
//
// Usage: node extract_trace_coverage.js <input-samples.json> <output-prefix>
// Writes <output-prefix>_pertrace.json: [{index, numEvents, stateFeatures:[...], ctdUnits:[...]}]
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const SRC = path.join(__dirname, "..", "..", "ensemble-code.js");
const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });
// STATE_FEATURES is a top-level `const` in ensemble-code.js, so it lives in this vm context's
// lexical environment, not on the sandbox global object - re-run a plain assignment (sloppy mode,
// no declaration keyword) in the SAME context to copy it onto the sandbox object.
vm.runInContext("var STATE_FEATURES_EXPORTED = STATE_FEATURES;", sandbox);

const inputPath = process.argv[2];
const outPrefix = process.argv[3];
if (!inputPath || !outPrefix) {
  console.error("Usage: node extract_trace_coverage.js <input.json> <output-prefix>");
  process.exit(1);
}

const raw = fs.readFileSync(inputPath, "utf8");
const traces = JSON.parse(raw);

const perTrace = traces.map(function (trace, idx) {
  const stateHit = sandbox.distinctStateFeaturesHit([trace]);
  const ctdDetails = sandbox.ctdParameterCoverageDetails([trace]);
  // distinctStateFeaturesHit returns a count, not the set - recompute the set directly here using
  // the same STATE_FEATURES/marker-matching rule it uses, so MIN-k/frequency formulas can see WHICH
  // features, not just how many.
  const stateSet = new Set();
  for (const event of trace) {
    if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" &&
        sandbox.STATE_FEATURES_EXPORTED.indexOf(event.data.value) !== -1) {
      stateSet.add(event.data.value);
    }
  }
  if (stateSet.size !== stateHit) {
    throw new Error("trace " + idx + ": local state-set size (" + stateSet.size +
      ") disagrees with production distinctStateFeaturesHit (" + stateHit + ") - extraction bug");
  }
  return {
    index: idx,
    numEvents: trace.length,
    stateFeatures: Array.from(stateSet),
    ctdUnits: Array.from(ctdDetails.hit),
    outsideUniverse: Array.from(ctdDetails.outsideUniverse)
  };
});

fs.writeFileSync(outPrefix + "_pertrace.json", JSON.stringify(perTrace, null, 2));

const totalOutside = perTrace.reduce((a, t) => a + t.outsideUniverse.length, 0);
console.log("traces:", perTrace.length);
console.log("state feature universe size:", sandbox.STATE_FEATURES_EXPORTED.length);
console.log("CTD universe size:", sandbox.CTD_UNIVERSE_SIZE);
console.log("outside-universe classifications total (diagnostic, should be 0):", totalOutside);
console.log("per-trace numEvents range:", Math.min(...perTrace.map(t => t.numEvents)), "-", Math.max(...perTrace.map(t => t.numEvents)));
console.log("per-trace state-feature-count range:", Math.min(...perTrace.map(t => t.stateFeatures.length)), "-", Math.max(...perTrace.map(t => t.stateFeatures.length)));
console.log("per-trace ctd-unit-count range:", Math.min(...perTrace.map(t => t.ctdUnits.length)), "-", Math.max(...perTrace.map(t => t.ctdUnits.length)));
console.log("wrote:", outPrefix + "_pertrace.json");
