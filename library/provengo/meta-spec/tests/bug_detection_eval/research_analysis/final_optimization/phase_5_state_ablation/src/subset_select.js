// Phase 5 (final-optimization campaign): exhaustive size-5 Ensemble selection for the FROZEN
// winner (hy3ProfileALogRankingFunction) restricted to an arbitrary SUBSET of the 5 original
// STATE_FEATURES. CTD, weighting (0.5/0.5), tie-breaking, ensemble size and the ranking formula's
// own mathematical structure are held exactly as Phase 4 froze them -- the ONLY thing this script
// varies is which features' terms are summed into the state half of the score.
//
// Zero-reimplementation-gap design: this script calls the REAL, UNMODIFIED ensemble-code.js
// (same vm-sandbox technique as Phase 2's select_all_functions.js) for pilotObservationRecord
// (state-marker detection + per-feature trace counts + CTD classification -- all real logic) and
// for PILOT_PROFILE_A / pilotLogFreq (the exact weight values and damping function the production
// formula uses). The only "new" code here is the summation loop restricted to a feature subset,
// which has no business logic of its own to diverge from the original -- it is the same sum
// hy3ProfileALogRankingFunction's pilotHybridFrequencyImportance performs, just over a restricted
// feature list. With the full 5-feature subset, this script's output is required to exactly match
// ensemble-code.js's own hy3ProfileALogRankingFunction (verified by a regression test).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ENSEMBLE_CODE = path.resolve(__dirname, "../../../../../../ensemble-code.js");

function loadSandbox() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = {
        bp: { EventSet: function (name, fn) { return { name, contains: fn }; } },
        module: {}, exports: {}, console,
    };
    vm.createContext(sandbox);
    const expose = `\n;module.exports = { pilotObservationRecord, PILOT_PROFILE_A, pilotLogFreq, STATE_FEATURES, hy3ProfileALogRankingFunction, CTD_UNIVERSE_SIZE };`;
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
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

// score for one ensemble under the state-feature SUBSET restriction (CTD term untouched).
// stateWeight overrides the frozen winner's native 0.5/0.5 split -- used ONLY by the section-9
// secondary CTD-interaction check (state-only=1.0), never by the primary LOO/32-subset ablation
// (which always uses the frozen 0.5).
function scoreWithSubset(EC, ensemble, subsetFeatures, stateWeight) {
    if (stateWeight === undefined) stateWeight = 0.5;
    const r = EC.pilotObservationRecord(ensemble);
    let num = 0, den = 0;
    for (const f of subsetFeatures) {
        const w = EC.PILOT_PROFILE_A[f];
        den += w;
        const count = r.perFeatureTraceCount[f] || 0;
        num += w * EC.pilotLogFreq(count, r.size);
    }
    const stateTerm = den > 0 ? num / den : 0; // empty subset -> CTD-only, per brief section 6
    return {
        score: 100 * (stateWeight * stateTerm + (1 - stateWeight) * r.ctd),
        state_term: stateTerm,
        ctd_term: r.ctd,
        per_feature_trace_count: subsetFeatures.reduce((o, f) => { o[f] = r.perFeatureTraceCount[f] || 0; return o; }, {}),
    };
}

function selectForSubset(EC, pool, subsetFeatures, size, stateWeight) {
    const combos = combinations(pool.length, size);
    let bestScore = null, bestCombo = null, bestDetail = null, tied = [];
    for (const combo of combos) {
        const ensemble = combo.map((i) => pool[i]);
        const d = scoreWithSubset(EC, ensemble, subsetFeatures, stateWeight);
        if (bestScore === null || d.score > bestScore + 1e-12) {
            bestScore = d.score; bestCombo = combo; bestDetail = d; tied = [combo];
        } else if (Math.abs(d.score - bestScore) <= 1e-12) {
            tied.push(combo);
        }
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    const chosen = tied[0];
    // Recompute detail for the exact chosen combo (bestDetail may be from a different tied combo).
    const chosenEnsemble = chosen.map((i) => pool[i]);
    const chosenDetail = scoreWithSubset(EC, chosenEnsemble, subsetFeatures, stateWeight);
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
    const mode = process.argv[4] || "loo"; // "loo" (6 configs) | "all32" (32 subsets)
    const size = parseInt(process.argv[5] || "5", 10);
    const stateWeight = process.argv[6] !== undefined ? parseFloat(process.argv[6]) : 0.5;
    if (!poolPath || !outPath) {
        console.error("usage: node subset_select.js <pool.json> <out.json> [loo|all32] [size=5]");
        process.exit(1);
    }
    const EC = loadSandbox();
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    const F = EC.STATE_FEATURES;

    let configs;
    if (mode === "loo") {
        configs = [{ name: "full_five", features: F.slice() }];
        for (let i = 0; i < F.length; i++) {
            configs.push({ name: "minus_" + F[i], features: F.filter((_, j) => j !== i) });
        }
    } else if (mode === "all32") {
        configs = allSubsets(F).map((s) => ({
            name: "mask" + s.mask + "_" + (s.features.length ? s.features.join("+") : "EMPTY"),
            mask: s.mask,
            features: s.features,
        }));
    } else {
        console.error("unknown mode " + mode);
        process.exit(1);
    }

    const results = configs.map((c) => {
        const r = selectForSubset(EC, pool, c.features, size, stateWeight);
        return Object.assign({ name: c.name, mask: c.mask }, r);
    });

    fs.writeFileSync(outPath, JSON.stringify({ pool: poolPath, mode, size, stateWeight, results }, null, 2));
    for (const r of results) {
        console.log(`${r.name}: score=${r.score.toFixed(6)} indices=${JSON.stringify(r.selected_indices)} ties=${r.num_exact_ties}`);
    }
}
main();
