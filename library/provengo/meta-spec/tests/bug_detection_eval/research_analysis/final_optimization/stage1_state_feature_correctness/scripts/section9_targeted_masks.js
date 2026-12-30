// Stage 1, Section 9: targeted mask comparison around the 2-feature subset -- empty, each single
// feature alone, the 2-feature subset itself, original-5, all-12, every one-feature ADDITION to the
// 2-feature subset (10 masks), every one-feature REPLACEMENT in the 2-feature subset (20 masks: swap
// out BOOK_WITH_MULTIPLE_ACTIVE_HOLDS or USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS for one of the other 10).
// "Removal" from a 2-feature subset is just the single-feature-alone case, already included.
// Reuses the exact scoreFold/scoreMinK/scoreComplementary architectures from exhaustive_subset_sweep.js
// (same formulas, re-derived here only because the sweep script did not persist per-mask selections).
// ensemble-code.js is read-only (vm-sandbox require pattern).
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
if (ALL_12.length !== 12) throw new Error("expected 12, got " + ALL_12.length);
const IDX = {}; ALL_12.forEach((f, i) => IDX[f] = i);
const TWO_FEATURE_MASK = (1 << IDX["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"]) | (1 << IDX["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"]);
const ENSEMBLE_SIZE = 5;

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
    rec(0); return result;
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

// Masks of interest, each tagged with a human label.
function buildMaskList() {
    const masks = [];
    masks.push({ mask: 0, label: "empty_CTD_only" });
    for (let i = 0; i < 12; i++) masks.push({ mask: 1 << i, label: "single_" + ALL_12[i] });
    masks.push({ mask: TWO_FEATURE_MASK, label: "two_feature_subset" });
    masks.push({ mask: 0b000011111, label: "original_5" });
    masks.push({ mask: 4095, label: "all_12" });
    for (let i = 0; i < 12; i++) {
        if ((TWO_FEATURE_MASK >> i) & 1) continue;
        masks.push({ mask: TWO_FEATURE_MASK | (1 << i), label: "add_" + ALL_12[i] + "_to_two_feature" });
    }
    const bmh = IDX["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"], ulphd = IDX["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"];
    for (let i = 0; i < 12; i++) {
        if ((TWO_FEATURE_MASK >> i) & 1) continue;
        masks.push({ mask: (1 << i) | (1 << ulphd), label: "replace_BOOK_WITH_MULTIPLE_ACTIVE_HOLDS_with_" + ALL_12[i] });
        masks.push({ mask: (1 << i) | (1 << bmh), label: "replace_USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS_with_" + ALL_12[i] });
    }
    // dedupe by mask (labels kept as list per mask)
    const byMask = new Map();
    for (const m of masks) { if (!byMask.has(m.mask)) byMask.set(m.mask, []); byMask.get(m.mask).push(m.label); }
    return Array.from(byMask.entries()).map(([mask, labels]) => ({ mask, labels }));
}

