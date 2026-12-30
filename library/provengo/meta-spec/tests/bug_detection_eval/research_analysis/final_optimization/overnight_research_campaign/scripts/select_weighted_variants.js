// Overnight campaign Part 7 (individual State weights) + Part 8 (State/CTD ratio): calls the REAL,
// UNMODIFIED helper functions ensemble-code.js's own hy3ProfileALogRankingFunction is built from
// (pilotObservationRecord, pilotHybridFrequencyImportance, pilotLogFreq, ctdParameterCoverageDetails)
// in a vm sandbox, exactly as select_all_functions.js already does for the top-level functions --
// NOT a reimplementation of the scoring math, a direct re-use of the production formula's own
// building blocks with a substituted weights object / state-CTD ratio. ensemble-code.js itself is
// never written to.
//
// IMPORTANT, confirmed by reading ensemble-code.js directly: STATE_FEATURES (the array these
// per-feature weight profiles index into) is a `const` fixed at the original 5 features
// (LOAN_BLOCKED, BOOK_LOANED_WITH_ACTIVE_HOLD, LOAN_AND_HOLD_SAME_PAIR,
// BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS). The real ranking/selection
// formulas have ALWAYS scored on all 5 via a frequency-importance profile (e.g. PILOT_PROFILE_A);
// the "2 retained State Features" from the Phase 6 ablation campaign govern a SEPARATE research-
// layer fault-EVALUATION adapter set, not the selection formula's own feature weighting. Part 7's
// "individual weights for the two retained Features" is therefore operationalised here as: hold
// the other 3 original features' weight at 0 and sweep the ratio between BOOK_WITH_MULTIPLE_ACTIVE_
// HOLDS and USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS specifically -- this is disclosed explicitly in the
// report, not silently assumed.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ENSEMBLE_CODE = path.resolve(__dirname, "../../../../../../ensemble-code.js");

function loadSandbox() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: function (name, fn) { return { name, contains: fn }; } }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = `\n;module.exports = { pilotObservationRecord, pilotHybridFrequencyImportance, pilotLogFreq, STATE_FEATURES };`;
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

function combinations(n, k) {
    const result = [], combo = [];
    function rec(start) { if (combo.length === k) { result.push(combo.slice()); return; } for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); } }
    rec(0);
    return result;
}

// Part 7: individual weights over the 2 retained features (other 3 originals pinned to 0), at a
// fixed 50/50 State/CTD split (same as the frozen baseline) so only the INTRA-state weighting varies.
const PART7_CONFIGS = {
    "A_50_50": { BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 0.5, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 0.5 },
    "B_70_30": { BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 0.7, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 0.3 },
    "C_30_70": { BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 0.3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 0.7 },
    "D_80_20": { BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 0.8, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 0.2 },
    "E_20_80": { BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 0.2, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 0.8 },
};
const OTHER_THREE = ["LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR"];

// Part 8: fixed PILOT_PROFILE_A-equivalent intra-state weighting (equal across all 5, the simplest
// neutral choice, since Part 8 is explicitly about the STATE/CTD axis, not intra-state weighting --
// "keep the State Feature configuration fixed during this comparison").
const PART8_RATIOS = { "r100_0": [1.0, 0.0], "r75_25": [0.75, 0.25], "r60_40": [0.6, 0.4], "r50_50": [0.5, 0.5], "r40_60": [0.4, 0.6], "r25_75": [0.25, 0.75], "r0_100": [0.0, 1.0] };

function scoreWithWeights(EC, ensemble, weights) {
    const r = EC.pilotObservationRecord(ensemble);
    const full = Object.assign({}, weights);
    for (const f of OTHER_THREE) if (!(f in full)) full[f] = 0;
    const stateScore = EC.pilotHybridFrequencyImportance(r, full, EC.pilotLogFreq);
    return { stateScore, ctd: r.ctd };
}

function selectBest(EC, pool, size, scoreFn) {
    const combos = combinations(pool.length, size);
    let best = null, bestCombo = null, tied = [];
    for (const combo of combos) {
        const ensemble = combo.map((i) => pool[i]);
        const s = scoreFn(ensemble);
        if (best === null || s > best + 1e-12) { best = s; tied = [combo]; }
        else if (Math.abs(s - best) <= 1e-12) tied.push(combo);
    }
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    return { score: best, selected_indices: tied[0], num_exact_ties: tied.length };
}

function main() {
    const poolPath = process.argv[2], outPath = process.argv[3];
    const EC = loadSandbox();
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    const out = { part7: {}, part8: {} };

    for (const [name, weights] of Object.entries(PART7_CONFIGS)) {
        out.part7[name] = selectBest(EC, pool, 5, (ens) => {
            const { stateScore, ctd } = scoreWithWeights(EC, ens, weights);
            return 100 * (0.5 * stateScore + 0.5 * ctd); // fixed 50/50 state/CTD for Part 7
        });
    }
    const equalWeights = { LOAN_BLOCKED: 0.2, BOOK_LOANED_WITH_ACTIVE_HOLD: 0.2, LOAN_AND_HOLD_SAME_PAIR: 0.2, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 0.2, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 0.2 };
    for (const [name, [wState, wCtd]] of Object.entries(PART8_RATIOS)) {
        out.part8[name] = selectBest(EC, pool, 5, (ens) => {
            const { stateScore, ctd } = scoreWithWeights(EC, ens, equalWeights);
            return 100 * (wState * stateScore + wCtd * ctd);
        });
    }
    fs.writeFileSync(outPath, JSON.stringify(out, null, 2));
    console.log(poolPath, "part7 distinct:", new Set(Object.values(out.part7).map(r => r.selected_indices.join(","))).size,
                "part8 distinct:", new Set(Object.values(out.part8).map(r => r.selected_indices.join(","))).size);
}
main();
