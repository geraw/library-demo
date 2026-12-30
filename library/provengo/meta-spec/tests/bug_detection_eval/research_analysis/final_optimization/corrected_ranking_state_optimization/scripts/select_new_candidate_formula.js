// Phase 6: screening-level test of one new, mathematically justified Ranking Function candidate,
// motivated directly by Phase 1/3's corrected finding (naively folding the 5 new Phase-9 features
// into the SAME normalized sum as the 5 originals dilutes everyone's influence: den grows 11->16,
// so no selection ever changes). This candidate keeps the original 5-feature state term's weight
// share fixed (as the real hy3ProfileALogRankingFunction already validates) and adds the 5 new
// features as a SEPARATE, independently-weighted bonus term instead of folding them into one
// normalized sum - "complementary State and CTD scoring" / "weighted nonlinear State coverage"
// per the brief's Phase 6 categories 3-5. Uses only information available before faulty-SUT
// evaluation (trace content only - no fault labels, no generator provenance, no oracle outcomes).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const CORRECTED_DIR = path.resolve(__dirname, "..");
const FINAL_OPT = path.resolve(CORRECTED_DIR, "..");
const ENSEMBLE_CODE = path.resolve(FINAL_OPT, "../../../../ensemble-code.js");
const AFE_PATH = path.resolve(FINAL_OPT, "phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js");
const afe = require(AFE_PATH);
const NEW_FEATURES = afe.ADVANCED_FEATURES;
const ENSEMBLE_SIZE = 5;

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = "\n;module.exports = { hy3ProfileALogRankingFunction, pilotObservationRecord, pilotHybridFrequencyImportance, PILOT_PROFILE_A, pilotLogFreq };";
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}
function combinations(n, k) {
    const result = [], combo = [];
    function rec(start) { if (combo.length === k) { result.push(combo.slice()); return; } for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); } }
    rec(0);
    return result;
}

// complementaryStateCtdRankingFunction: original 5-feature state term keeps hy3's own 0.5 share;
// CTD keeps 0.3 (reduced from hy3's 0.5); the 5 new features get an independent 0.2 bonus term,
// never diluting the other two terms' internal normalization.
function newCandidateScore(EC, pool, combo) {
    const ensemble = combo.map((i) => pool[i]);
    const r = EC.pilotObservationRecord(ensemble); // real, unmodified: covers the 5 originals + ctd
    const stateTerm5 = EC.pilotHybridFrequencyImportance(r, EC.PILOT_PROFILE_A, EC.pilotLogFreq);
    let bonusNum = 0;
    for (const f of NEW_FEATURES) {
        let count = 0;
        for (const idx of combo) count += (afe.evaluateTrace(pool[idx])[f] ? 1 : 0);
        bonusNum += EC.pilotLogFreq(count, combo.length);
    }
    const bonusTerm = bonusNum / NEW_FEATURES.length;
    return 100 * (0.5 * stateTerm5 + 0.3 * r.ctd + 0.2 * bonusTerm);
}

function selectBest(EC, pool, scoreFn) {
    const combos = combinations(pool.length, ENSEMBLE_SIZE);
    let best = null, tied = [];
    for (const combo of combos) {
        const s = scoreFn(combo);
        if (best === null || s > best + 1e-12) { best = s; tied = [combo]; }
        else if (Math.abs(s - best) <= 1e-12) tied.push(combo);
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    return { selected_indices: tied[0], score: best };
}

function main() {
    const poolsDir = path.resolve(CORRECTED_DIR, "../overnight_research_campaign/data/pools");
    const EC = loadEC();
    const results = {};
    let changedCount = 0;
    for (let p = 0; p < 12; p++) {
        const pool = JSON.parse(fs.readFileSync(path.join(poolsDir, `pool_${p}.json`), "utf8"));
        const baseline = selectBest(EC, pool, (combo) => EC.hy3ProfileALogRankingFunction(combo.map((i) => pool[i])));
        const candidate = selectBest(EC, pool, (combo) => newCandidateScore(EC, pool, combo));
        const changed = JSON.stringify(baseline.selected_indices) !== JSON.stringify(candidate.selected_indices);
        if (changed) changedCount++;
        results[`pool_${p}`] = { baseline: baseline.selected_indices, candidate: candidate.selected_indices, changed };
        console.log(`pool_${p}: baseline=${JSON.stringify(baseline.selected_indices)} candidate=${JSON.stringify(candidate.selected_indices)} changed=${changed}`);
    }
    console.log(`TOTAL changed: ${changedCount}/12`);
    fs.writeFileSync(path.join(CORRECTED_DIR, "data", "corrected_selections", "new_candidate_screening.json"), JSON.stringify(results, null, 2));
}
main();
