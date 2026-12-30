// Section 6: exhaustive 4096-subset (12-feature) score/selection-level screening, across 3
// "actual integrated Ranking mechanisms" per the brief: hy3ProfileALog-style (fold into one
// normalized sum), mink3-style (generalized to an arbitrary feature subset, same unweighted
// min(count,k)/k mechanism as the real pilotMinKState), and the existing
// complementaryStateCtdRankingFunction (original-5 state term + CTD term, both fixed/undiluted,
// plus an independent bonus term over whichever ADDITIONAL (non-original) features are in the
// subset). Compute-only: no SUT replay in this script. ensemble-code.js is read-only (vm-sandbox
// require pattern, same as every prior phase).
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
const ADVANCED_5 = AFE.ADVANCED_FEATURES; // 5 names, includes the reverse-order sibling + STRICT delete
const ALL_12 = ORIGINAL_5.concat(ADDITIONAL_2, ADVANCED_5);
if (ALL_12.length !== 12) throw new Error("expected 12 features, got " + ALL_12.length);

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
    rec(0);
    return result;
}

// All 4096 subsets of the 12 features, as bitmasks 0..4095. Bit i = feature ALL_12[i] included.
function allSubsets() {
    const subsets = [];
    for (let mask = 0; mask < 4096; mask++) subsets.push(mask);
    return subsets;
}

function perTraceHits(trace) {
    const markerSet = ecGlobal ? ecGlobal.pilotStateFeaturesHitByTrace(trace) : null;
    const seven = SEVEN_FEAT.evaluateTrace(trace);
    const adv = AFE.evaluateTrace(trace);
    const row = {};
    for (const f of ORIGINAL_5) row[f] = markerSet.has(f) ? 1 : 0;
    for (const f of ADDITIONAL_2) row[f] = seven[f] ? 1 : 0;
    for (const f of ADVANCED_5) row[f] = adv[f] ? 1 : 0;
    return row;
}

let ecGlobal = null;

