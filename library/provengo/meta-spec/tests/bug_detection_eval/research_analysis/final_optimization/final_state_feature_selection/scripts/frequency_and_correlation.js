// Section 5: real frequency/saturation/co-occurrence/correlation analysis across the 12 features,
// on the 12 B2/B3-seeded overnight pools (120 traces) -- the "enriched" population this campaign's
// own experiments actually use -- reusing the same real evaluators as every other script here.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const CAMPAIGN_DIR = path.resolve(__dirname, "..");
const FINAL_OPT = path.resolve(CAMPAIGN_DIR, "..");
const ENSEMBLE_CODE = path.resolve(FINAL_OPT, "../../../../ensemble-code.js");
const SEVEN_FEAT = require(path.resolve(FINAL_OPT, "../../real_fault_detection_sprint/src/seven_feature_evaluator.js"));
const AFE = require(path.resolve(FINAL_OPT, "phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js"));

const ORIGINAL_5 = ["LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"];
const ADDITIONAL_2 = ["CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS", "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"];
const ADVANCED_5 = AFE.ADVANCED_FEATURES;
const ALL_12 = ORIGINAL_5.concat(ADDITIONAL_2, ADVANCED_5);

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    vm.runInContext(src + "\n;module.exports = { pilotStateFeaturesHitByTrace };", sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

function main() {
    const EC = loadEC();
    const poolsDir = path.resolve(FINAL_OPT, "overnight_research_campaign/data/pools");
    const allHits = []; // one row per trace across all 12 pools (120 traces)
    const perPoolAvailability = {}; // feature -> count of pools with >=1 hit

    for (const f of ALL_12) perPoolAvailability[f] = 0;

    for (let p = 0; p < 12; p++) {
        const pool = JSON.parse(fs.readFileSync(path.join(poolsDir, `pool_${p}.json`), "utf8"));
        const poolHasFeature = {}; for (const f of ALL_12) poolHasFeature[f] = false;
        for (const trace of pool) {
            const markerSet = EC.pilotStateFeaturesHitByTrace(trace);
            const seven = SEVEN_FEAT.evaluateTrace(trace);
            const adv = AFE.evaluateTrace(trace);
            const row = {};
            for (const f of ORIGINAL_5) row[f] = markerSet.has(f) ? 1 : 0;
            for (const f of ADDITIONAL_2) row[f] = seven[f] ? 1 : 0;
            for (const f of ADVANCED_5) row[f] = adv[f] ? 1 : 0;
            allHits.push(row);
            for (const f of ALL_12) if (row[f]) poolHasFeature[f] = true;
        }
        for (const f of ALL_12) if (poolHasFeature[f]) perPoolAvailability[f]++;
    }

    const n = allHits.length; // 120
    const traceFreq = {}; for (const f of ALL_12) traceFreq[f] = allHits.filter((r) => r[f]).length / n;

    // Pairwise phi correlation
    const pairwise = {};
    for (let i = 0; i < 12; i++) for (let j = i + 1; j < 12; j++) {
        const fi = ALL_12[i], fj = ALL_12[j];
        let a = 0, b = 0, c = 0, d = 0;
        for (const row of allHits) {
            if (row[fi] && row[fj]) a++; else if (row[fi] && !row[fj]) b++; else if (!row[fi] && row[fj]) c++; else d++;
        }
        const num = a * d - b * c;
        const den = Math.sqrt((a + b) * (c + d) * (a + c) * (b + d));
        pairwise[`${fi}__${fj}`] = den > 0 ? num / den : null;
    }

    const result = {
        total_traces: n, total_pools: 12,
        trace_level_frequency: traceFreq,
        pool_level_availability_out_of_12: perPoolAvailability,
        pairwise_phi_correlation: pairwise,
    };
    fs.writeFileSync(path.join(CAMPAIGN_DIR, "data", "frequency_and_correlation.json"), JSON.stringify(result, null, 2));
    console.log("Trace-level frequency (120 traces):");
    for (const f of ALL_12) console.log(`  ${f}: ${(traceFreq[f] * 100).toFixed(1)}%  (pool-availability: ${perPoolAvailability[f]}/12)`);
    console.log("wrote frequency_and_correlation.json");
}
main();
