// Stage 3.7: real marker-based ground truth for the 5 ORIGINAL state features, per trace, for a
// given pool file -- using the UNMODIFIED ensemble-code.js (same vm-sandbox technique as
// ranking_framework_v4/src/extract_pool_features.js, not reimplemented by hand). Used only to
// validate the new REST-only reconstruction (reconstruct_original5_from_rest.py) against real
// ground truth; writes no protected file.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ENSEMBLE_CODE = path.resolve(__dirname, "../../../../../../ensemble-code.js");

function loadEnsembleCodeSandbox() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: function (name, fn) { return { name, contains: fn }; } }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = `
;module.exports = {
  STATE_FEATURES: STATE_FEATURES,
  stateFeaturesHitByTraceSet: function(trace) {
    let hit = new Set();
    for (let event of trace)
      if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" && STATE_FEATURES.indexOf(event.data.value) !== -1)
        hit.add(event.data.value);
    return hit;
  },
};
`;
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

function main() {
    const poolPath = process.argv[2];
    const outPath = process.argv[3];
    const EC = loadEnsembleCodeSandbox();
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    const perTrace = pool.map((trace, idx) => {
        const hitSet = EC.stateFeaturesHitByTraceSet(trace);
        const hit = {};
        for (const f of EC.STATE_FEATURES) hit[f] = hitSet.has(f);
        return { traceIndex: idx, hit };
    });
    fs.writeFileSync(outPath, JSON.stringify({ poolPath, originalFeatures: EC.STATE_FEATURES, perTrace }, null, 2));
    console.log("wrote", outPath);
}

main();
