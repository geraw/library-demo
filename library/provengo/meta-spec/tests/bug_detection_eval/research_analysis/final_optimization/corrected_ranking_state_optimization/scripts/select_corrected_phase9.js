// PHASE 1/3 CORRECTED re-run of the "2-feature baseline vs +5 advanced features" comparison.
//
// Phase 1's integration audit (see ../reports/RANKING_INTEGRATION_AUDIT.md) found that every prior
// version of this comparison (Phase 6's subset_select_7.js, Phase 9's subset_select_9.js, and the
// overnight campaign's select_phase9_features_on_campaign_pools.js) computed the state term with a
// CUSTOM scoreWithSubset() function that sums ONLY over the "active" feature subset and renormalizes
// by the sum of only THOSE weights -- this is NOT the real hy3ProfileALogRankingFunction's state term,
// which ensemble-code.js's own pilotHybridFrequencyImportance always computes over all 5 original
// STATE_FEATURES via PILOT_PROFILE_A, regardless of which features are "of interest" in a given
// experiment. "Config A" in every prior run was therefore a parallel, differently-normalized research
// formula, not the production function restricted to 2 features.
//
// This script computes the CORRECTED comparison by calling the REAL, unmodified
// pilotHybridFrequencyImportance/pilotObservationRecord/pilotLogFreq building blocks directly
// (ensemble-code.js is read-only, never reimplemented):
//   - Corrected-Baseline = hy3ProfileALogRankingFunction itself, called with ZERO modification --
//     the real production function, exactly as it runs today.
//   - Corrected-Challenger = the SAME pilotHybridFrequencyImportance call, but with a weights object
//     extended to include the 5 Phase-9 advanced features at weight=1 alongside the real
//     PILOT_PROFILE_A weights for the 5 originals (den = 11 + 5 = 16), and a perFeatureTraceCount
//     that combines the real marker-based hit source for the 5 originals with
//     advanced_feature_evaluator.js's evaluateTrace() for the 5 new ones -- both already-validated,
//     unmodified sources, just fed into the real formula together instead of a custom parallel one.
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
const NEW_FEATURE_WEIGHT = 1;
const ENSEMBLE_SIZE = 5;
const STATE_WEIGHT = 0.5;

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = "\n;module.exports = { hy3ProfileALogRankingFunction, pilotObservationRecord, pilotStateFeaturesHitByTrace, pilotHybridFrequencyImportance, PILOT_PROFILE_A, pilotLogFreq, STATE_FEATURES };";
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

function combinations(n, k) {
    const result = [], combo = [];
    function rec(start) { if (combo.length === k) { result.push(combo.slice()); return; } for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); } }
    rec(0);
    return result;
}

function precomputeHits(EC, pool) {
    // Real marker-based hit source for the 5 originals (pilotStateFeaturesHitByTrace, unmodified);
    // advanced_feature_evaluator.js (unmodified, Phase 8-cross-validated) for the 5 new ones.
    return pool.map((trace) => {
        const markerSet = EC.pilotStateFeaturesHitByTrace(trace);
        const newHit = afe.evaluateTrace(trace);
        const row = {};
        for (const f of EC.STATE_FEATURES) row[f] = markerSet.has(f) ? 1 : 0;
        for (const f of NEW_FEATURES) row[f] = newHit[f] ? 1 : 0;
        return row;
    });
}

function correctedChallengerScore(EC, pool, hits, combo) {
    const size = combo.length;
    const perFeatureTraceCount = {};
    const weights = Object.assign({}, EC.PILOT_PROFILE_A);
    for (const f of EC.STATE_FEATURES) {
        let count = 0;
        for (const i of combo) count += hits[i][f];
        perFeatureTraceCount[f] = count;
    }
    for (const f of NEW_FEATURES) {
        let count = 0;
        for (const i of combo) count += hits[i][f];
        perFeatureTraceCount[f] = count;
        weights[f] = NEW_FEATURE_WEIGHT;
    }
    // Real, unmodified pilotHybridFrequencyImportance -- just given a record/weights object that
    // spans all 10 features instead of 5. Zero reimplementation of the damping/weighting math.
    const record = { perFeatureTraceCount, size };
    const stateTerm = EC.pilotHybridFrequencyImportance(record, weights, EC.pilotLogFreq);
    const ensemble = combo.map((i) => pool[i]);
    const ctdTerm = EC.pilotObservationRecord(ensemble).ctd;
    return { score: 100 * (STATE_WEIGHT * stateTerm + (1 - STATE_WEIGHT) * ctdTerm), state_term: stateTerm, ctd_term: ctdTerm, per_feature_trace_count: perFeatureTraceCount };
}

function selectBaseline(EC, pool) {
    const combos = combinations(pool.length, ENSEMBLE_SIZE);
    let best = null, tied = [];
    for (const combo of combos) {
        const ensemble = combo.map((i) => pool[i]);
        const s = EC.hy3ProfileALogRankingFunction(ensemble); // real production function, verbatim
        if (best === null || s > best + 1e-12) { best = s; tied = [combo]; }
        else if (Math.abs(s - best) <= 1e-12) tied.push(combo);
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    return { selected_indices: tied[0], score: best, num_exact_ties: tied.length };
}

function selectChallenger(EC, pool, hits) {
    const combos = combinations(pool.length, ENSEMBLE_SIZE);
    let best = null, tied = [], bestDetail = null;
    for (const combo of combos) {
        const d = correctedChallengerScore(EC, pool, hits, combo);
        if (best === null || d.score > best + 1e-12) { best = d.score; tied = [combo]; bestDetail = d; }
        else if (Math.abs(d.score - best) <= 1e-12) tied.push(combo);
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    const chosen = tied[0];
    const d = correctedChallengerScore(EC, pool, hits, chosen);
    return { selected_indices: chosen, score: best, num_exact_ties: tied.length, state_term: d.state_term, ctd_term: d.ctd_term };
}

function main() {
    const poolsDir = path.resolve(CORRECTED_DIR, "../overnight_research_campaign/data/pools");
    const outDir = path.join(CORRECTED_DIR, "data", "corrected_selections");
    fs.mkdirSync(outDir, { recursive: true });
    const EC = loadEC();
    const results = {};
    for (let p = 0; p < 12; p++) {
        const poolPath = path.join(poolsDir, `pool_${p}.json`);
        const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
        const hits = precomputeHits(EC, pool);
        const baseline = selectBaseline(EC, pool);
        const challenger = selectChallenger(EC, pool, hits);
        const changed = JSON.stringify(baseline.selected_indices) !== JSON.stringify(challenger.selected_indices);
        results[`pool_${p}`] = { baseline, challenger, changed };
        console.log(`pool_${p}: baseline=${JSON.stringify(baseline.selected_indices)} challenger=${JSON.stringify(challenger.selected_indices)} changed=${changed}`);
    }
    fs.writeFileSync(path.join(outDir, "corrected_phase9_results.json"), JSON.stringify(results, null, 2));
}
main();
