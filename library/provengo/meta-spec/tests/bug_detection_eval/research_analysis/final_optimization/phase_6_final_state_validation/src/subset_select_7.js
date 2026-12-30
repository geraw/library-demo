// Phase 6: exhaustive size-5 ensemble selection for the FROZEN winner
// (hy3ProfileALogRankingFunction's own mathematical structure), generalized from Phase 5's 5-feature
// subset_select.js to all 2^7=128 subsets of the 7 currently-implemented State Features (5 original +
// 2 new candidates). CTD, the 0.5/0.5 weight, tie-breaking, ensemble size and the ranking formula's
// structure are held exactly as Phase 4 froze them.
//
// Per-trace hit source for each feature (disclosed, see ALL_SEVEN_FEATURES_INVENTORY.md):
//   - The 5 ORIGINAL features: ensemble-code.js's own REAL marker-based pilotStateFeaturesHitByTrace
//     (unmodified, same mechanism the real production hy3ProfileALogRankingFunction uses at
//     runtime -- zero reimplementation gap). verify_seven_feature_consistency.js found this
//     disagrees with the standalone seven_feature_evaluator.js reimplementation's LOAN_BLOCKED (and
//     once USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS) logic on 5/21 pools -- that reimplementation is
//     NOT used for the 5 originals here for exactly that reason; the marker is authoritative.
//   - The 2 NEW candidates: there is no marker event for them in the trace format at all (never
//     wired into the model/DAL), so the ONLY available source is
//     real_fault_detection_sprint/src/seven_feature_evaluator.js's REST-replay-based evaluateTrace
//     (the corrected version -- fixes the "different book" bug documented in its own header).
//
// Importance weight for the 2 new features: PILOT_PROFILE_A has no entry for them (it was authored
// before they existed). This script assigns weight=1 to each -- matching the LOWEST tier already
// present in PILOT_PROFILE_A (LOAN_BLOCKED, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS) -- as a disclosed,
// arbitrary methodological choice, not derived from evidence, exactly parallel to how
// PILOT_PROFILE_A's own weights are self-disclosed as "subjective... not derived from
// bug-detection-evidence". This choice does not favor or disfavor the new features' inclusion: it
// only affects their relative weight AMONG included features, not whether exhaustive search finds
// a high-scoring subset containing them.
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
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = "\n;module.exports = { pilotObservationRecord, pilotStateFeaturesHitByTrace, PILOT_PROFILE_A, pilotLogFreq, STATE_FEATURES, hy3ProfileALogRankingFunction };";
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

const SEVEN_FEATURES = sfe.SEVEN_FEATURES; // 5 original (source order) + 2 new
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

// Precompute, once per pool, each trace's binary hit for all 7 features from the two disclosed
// sources above (marker for the 5 original, REST-replay for the 2 new).
function precomputeTraceHits(EC, pool) {
    const hits = pool.map((trace) => {
        const markerSet = EC.pilotStateFeaturesHitByTrace(trace); // Set of original-feature names
        const replayHit = sfe.evaluateTrace(trace); // {feature: bool} for all 7 (only the 2 new are used from this)
        const row = {};
        for (const f of sfe.EXISTING_FEATURES) row[f] = markerSet.has(f) ? 1 : 0;
        for (const f of NEW_FEATURES) row[f] = replayHit[f] ? 1 : 0;
        return row;
    });
    return hits;
}

function scoreWithSubset(EC, pool, traceHits, combo, subsetFeatures, stateWeight) {
    if (stateWeight === undefined) stateWeight = 0.5;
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
    const stateTerm = den > 0 ? num / den : 0; // empty subset -> CTD-only, per brief section 6
    const ensemble = combo.map((i) => pool[i]);
    const ctdTerm = EC.pilotObservationRecord(ensemble).ctd; // CTD term untouched by feature subset
    return {
        score: 100 * (stateWeight * stateTerm + (1 - stateWeight) * ctdTerm),
        state_term: stateTerm,
        ctd_term: ctdTerm,
        per_feature_trace_count: perFeatureTraceCount,
    };
}

function selectForSubset(EC, pool, traceHits, subsetFeatures, size, stateWeight) {
    const combos = combinations(pool.length, size);
    let bestScore = null, bestDetail = null, tied = [];
    for (const combo of combos) {
        const d = scoreWithSubset(EC, pool, traceHits, combo, subsetFeatures, stateWeight);
        if (bestScore === null || d.score > bestScore + 1e-12) {
            bestScore = d.score; tied = [combo]; bestDetail = d;
        } else if (Math.abs(d.score - bestScore) <= 1e-12) {
            tied.push(combo);
        }
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    const chosen = tied[0];
    const chosenDetail = scoreWithSubset(EC, pool, traceHits, chosen, subsetFeatures, stateWeight);
    return {
        subset: subsetFeatures,
        subset_size: subsetFeatures.length,
        selected_indices: chosen,
        score: bestScore,
        state_term: chosenDetail.state_term,
        ctd_term: chosenDetail.ctd_term,
        per_feature_trace_count: chosenDetail.per_feature_trace_count,
        num_exact_ties: tied.length,
        total_combos_searched: combos.length,
    };
}

function allSubsets(features) {
    const n = features.length;
    const subsets = [];
    for (let mask = 0; mask < (1 << n); mask++) {
        const s = [];
        for (let i = 0; i < n; i++) if (mask & (1 << i)) s.push(features[i]);
        subsets.push({ mask, features: s });
    }
    return subsets;
}

function main() {
    const poolPath = process.argv[2];
    const outPath = process.argv[3];
    const size = parseInt(process.argv[4] || "5", 10);
    const stateWeight = process.argv[5] !== undefined ? parseFloat(process.argv[5]) : 0.5;
    if (!poolPath || !outPath) {
        console.error("usage: node subset_select_7.js <pool.json> <out.json> [size=5] [stateWeight=0.5]");
        process.exit(1);
    }
    const EC = loadEC();
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    const traceHits = precomputeTraceHits(EC, pool);

    const configs = allSubsets(SEVEN_FEATURES).map((s) => ({
        name: "mask" + s.mask + "_" + (s.features.length ? s.features.join("+") : "EMPTY"),
        mask: s.mask,
        features: s.features,
    }));

    const results = configs.map((c) => {
        const r = selectForSubset(EC, pool, traceHits, c.features, size, stateWeight);
        return Object.assign({ name: c.name, mask: c.mask }, r);
    });

    fs.writeFileSync(outPath, JSON.stringify({ pool: poolPath, size, stateWeight, trace_hits: traceHits, results }, null, 2));
    console.log(`${poolPath}: ${results.length} subsets scored, written to ${outPath}`);
}
main();
