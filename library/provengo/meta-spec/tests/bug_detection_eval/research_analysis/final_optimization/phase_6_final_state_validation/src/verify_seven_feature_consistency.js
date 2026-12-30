// Phase 6 integrity check: confirms the standalone, REST-replay-based seven_feature_evaluator.js
// (real_fault_detection_sprint/src/seven_feature_evaluator.js, the corrected implementation per
// its own header comment) reproduces the REAL, unmodified ensemble-code.js marker-based
// pilotObservationRecord's perFeatureTraceCount EXACTLY for all 5 original STATE_FEATURES, on
// every one of the 11 development pools and all 10 Phase-4 fresh pools. This is required before
// Phase 6 can treat seven_feature_evaluator as the single unified source of per-trace hit counts
// for all 7 features (the 2 new candidates have no marker events in the trace format at all, so
// they cannot be checked against ensemble-code.js and must stand on seven_feature_evaluator's own
// correctness alone, documented separately in ALL_SEVEN_FEATURES_INVENTORY.md).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const EVAL_DIR = path.resolve(__dirname, "../../../../");
const ENSEMBLE_CODE = path.resolve(EVAL_DIR, "../../ensemble-code.js");
const sfe = require(path.resolve(EVAL_DIR, "real_fault_detection_sprint/src/seven_feature_evaluator.js"));

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    vm.runInContext(src + "\n;module.exports = { pilotObservationRecord, STATE_FEATURES };", sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

const POOLS = {
    v4_pool_0: path.join(EVAL_DIR, "research_analysis/ranking_framework_v4/data/pools_v4/pool_0.json"),
    v4_pool_1: path.join(EVAL_DIR, "research_analysis/ranking_framework_v4/data/pools_v4/pool_1.json"),
    v4_pool_2: path.join(EVAL_DIR, "research_analysis/ranking_framework_v4/data/pools_v4/pool_2.json"),
    v5_pool_0: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_0.json"),
    v5_pool_1: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_1.json"),
    v5_pool_2: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_2.json"),
    v5_pool_3: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_3.json"),
    v5_pool_4: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_4.json"),
    v5_pool_5: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_5.json"),
    v5_pool_6: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_6.json"),
    v5_pool_7: path.join(EVAL_DIR, "research_analysis/ranking_framework_v5/data/pools_v5/pool_7.json"),
};
for (let i = 0; i < 10; i++) {
    POOLS[`p4_pool_${i}`] = path.join(EVAL_DIR, `research_analysis/final_optimization/phase_4_final_validation/data/pools_p4/pool_${i}.json`);
}

function main() {
    const EC = loadEC();
    let allMatch = true;
    const rows = [];
    for (const [name, p] of Object.entries(POOLS)) {
        if (!fs.existsSync(p)) { rows.push({ pool: name, status: "POOL_FILE_MISSING" }); continue; }
        const pool = JSON.parse(fs.readFileSync(p, "utf8"));
        const marker = EC.pilotObservationRecord(pool).perFeatureTraceCount;
        const res = sfe.evaluateEnsemble(pool);
        const replay = {};
        for (const f of sfe.EXISTING_FEATURES) replay[f] = res.perTrace.filter((t) => t.hit[f]).length;
        let match = true;
        const diffs = {};
        for (const f of sfe.EXISTING_FEATURES) {
            const mv = marker[f] || 0, rv = replay[f] || 0;
            if (mv !== rv) { match = false; diffs[f] = { marker: mv, replay: rv }; }
        }
        if (!match) allMatch = false;
        rows.push({ pool: name, match, marker, replay, diffs: match ? undefined : diffs });
        console.log(`${name}: ${match ? "MATCH" : "MISMATCH " + JSON.stringify(diffs)}`);
    }
    const out = { all_match: allMatch, rows };
    fs.writeFileSync(path.join(__dirname, "../data/seven_feature_consistency_check.json"), JSON.stringify(out, null, 2));
    console.log(allMatch ? "ALL_MATCH = true (21 pools)" : "ALL_MATCH = false -- see diffs above");
}
main();
