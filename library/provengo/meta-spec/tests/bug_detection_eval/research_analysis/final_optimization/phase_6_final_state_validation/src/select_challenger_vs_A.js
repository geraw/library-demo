// Phase 6 section 8: lightweight selection for exactly 2 masks (Config A = original five, and the
// frozen challenger) on a single pool -- used for the 15 fresh independent-validation pools, where
// running the full 128-subset sweep would be wasted compute (only these 2 configs are compared).
// Same scoring engine as subset_select_7.js (same disclosed per-trace-hit sources), just restricted
// to 2 masks instead of all 128.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const EVAL_DIR = path.resolve(__dirname, "../../../../");
const ENSEMBLE_CODE = path.resolve(EVAL_DIR, "../../ensemble-code.js");
const sfe = require(path.resolve(EVAL_DIR, "real_fault_detection_sprint/src/seven_feature_evaluator.js"));
const NEW_FEATURE_WEIGHT = 1;

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (n, f) => ({ name: n, contains: f }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = "\n;module.exports = { pilotObservationRecord, pilotStateFeaturesHitByTrace, PILOT_PROFILE_A, pilotLogFreq, STATE_FEATURES };";
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

const SEVEN_FEATURES = sfe.SEVEN_FEATURES;
const NEW_FEATURES = sfe.NEW_FEATURES;

function weightOf(EC, f) {
    if (f in EC.PILOT_PROFILE_A) return EC.PILOT_PROFILE_A[f];
    if (NEW_FEATURES.indexOf(f) !== -1) return NEW_FEATURE_WEIGHT;
    throw new Error("no weight for feature " + f);
}

function combinations(n, k) {
    const result = [];
    const combo = [];
    function rec(start) {
        if (combo.length === k) { result.push(combo.slice()); return; }
        for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); }
    }
    rec(0);
    return result;
}

function maskToFeatures(mask) {
    const s = [];
    for (let i = 0; i < SEVEN_FEATURES.length; i++) if (mask & (1 << i)) s.push(SEVEN_FEATURES[i]);
    return s;
}

function precomputeTraceHits(EC, pool) {
    return pool.map((trace) => {
        const markerSet = EC.pilotStateFeaturesHitByTrace(trace);
        const replayHit = sfe.evaluateTrace(trace);
        const row = {};
        for (const f of sfe.EXISTING_FEATURES) row[f] = markerSet.has(f) ? 1 : 0;
        for (const f of NEW_FEATURES) row[f] = replayHit[f] ? 1 : 0;
        return row;
    });
}

function scoreWithSubset(EC, pool, traceHits, combo, subsetFeatures, stateWeight) {
    const size = combo.length;
    let num = 0, den = 0;
    const perFeatureTraceCount = {};
    for (const f of subsetFeatures) {
        const w = weightOf(EC, f);
        den += w;
        let count = 0;
        for (const i of combo) count += traceHits[i][f];
        perFeatureTraceCount[f] = count;
        num += w * EC.pilotLogFreq(count, size);
    }
    const stateTerm = den > 0 ? num / den : 0;
    const ensemble = combo.map((i) => pool[i]);
    const ctdTerm = EC.pilotObservationRecord(ensemble).ctd;
    return { score: 100 * (stateWeight * stateTerm + (1 - stateWeight) * ctdTerm), state_term: stateTerm, ctd_term: ctdTerm, per_feature_trace_count: perFeatureTraceCount };
}

function selectForMask(EC, pool, traceHits, mask, size, stateWeight) {
    const features = maskToFeatures(mask);
    const combos = combinations(pool.length, size);
    let bestScore = null, tied = [];
    for (const combo of combos) {
        const d = scoreWithSubset(EC, pool, traceHits, combo, features, stateWeight);
        if (bestScore === null || d.score > bestScore + 1e-12) { bestScore = d.score; tied = [combo]; }
        else if (Math.abs(d.score - bestScore) <= 1e-12) tied.push(combo);
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    const chosen = tied[0];
    const detail = scoreWithSubset(EC, pool, traceHits, chosen, features, stateWeight);
    return { mask, features, selected_indices: chosen, score: bestScore, num_exact_ties: tied.length, ...detail };
}

function main() {
    const poolPath = process.argv[2];
    const outPath = process.argv[3];
    const maskA = parseInt(process.argv[4], 10);
    const maskChallenger = parseInt(process.argv[5], 10);
    const size = parseInt(process.argv[6] || "5", 10);
    const stateWeight = parseFloat(process.argv[7] || "0.5");
    const EC = loadEC();
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    const traceHits = precomputeTraceHits(EC, pool);
    const A = selectForMask(EC, pool, traceHits, maskA, size, stateWeight);
    const Ch = selectForMask(EC, pool, traceHits, maskChallenger, size, stateWeight);
    const result = { pool: poolPath, A, challenger: Ch, identical_selection: JSON.stringify(A.selected_indices) === JSON.stringify(Ch.selected_indices) };
    fs.writeFileSync(outPath, JSON.stringify(result, null, 2));
    console.log(`${poolPath}: A=${JSON.stringify(A.selected_indices)} challenger=${JSON.stringify(Ch.selected_indices)} identical=${result.identical_selection}`);
}
main();
