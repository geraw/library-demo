// Re-test of Phase 9's advanced-state-feature comparison on THIS campaign's 12 fresh,
// B2/B3-seeded pools, under the current 14-fault inventory. Reuses Phase 9's own, unmodified
// building blocks verbatim -- advanced_feature_evaluator.js's evaluateTrace/ADVANCED_FEATURES
// (already cross-validated against Phase 8's independent scanner) and the identical
// scoreWithSubset/selectForSubset scoring logic from subset_select_9.js (copied here rather than
// imported only because that file is a CLI script with hard-coded pool paths and no exports; the
// scoring math itself is reproduced verbatim, not reinterpreted). Only configs A (2-feature
// baseline) and C (baseline + all 5 new features) are run, not the 5 individual B_<feature> configs
// Phase 9 also tested -- a deliberate scope reduction to bound replay cost, disclosed in the report.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const CAMPAIGN = path.resolve(__dirname, "..");
const FINAL_OPT = path.resolve(CAMPAIGN, "..");
const ENSEMBLE_CODE = path.resolve(FINAL_OPT, "../../../../ensemble-code.js");
const AFE_PATH = path.resolve(FINAL_OPT, "phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js");
const afe = require(AFE_PATH);

const RETAINED = ["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"];
const NEW_FEATURES = afe.ADVANCED_FEATURES;
const NEW_FEATURE_WEIGHT = 1;
const ENSEMBLE_SIZE = 5;
const STATE_WEIGHT = 0.5;

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = "\n;module.exports = { pilotObservationRecord, pilotStateFeaturesHitByTrace, PILOT_PROFILE_A, pilotLogFreq };";
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}
function weightOf(EC, f) {
    if (f in EC.PILOT_PROFILE_A) return EC.PILOT_PROFILE_A[f];
    if (NEW_FEATURES.indexOf(f) !== -1) return NEW_FEATURE_WEIGHT;
    throw new Error("no weight for feature " + f);
}
function combinations(n, k) {
    const result = [], combo = [];
    function rec(start) { if (combo.length === k) { result.push(combo.slice()); return; } for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); } }
    rec(0);
    return result;
}
function precomputeTraceHits(EC, pool) {
    return pool.map((trace) => {
        const markerSet = EC.pilotStateFeaturesHitByTrace(trace);
        const newHit = afe.evaluateTrace(trace);
        const row = {};
        for (const f of RETAINED) row[f] = markerSet.has(f) ? 1 : 0;
        for (const f of NEW_FEATURES) row[f] = newHit[f] ? 1 : 0;
        return row;
    });
}
function scoreWithSubset(EC, pool, traceHits, combo, subsetFeatures) {
    const size = combo.length;
    let num = 0, den = 0;
    for (const f of subsetFeatures) {
        const w = weightOf(EC, f);
        den += w;
        let count = 0;
        for (const i of combo) count += traceHits[i][f];
        num += w * EC.pilotLogFreq(count, size);
    }
    const stateTerm = den > 0 ? num / den : 0;
    const ensemble = combo.map((i) => pool[i]);
    const ctdTerm = EC.pilotObservationRecord(ensemble).ctd;
    return { score: 100 * (STATE_WEIGHT * stateTerm + (1 - STATE_WEIGHT) * ctdTerm) };
}
function selectForSubset(EC, pool, traceHits, subsetFeatures) {
    const combos = combinations(pool.length, ENSEMBLE_SIZE);
    let bestScore = null, tied = [];
    for (const combo of combos) {
        const d = scoreWithSubset(EC, pool, traceHits, combo, subsetFeatures);
        if (bestScore === null || d.score > bestScore + 1e-12) { bestScore = d.score; tied = [combo]; }
        else if (Math.abs(d.score - bestScore) <= 1e-12) tied.push(combo);
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    return { selected_indices: tied[0], score: bestScore, num_exact_ties: tied.length };
}

function main() {
    const poolPath = process.argv[2], outPath = process.argv[3];
    const EC = loadEC();
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    const traceHits = precomputeTraceHits(EC, pool);
    const configs = { A: RETAINED.slice(), C: RETAINED.concat(NEW_FEATURES) };
    const out = {};
    for (const [name, feats] of Object.entries(configs)) out[name] = selectForSubset(EC, pool, traceHits, feats);
    fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
    console.log(poolPath, "A:", out.A.selected_indices, "C:", out.C.selected_indices,
                "changed:", JSON.stringify(out.A.selected_indices) !== JSON.stringify(out.C.selected_indices));
}
main();
