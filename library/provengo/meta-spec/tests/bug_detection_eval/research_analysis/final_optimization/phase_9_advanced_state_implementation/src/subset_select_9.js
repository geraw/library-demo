// Phase 9 section 7: exhaustive size-5 ensemble selection for the FROZEN winner
// (hy3ProfileALogRankingFunction's own mathematical structure -- CTD, 0.5/0.5 weight, tie-break,
// ensemble size all exactly as Phase 4 froze and Phase 6 reused) across the controlled comparisons
// A/B(x5)/C/D the brief requires, on the same 11 development pools used throughout this campaign
// (v4_pool_0,1,2 + v5_pool_0..7), for direct comparability with every prior phase.
//
// Per-trace hit source (disclosed, same split Phase 6 used and this phase's own Phase 8 cross-
// validation confirms is exact on every trace both tools could read):
//   - The 2 RETAINED features: ensemble-code.js's own REAL marker-based pilotStateFeaturesHitByTrace
//     (unmodified, zero reimplementation gap -- the actual mechanism the production ranking
//     function uses at runtime).
//   - The 5 NEW candidates: no marker event exists for them in the trace format (never wired into
//     the model/DAL, same situation as Phase 6's 2 candidates) -- the only available source is this
//     phase's own advanced_feature_evaluator.js, cross-validated against Phase 8's independently-
//     built Python scanner (see data/validate_against_phase8_result.json: exact match on every
//     trace both tools could read).
// Weight for new features: 1 each, matching the LOWEST tier already present in PILOT_PROFILE_A --
// same disclosed, arbitrary-but-neutral convention Phase 6 used for its 2 candidates.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const EVAL_DIR = path.resolve(__dirname, "../../../../");
const ENSEMBLE_CODE = path.resolve(EVAL_DIR, "../../ensemble-code.js");
const afe = require("./advanced_feature_evaluator");

const RETAINED = ["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"];
const NEW_FEATURES = afe.ADVANCED_FEATURES;
const NEW_FEATURE_WEIGHT = 1;
const ENSEMBLE_SIZE = 5; // Phase 4 frozen primary size, reused by Phase 6 and here.
const STATE_WEIGHT = 0.5; // Phase 4/6 frozen 50/50 split.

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
    const result = [];
    const combo = [];
    function rec(start) {
        if (combo.length === k) { result.push(combo.slice()); return; }
        for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); }
    }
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
    return {
        score: 100 * (STATE_WEIGHT * stateTerm + (1 - STATE_WEIGHT) * ctdTerm),
        state_term: stateTerm,
        ctd_term: ctdTerm,
        per_feature_trace_count: perFeatureTraceCount,
    };
}

function selectForSubset(EC, pool, traceHits, subsetFeatures) {
    const combos = combinations(pool.length, ENSEMBLE_SIZE);
    let bestScore = null, bestDetail = null, tied = [];
    for (const combo of combos) {
        const d = scoreWithSubset(EC, pool, traceHits, combo, subsetFeatures);
        if (bestScore === null || d.score > bestScore + 1e-12) {
            bestScore = d.score; tied = [combo]; bestDetail = d;
        } else if (Math.abs(d.score - bestScore) <= 1e-12) {
            tied.push(combo);
        }
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    const chosen = tied[0];
    const chosenDetail = scoreWithSubset(EC, pool, traceHits, chosen, subsetFeatures);
    return {
        subset: subsetFeatures,
        selected_indices: chosen,
        score: bestScore,
        state_term: chosenDetail.state_term,
        ctd_term: chosenDetail.ctd_term,
        per_feature_trace_count: chosenDetail.per_feature_trace_count,
        num_exact_ties: tied.length,
        total_combos_searched: combos.length,
    };
}

function buildConfigs() {
    const configs = { A: RETAINED.slice() };
    for (const f of NEW_FEATURES) {
        configs["B_" + f] = RETAINED.concat([f]);
    }
    configs.C = RETAINED.concat(NEW_FEATURES);
    return configs;
}

function main() {
    const outDir = path.resolve(__dirname, "../data");
    fs.mkdirSync(outDir, { recursive: true });
    const EC = loadEC();
    const configs = buildConfigs();
    const dArg = process.argv[2]; // optional: comma-separated feature list for config D, decided after A/B/C seen
    if (dArg) configs.D = RETAINED.concat(dArg.split(","));

    const allResults = {};
    for (const [poolName, poolPath] of Object.entries(POOLS)) {
        const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
        const traceHits = precomputeTraceHits(EC, pool);
        const poolResults = {};
        for (const [cfgName, feats] of Object.entries(configs)) {
            poolResults[cfgName] = selectForSubset(EC, pool, traceHits, feats);
        }
        allResults[poolName] = poolResults;
        console.log(`${poolName}: ` + Object.entries(poolResults).map(([c, r]) => `${c}=${JSON.stringify(r.selected_indices)}`).join(" "));
    }

    fs.writeFileSync(path.join(outDir, "subset_select_9_results.json"), JSON.stringify({ configs: Object.keys(configs), config_features: configs, results: allResults }, null, 2));
    console.log("wrote data/subset_select_9_results.json");
}
main();
