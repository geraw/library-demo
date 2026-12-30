// Sections 6/7: targeted, named-configuration analysis (leave-one-out from the full 12, individual
// single-feature masks, and the historically-named configurations) across the same 3 architectures
// as exhaustive_subset_sweep.js, but with full selected-index detail per mask so we can tell exactly
// WHICH feature's removal/addition changes selection, and compare selected ensembles against the
// already-replayed cache to find which ones need NEW real replay vs. can reuse existing results.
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
const ENSEMBLE_SIZE = 5;
const FULL_MASK = 4095;

function featMask(names) { let m = 0; for (const n of names) m |= (1 << ALL_12.indexOf(n)); return m; }

const NAMED_CONFIGS = {
    original_5: featMask(ORIGINAL_5),
    phase6_two_retained: featMask(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"]),
    seven_feature_D: featMask(ORIGINAL_5.concat(ADDITIONAL_2)),
    phase9_two_plus_five_advanced: featMask(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"].concat(ADVANCED_5)),
    all_12: FULL_MASK,
};

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = "\n;module.exports = { hy3ProfileALogRankingFunction, pilotObservationRecord, pilotStateFeaturesHitByTrace, pilotHybridFrequencyImportance, pilotFeatureCount, pilotLogFreq, PILOT_PROFILE_A, STATE_FEATURES };";
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}
function combinations(n, k) {
    const result = [], combo = [];
    function rec(start) { if (combo.length === k) { result.push(combo.slice()); return; } for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); } }
    rec(0);
    return result;
}
function perTraceHits(EC, trace) {
    const markerSet = EC.pilotStateFeaturesHitByTrace(trace);
    const seven = SEVEN_FEAT.evaluateTrace(trace);
    const adv = AFE.evaluateTrace(trace);
    const row = {};
    for (const f of ORIGINAL_5) row[f] = markerSet.has(f) ? 1 : 0;
    for (const f of ADDITIONAL_2) row[f] = seven[f] ? 1 : 0;
    for (const f of ADVANCED_5) row[f] = adv[f] ? 1 : 0;
    return row;
}

function scoreFold(EC, mask, counts, ctd) {
    let num = 0, den = 0;
    for (let i = 0; i < 12; i++) { if (!((mask >> i) & 1)) continue; const f = ALL_12[i]; const w = (i < 5) ? EC.PILOT_PROFILE_A[f] : 1; den += w; num += w * EC.pilotLogFreq(counts[f], ENSEMBLE_SIZE); }
    const st = den > 0 ? num / den : 0;
    return 100 * (0.5 * st + 0.5 * ctd);
}
function scoreComplementary(EC, mask, counts, ctd) {
    let num5 = 0, den5 = 0;
    for (let i = 0; i < 5; i++) { if (!((mask >> i) & 1)) continue; const f = ALL_12[i]; const w = EC.PILOT_PROFILE_A[f]; den5 += w; num5 += w * EC.pilotLogFreq(counts[f], ENSEMBLE_SIZE); }
    const st5 = den5 > 0 ? num5 / den5 : 0;
    const bonusActive = []; for (let i = 5; i < 12; i++) if ((mask >> i) & 1) bonusActive.push(ALL_12[i]);
    let bonus = 0; if (bonusActive.length) { let s = 0; for (const f of bonusActive) s += EC.pilotLogFreq(counts[f], ENSEMBLE_SIZE); bonus = s / bonusActive.length; }
    return 100 * (0.5 * st5 + 0.3 * ctd + 0.2 * bonus);
}

function selectBest(combos, comboCounts, scoreFn) {
    let best = null, tied = [];
    for (let c = 0; c < combos.length; c++) {
        const s = scoreFn(comboCounts[c]);
        if (best === null || s > best + 1e-12) { best = s; tied = [c]; }
        else if (Math.abs(s - best) <= 1e-12) tied.push(c);
    }
    tied.sort((a, b) => a - b);
    return { combo: combos[tied[0]], score: best, numTies: tied.length };
}

function main() {
    const EC = loadEC();
    const poolsDir = path.resolve(FINAL_OPT, "overnight_research_campaign/data/pools");
    const combos = combinations(10, ENSEMBLE_SIZE);
    const out = { all_12_features: ALL_12, named_configs: NAMED_CONFIGS, per_pool: [] };

    for (let p = 0; p < 12; p++) {
        const pool = JSON.parse(fs.readFileSync(path.join(poolsDir, `pool_${p}.json`), "utf8"));
        const hits = pool.map((t) => perTraceHits(EC, t));
        const comboCounts = combos.map((combo) => {
            const counts = {}; for (const f of ALL_12) counts[f] = 0;
            for (const i of combo) for (const f of ALL_12) counts[f] += hits[i][f];
            const ensemble = combo.map((i) => pool[i]);
            return { counts, ctd: EC.pilotObservationRecord(ensemble).ctd };
        });

        const named = {};
        for (const [name, mask] of Object.entries(NAMED_CONFIGS)) {
            named[name] = {
                fold: selectBest(combos, comboCounts, (cc) => scoreFold(EC, mask, cc.counts, cc.ctd)).combo,
                complementary: selectBest(combos, comboCounts, (cc) => scoreComplementary(EC, mask, cc.counts, cc.ctd)).combo,
            };
        }

        const leaveOneOut = {};
        for (let i = 0; i < 12; i++) {
            const mask = FULL_MASK & ~(1 << i);
            const fold = selectBest(combos, comboCounts, (cc) => scoreFold(EC, mask, cc.counts, cc.ctd)).combo;
            const comp = selectBest(combos, comboCounts, (cc) => scoreComplementary(EC, mask, cc.counts, cc.ctd)).combo;
            leaveOneOut[ALL_12[i]] = {
                fold, complementary: comp,
                fold_changed_vs_full12: JSON.stringify(fold) !== JSON.stringify(named.all_12.fold),
                complementary_changed_vs_full12: JSON.stringify(comp) !== JSON.stringify(named.all_12.complementary),
            };
        }

        const singleFeature = {};
        for (let i = 0; i < 12; i++) {
            const mask = 1 << i;
            singleFeature[ALL_12[i]] = {
                fold: selectBest(combos, comboCounts, (cc) => scoreFold(EC, mask, cc.counts, cc.ctd)).combo,
                complementary: selectBest(combos, comboCounts, (cc) => scoreComplementary(EC, mask, cc.counts, cc.ctd)).combo,
            };
        }

        out.per_pool.push({ pool: `pool_${p}`, named, leave_one_out_from_full12: leaveOneOut, single_feature_alone: singleFeature });
        console.log(`pool_${p} done`);
    }

    fs.writeFileSync(path.join(CAMPAIGN_DIR, "data", "targeted_configs_analysis.json"), JSON.stringify(out, null, 2));
    console.log("wrote targeted_configs_analysis.json");
}
main();