function main() {
    ecGlobal = loadEC();
    const EC = ecGlobal;
    const poolsDir = path.resolve(FINAL_OPT, "overnight_research_campaign/data/pools");
    const combos = combinations(10, ENSEMBLE_SIZE); // 252
    const subsets = allSubsets();
    const t0 = Date.now();

    const perPoolResults = [];
    for (let p = 0; p < 12; p++) {
        const pool = JSON.parse(fs.readFileSync(path.join(poolsDir, `pool_${p}.json`), "utf8"));
        const hits = pool.map(perTraceHits); // 10 x 12
        // Precompute, per combo (252), the raw count for each of the 12 features, plus ctd.
        const comboCounts = combos.map((combo) => {
            const counts = {};
            for (const f of ALL_12) counts[f] = 0;
            for (const i of combo) for (const f of ALL_12) counts[f] += hits[i][f];
            const ensemble = combo.map((i) => pool[i]);
            const ctd = EC.pilotObservationRecord(ensemble).ctd;
            return { counts, ctd };
        });

        function scoreFold(mask, cc) {
            // Architecture A: fold whichever features are in `mask` into ONE normalized sum,
            // original-5 at their real PILOT_PROFILE_A weight, additional/advanced at weight 1.
            let num = 0, den = 0;
            for (let i = 0; i < 12; i++) {
                if (!((mask >> i) & 1)) continue;
                const f = ALL_12[i];
                const w = (i < 5) ? EC.PILOT_PROFILE_A[f] : 1;
                den += w;
                num += w * EC.pilotLogFreq(cc.counts[f], ENSEMBLE_SIZE);
            }
            const stateTerm = den > 0 ? num / den : 0;
            return 100 * (0.5 * stateTerm + 0.5 * cc.ctd);
        }
        function scoreMinK(mask, cc, k) {
            // Architecture B: mink3-style, generalized to the active subset -- unweighted mean of
            // min(count,k)/k over whichever features are in `mask` (k=3, matching real mink3).
            const active = [];
            for (let i = 0; i < 12; i++) if ((mask >> i) & 1) active.push(ALL_12[i]);
            if (active.length === 0) return 100 * (0.5 * 0 + 0.5 * cc.ctd);
            let sum = 0;
            for (const f of active) sum += Math.min(cc.counts[f], k) / k;
            const stateTerm = sum / active.length;
            return 100 * (0.5 * stateTerm + 0.5 * cc.ctd);
        }
        function scoreComplementary(mask, cc) {
            // Architecture C: complementaryStateCtdRankingFunction, generalized -- the original-5
            // state term and CTD term are UNDILUTED (always computed over whichever original
            // features are in `mask`, at their real PILOT_PROFILE_A weight, den = sum of those
            // weights only -- matching select_weighted_variants.js's "pin excluded weight to 0"
            // technique), CTD always included at its fixed 0.3 share, and the bonus term is the
            // unweighted mean of pilotLogFreq over whichever ADDITIONAL/ADVANCED features are in
            // `mask` (0 if none are).
            let num5 = 0, den5 = 0;
            for (let i = 0; i < 5; i++) {
                if (!((mask >> i) & 1)) continue;
                const f = ALL_12[i];
                const w = EC.PILOT_PROFILE_A[f];
                den5 += w;
                num5 += w * EC.pilotLogFreq(cc.counts[f], ENSEMBLE_SIZE);
            }
            const stateTerm5 = den5 > 0 ? num5 / den5 : 0;
            const bonusActive = [];
            for (let i = 5; i < 12; i++) if ((mask >> i) & 1) bonusActive.push(ALL_12[i]);
            let bonusTerm = 0;
            if (bonusActive.length > 0) {
                let bsum = 0;
                for (const f of bonusActive) bsum += EC.pilotLogFreq(cc.counts[f], ENSEMBLE_SIZE);
                bonusTerm = bsum / bonusActive.length;
            }
            return 100 * (0.5 * stateTerm5 + 0.3 * cc.ctd + 0.2 * bonusTerm);
        }

        function selectBest(scoreFn) {
            let best = null, tied = [];
            for (let c = 0; c < combos.length; c++) {
                const s = scoreFn(comboCounts[c]);
                if (best === null || s > best + 1e-12) { best = s; tied = [c]; }
                else if (Math.abs(s - best) <= 1e-12) tied.push(c);
            }
            tied.sort((a, b) => a - b);
            return { comboIdx: tied[0], score: best, numTies: tied.length };
        }

        // Full-12 reference selection per architecture (subset = all bits set, mask=4095).
        const fullFold = selectBest((cc) => scoreFold(4095, cc));
        const fullMinK = selectBest((cc) => scoreMinK(4095, cc, 3));
        const fullComp = selectBest((cc) => scoreComplementary(4095, cc));
        const realHy3 = (() => {
            let best = null, tied = [];
            for (let c = 0; c < combos.length; c++) {
                const ensemble = combos[c].map((i) => pool[i]);
                const s = EC.hy3ProfileALogRankingFunction(ensemble);
                if (best === null || s > best + 1e-12) { best = s; tied = [c]; }
                else if (Math.abs(s - best) <= 1e-12) tied.push(c);
            }
            tied.sort((a, b) => a - b);
            return tied[0];
        })();

        const distinctByArch = { fold: new Set(), mink: new Set(), comp: new Set() };
        let changedVsFullFold = 0, changedVsFullMinK = 0, changedVsFullComp = 0;
        let changedVsRealHy3Fold = 0;

        for (const mask of subsets) {
            const selFold = selectBest((cc) => scoreFold(mask, cc));
            const selMinK = selectBest((cc) => scoreMinK(mask, cc, 3));
            const selComp = selectBest((cc) => scoreComplementary(mask, cc));
            distinctByArch.fold.add(selFold.comboIdx);
            distinctByArch.mink.add(selMinK.comboIdx);
            distinctByArch.comp.add(selComp.comboIdx);
            if (selFold.comboIdx !== fullFold.comboIdx) changedVsFullFold++;
            if (selMinK.comboIdx !== fullMinK.comboIdx) changedVsFullMinK++;
            if (selComp.comboIdx !== fullComp.comboIdx) changedVsFullComp++;
            if (selFold.comboIdx !== realHy3) changedVsRealHy3Fold++;
        }

        perPoolResults.push({
            pool: `pool_${p}`,
            distinct_selected_ensembles: {
                fold: distinctByArch.fold.size, mink3_generalized: distinctByArch.mink.size,
                complementary: distinctByArch.comp.size,
            },
            subsets_changing_selection_vs_full12: {
                fold: changedVsFullFold, mink3_generalized: changedVsFullMinK, complementary: changedVsFullComp,
            },
            subsets_changing_selection_vs_real_hy3: changedVsRealHy3Fold,
            full12_combo_idx: { fold: fullFold.comboIdx, mink3_generalized: fullMinK.comboIdx, complementary: fullComp.comboIdx, real_hy3: realHy3 },
        });
        console.log(`pool_${p} done (${((Date.now() - t0) / 1000).toFixed(1)}s elapsed)`);
    }

    const out = { all_12_features: ALL_12, total_subsets: 4096, ensemble_size: ENSEMBLE_SIZE, per_pool: perPoolResults, elapsed_sec: (Date.now() - t0) / 1000 };
    fs.writeFileSync(path.join(CAMPAIGN_DIR, "data", "exhaustive_subset_sweep.json"), JSON.stringify(out, null, 2));
    console.log("TOTAL elapsed:", out.elapsed_sec, "sec");
}
main();