function main() {
    const EC = loadEC();
    const poolsDir = path.resolve(FINAL_OPT, "overnight_research_campaign/data/pools");
    const combos = combinations(10, ENSEMBLE_SIZE); // 252
    const maskList = buildMaskList();
    const perPool = [];

    for (let p = 0; p < 12; p++) {
        const pool = JSON.parse(fs.readFileSync(path.join(poolsDir, `pool_${p}.json`), "utf8"));
        const hits = pool.map((t) => perTraceHits(EC, t));
        const comboData = combos.map((combo) => {
            const counts = {}; for (const f of ALL_12) counts[f] = 0;
            for (const i of combo) for (const f of ALL_12) counts[f] += hits[i][f];
            const ensemble = combo.map((i) => pool[i]);
            const ctd = EC.pilotObservationRecord(ensemble).ctd;
            return { counts, ctd, indices: combo };
        });
        function scoreFold(mask, cc) {
            let num = 0, den = 0;
            for (let i = 0; i < 12; i++) { if (!((mask >> i) & 1)) continue; const f = ALL_12[i]; const w = (i < 5) ? EC.PILOT_PROFILE_A[f] : 1; den += w; num += w * EC.pilotLogFreq(cc.counts[f], ENSEMBLE_SIZE); }
            const stateTerm = den > 0 ? num / den : 0;
            return 100 * (0.5 * stateTerm + 0.5 * cc.ctd);
        }
        function scoreMinK(mask, cc, k) {
            const active = []; for (let i = 0; i < 12; i++) if ((mask >> i) & 1) active.push(ALL_12[i]);
            if (active.length === 0) return 100 * (0.5 * 0 + 0.5 * cc.ctd);
            let sum = 0; for (const f of active) sum += Math.min(cc.counts[f], k) / k;
            return 100 * (0.5 * (sum / active.length) + 0.5 * cc.ctd);
        }
        function scoreComplementary(mask, cc) {
            let num5 = 0, den5 = 0;
            for (let i = 0; i < 5; i++) { if (!((mask >> i) & 1)) continue; const f = ALL_12[i]; const w = EC.PILOT_PROFILE_A[f]; den5 += w; num5 += w * EC.pilotLogFreq(cc.counts[f], ENSEMBLE_SIZE); }
            const stateTerm5 = den5 > 0 ? num5 / den5 : 0;
            const bonusActive = []; for (let i = 5; i < 12; i++) if ((mask >> i) & 1) bonusActive.push(ALL_12[i]);
            let bonusTerm = 0;
            if (bonusActive.length > 0) { let bsum = 0; for (const f of bonusActive) bsum += EC.pilotLogFreq(cc.counts[f], ENSEMBLE_SIZE); bonusTerm = bsum / bonusActive.length; }
            return 100 * (0.5 * stateTerm5 + 0.3 * cc.ctd + 0.2 * bonusTerm);
        }
        function selectBest(scoreFn) {
            let best = null, tied = [];
            for (let c = 0; c < combos.length; c++) { const s = scoreFn(comboData[c]); if (best === null || s > best + 1e-12) { best = s; tied = [c]; } else if (Math.abs(s - best) <= 1e-12) tied.push(c); }
            tied.sort((a, b) => a - b);
            return { comboIdx: tied[0], score: best, indices: combos[tied[0]] };
        }
        const twoFeatSel = { fold: selectBest((cc) => scoreFold(TWO_FEATURE_MASK, cc)), mink3: selectBest((cc) => scoreMinK(TWO_FEATURE_MASK, cc, 3)), comp: selectBest((cc) => scoreComplementary(TWO_FEATURE_MASK, cc)) };
        const results = [];
        for (const { mask, labels } of maskList) {
            const fold = selectBest((cc) => scoreFold(mask, cc));
            const mink3 = selectBest((cc) => scoreMinK(mask, cc, 3));
            const comp = selectBest((cc) => scoreComplementary(mask, cc));
            results.push({
                mask, labels,
                fold: { comboIdx: fold.comboIdx, indices: fold.indices, score: fold.score, changedVsTwoFeature: fold.comboIdx !== twoFeatSel.fold.comboIdx },
                mink3: { comboIdx: mink3.comboIdx, indices: mink3.indices, score: mink3.score, changedVsTwoFeature: mink3.comboIdx !== twoFeatSel.mink3.comboIdx },
                complementary: { comboIdx: comp.comboIdx, indices: comp.indices, score: comp.score, changedVsTwoFeature: comp.comboIdx !== twoFeatSel.comp.comboIdx },
            });
        }
        perPool.push({ pool: `pool_${p}`, two_feature_baseline: twoFeatSel, masks: results });
        console.log(`pool_${p} done`);
    }
    fs.writeFileSync(path.join(CAMPAIGN_DIR, "data", "section9_targeted_masks.json"), JSON.stringify({ all_12_features: ALL_12, two_feature_mask: TWO_FEATURE_MASK, per_pool: perPool }, null, 2));
    console.log("done");
}
main();
