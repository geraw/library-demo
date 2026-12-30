// Stage 1.3 - Exhaustive Numerical Ranking Integration Validation.
// Independent-reference numerical tests for all relevant Ranking architectures. ensemble-code.js
// is read-only throughout (vm-sandbox require pattern, same as every prior phase in this campaign).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const STAGE_DIR = path.resolve(__dirname, "..");
const FINAL_OPT = path.resolve(STAGE_DIR, "..");
const ENSEMBLE_CODE = path.resolve(FINAL_OPT, "../../../../ensemble-code.js");
const POOLS_DIR = path.resolve(FINAL_OPT, "overnight_research_campaign/data/pools");

function loadEC() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = { bp: { EventSet: (name, fn) => ({ name, contains: fn }) }, module: {}, exports: {}, console };
    vm.createContext(sandbox);
    const expose = "\n;module.exports = { combinedCoverageFunctionV3, coverageBreakdownV3, ws1BalancedRankingFunction, " +
        "mink2RankingFunction, mink3RankingFunction, mink5RankingFunction, iw2ProfileBRankingFunction, " +
        "hy2ProfileBLinearRankingFunction, hy3ProfileALogRankingFunction, pilotObservationRecord, " +
        "pilotHybridFrequencyImportance, pilotImportanceWeightedPresence, pilotMinKState, pilotLogFreq, " +
        "pilotLinearFreq, pilotFeatureCount, pilotStateFeaturesHitByTrace, distinctStateFeaturesHit, " +
        "STATE_FEATURES, PILOT_PROFILE_A, PILOT_PROFILE_B, ctdParameterCoverageFunction, " +
        "ctdParameterCoverageDetails, CTD_UNIVERSE_SIZE };";
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

// ---------------------------------------------------------------------------
// Independent reference math, derived fresh from the stated mathematical definitions (never
// calls or copies the real ensemble-code.js functions). Separate module-local namespace `REF`.
// ---------------------------------------------------------------------------
const REF = {
    logFreq(count, size) { return size > 0 ? Math.log(1 + count) / Math.log(1 + size) : 0; },
    linearFreq(count, size) { return size > 0 ? count / size : 0; },
    hybrid(weights, counts, size, freqFn) {
        let num = 0, den = 0;
        for (const f of Object.keys(weights)) {
            const w = weights[f];
            den += w;
            num += w * freqFn(counts[f] || 0, size);
        }
        return num / den; // intentionally NOT guarded -- real code isn't either; we want to see 0/0.
    },
    importancePresence(weights, counts) {
        let num = 0, den = 0;
        for (const f of Object.keys(weights)) {
            const w = weights[f];
            den += w;
            if ((counts[f] || 0) >= 1) num += w;
        }
        return num / den;
    },
    minK(features, counts, k) {
        let sum = 0;
        for (const f of features) sum += Math.min(counts[f] || 0, k) / k;
        return sum / features.length;
    },
    unionCoverage(features, counts) {
        let hit = 0;
        for (const f of features) if ((counts[f] || 0) >= 1) hit++;
        return hit / features.length;
    },
};

const ORIGINAL_5 = ["LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"];
const PROFILE_A = { LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 3, LOAN_AND_HOLD_SAME_PAIR: 3, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1 };
const PROFILE_B = { LOAN_BLOCKED: 2, BOOK_LOANED_WITH_ACTIVE_HOLD: 1, LOAN_AND_HOLD_SAME_PAIR: 2, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 1, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 4 };

// Synthetic marker-only trace builder. Each trace = array of Ctrl/marker events, zero REST events
// => ctd is guaranteed 0 for any ensemble built purely from these (classifyCtdCombination returns
// null for any non-REST event, confirmed by reading ensemble-code.js:273-279 directly).
function markerTrace(markers) { return markers.map((m) => ({ data: { lib: "Ctrl", verb: "marker", value: m } })); }
function makeEnsembleFromCounts(countsByFeature, size) {
    // Distributes `count` occurrences of feature f across the first `count` of `size` traces.
    const traces = Array.from({ length: size }, () => []);
    for (const f of Object.keys(countsByFeature)) {
        const c = countsByFeature[f];
        for (let i = 0; i < c; i++) traces[i].push(f);
    }
    return traces.map(markerTrace);
}

const results = { synthetic: [], real_pool: {}, inclusion_exclusion: [], denominator: [], defects: [] };
let total = 0, passed = 0, failed = 0;
function check(name, expected, actual, tol) {
    tol = tol === undefined ? 1e-9 : tol;
    total++;
    const bothNaN = Number.isNaN(expected) && Number.isNaN(actual);
    const ok = bothNaN || Math.abs(expected - actual) <= tol;
    if (ok) passed++; else failed++;
    const rec = { name, expected, actual, abs_error: Math.abs(expected - actual), pass: ok };
    results.synthetic.push(rec);
    if (!ok) console.log("FAIL", JSON.stringify(rec));
    return ok;
}

function main() {
    const EC = loadEC();

    // ================= SECTION 4: controlled synthetic numerical cases =================
    // Case A: all absent.
    {
        const ens = makeEnsembleFromCounts({}, 5);
        const r = EC.pilotObservationRecord(ens);
        check("A_all_absent_stateTerm", REF.hybrid(PROFILE_A, {}, 5, REF.logFreq), EC.pilotHybridFrequencyImportance(r, EC.PILOT_PROFILE_A, EC.pilotLogFreq));
        check("A_all_absent_hy3_score", 0, EC.hy3ProfileALogRankingFunction(ens));
        check("A_all_absent_ctd_is_zero", 0, r.ctd);
    }
    // Case B1-B5: each feature present individually, count=1, size=5.
    for (const f of ORIGINAL_5) {
        const ens = makeEnsembleFromCounts({ [f]: 1 }, 5);
        const r = EC.pilotObservationRecord(ens);
        const expected = REF.hybrid(PROFILE_A, { [f]: 1 }, 5, REF.logFreq);
        check(`B_${f}_alone_count1`, expected, EC.pilotHybridFrequencyImportance(r, EC.PILOT_PROFILE_A, EC.pilotLogFreq));
    }
    // Case C1-C5: each feature absent individually while the other 4 are present at count=1.
    for (const absentF of ORIGINAL_5) {
        const counts = {};
        for (const f of ORIGINAL_5) if (f !== absentF) counts[f] = 1;
        const ens = makeEnsembleFromCounts(counts, 5);
        const r = EC.pilotObservationRecord(ens);
        const expected = REF.hybrid(PROFILE_A, counts, 5, REF.logFreq);
        check(`C_${absentF}_missing_others_present`, expected, EC.pilotHybridFrequencyImportance(r, EC.PILOT_PROFILE_A, EC.pilotLogFreq));
    }
    // Case D: multiple present, mixed counts (LOAN_BLOCKED=2, BOOK_LOANED_WITH_ACTIVE_HOLD=3), size=5.
    {
        const counts = { LOAN_BLOCKED: 2, BOOK_LOANED_WITH_ACTIVE_HOLD: 3 };
        const ens = makeEnsembleFromCounts(counts, 5);
        const r = EC.pilotObservationRecord(ens);
        check("D_mixed_counts", REF.hybrid(PROFILE_A, counts, 5, REF.logFreq), EC.pilotHybridFrequencyImportance(r, EC.PILOT_PROFILE_A, EC.pilotLogFreq));
    }
    // Case E: different ensemble sizes - size=3 saturated (count=3/3), size=10 partial (count=5/10).
    {
        const ens3 = makeEnsembleFromCounts({ BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3 }, 3);
        const r3 = EC.pilotObservationRecord(ens3);
        check("E_size3_saturated", REF.hybrid(PROFILE_A, { BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3 }, 3, REF.logFreq), EC.pilotHybridFrequencyImportance(r3, EC.PILOT_PROFILE_A, EC.pilotLogFreq));
        check("E_size3_saturated_equals_1.0_contribution", 1.0, REF.logFreq(3, 3));
        const ens10 = makeEnsembleFromCounts({ USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 5 }, 10);
        const r10 = EC.pilotObservationRecord(ens10);
        check("E_size10_partial", REF.hybrid(PROFILE_A, { USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 5 }, 10, REF.logFreq), EC.pilotHybridFrequencyImportance(r10, EC.PILOT_PROFILE_A, EC.pilotLogFreq));
    }
    // Case F: identical scores by symmetry (two weight-1 features, same count/size, must tie exactly).
    {
        const ensLB = makeEnsembleFromCounts({ LOAN_BLOCKED: 1 }, 5);
        const ensUL = makeEnsembleFromCounts({ USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1 }, 5);
        const sLB = EC.pilotHybridFrequencyImportance(EC.pilotObservationRecord(ensLB), EC.PILOT_PROFILE_A, EC.pilotLogFreq);
        const sUL = EC.pilotHybridFrequencyImportance(EC.pilotObservationRecord(ensUL), EC.PILOT_PROFILE_A, EC.pilotLogFreq);
        check("F_symmetric_weight1_features_tie_exactly", sLB, sUL, 0); // exact, not just within tolerance
    }
    // Case G: zero-denominator edge case - all five weights pinned to 0 (never occurs in any real
    // experiment config used so far, but a genuine numerical-robustness case worth documenting).
    {
        const allZero = { LOAN_BLOCKED: 0, BOOK_LOANED_WITH_ACTIVE_HOLD: 0, LOAN_AND_HOLD_SAME_PAIR: 0, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 0, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 0 };
        const ens = makeEnsembleFromCounts({ LOAN_BLOCKED: 3 }, 5);
        const r = EC.pilotObservationRecord(ens);
        const actual = EC.pilotHybridFrequencyImportance(r, allZero, EC.pilotLogFreq);
        check("G_all_weights_zero_yields_NaN", NaN, actual);
        results.denominator.push({ case: "all_weights_zero", den_formula: "sum(weights)=0", num_formula: "sum(w*freq)=0", result: "0/0 = NaN", is_defect: false, note: "Never occurs in any real experiment config used in this campaign (every profile has >=1 nonzero weight); disclosed as a real but currently-unreachable fragility for future LLM-generated weight profiles." });
    }
    // Case H: maximum valid input - every original feature saturated (count=size=5).
    {
        const maxCounts = {}; for (const f of ORIGINAL_5) maxCounts[f] = 5;
        const ens = makeEnsembleFromCounts(maxCounts, 5);
        const r = EC.pilotObservationRecord(ens);
        check("H_all_saturated_stateTerm_is_1.0", 1.0, EC.pilotHybridFrequencyImportance(r, EC.PILOT_PROFILE_A, EC.pilotLogFreq));
        check("H_all_saturated_hy3_score_is_50", 50.0, EC.hy3ProfileALogRankingFunction(ens));
    }
    // Case I: invalid/missing input - weights object missing one of the 5 keys.
    {
        const incompleteWeights = { LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 3, LOAN_AND_HOLD_SAME_PAIR: 3, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3 }; // USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS missing
        const ens = makeEnsembleFromCounts({ LOAN_BLOCKED: 1 }, 5);
        const r = EC.pilotObservationRecord(ens);
        const actual = EC.pilotHybridFrequencyImportance(r, incompleteWeights, EC.pilotLogFreq);
        check("I_missing_weight_key_NaN_poisons_whole_score", NaN, actual);
        results.denominator.push({ case: "missing_weight_key", note: "A single undefined weight (den += undefined) poisons the ENTIRE denominator with NaN for all 5 features, not just the missing one's contribution -- confirmed: this is NOT an isolated/limited effect. Real numerical fragility, disclosed as a caution for future LLM-generated weight profiles: always provide all keys explicitly.", is_defect: false, scope: "research-layer caller discipline, not a bug in pilotHybridFrequencyImportance itself -- the function has no obligation to validate its caller's weights object." });
    }

    // ================= SECTION 2/5: document and verify the 5 required architectures =================
    // combinedCoverageFunctionV3 (Production) vs ws1BalancedRankingFunction -- claimed mathematically
    // identical (both 50/50 union-based state coverage + CTD). Verify with a mixed synthetic ensemble.
    {
        const ens = makeEnsembleFromCounts({ LOAN_BLOCKED: 1, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 2 }, 5);
        const prod = EC.combinedCoverageFunctionV3(ens);
        const ws1 = EC.ws1BalancedRankingFunction(ens);
        check("ws1Balanced_bit_identical_to_Production", prod, ws1, 0);
        const breakdown = EC.coverageBreakdownV3(ens);
        const r = EC.pilotObservationRecord(ens);
        check("Production_state_term_equals_pilot_record_state", breakdown.state, r.state, 0);
    }
    // mink2/mink3/mink5 against REF.minK.
    {
        const counts = { LOAN_BLOCKED: 2, BOOK_LOANED_WITH_ACTIVE_HOLD: 4, LOAN_AND_HOLD_SAME_PAIR: 1 };
        const ens = makeEnsembleFromCounts(counts, 5);
        const r = EC.pilotObservationRecord(ens);
        for (const k of [2, 3, 5]) {
            const expected = REF.minK(ORIGINAL_5, counts, k);
            check(`mink${k}_generalized_stateTerm`, expected, EC.pilotMinKState(r, k));
            check(`mink${k}RankingFunction_full_score`, 100 * (0.5 * expected + 0.5 * r.ctd), EC[`mink${k}RankingFunction`](ens));
        }
    }
    // iw2ProfileB (presence-weighted, NOT frequency) and hy2ProfileBLinear.
    {
        const counts = { LOAN_BLOCKED: 1, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 3 };
        const ens = makeEnsembleFromCounts(counts, 5);
        const r = EC.pilotObservationRecord(ens);
        check("iw2ProfileB_presence_term", REF.importancePresence(PROFILE_B, counts), EC.pilotImportanceWeightedPresence(r, EC.PILOT_PROFILE_B));
        check("iw2ProfileB_full_score_70_30", 100 * (0.7 * REF.importancePresence(PROFILE_B, counts) + 0.3 * r.ctd), EC.iw2ProfileBRankingFunction(ens));
        check("hy2ProfileBLinear_stateTerm", REF.hybrid(PROFILE_B, counts, 5, REF.linearFreq), EC.pilotHybridFrequencyImportance(r, EC.PILOT_PROFILE_B, EC.pilotLinearFreq));
        check("hy2ProfileBLinear_full_score_60_40", 100 * (0.6 * REF.hybrid(PROFILE_B, counts, 5, REF.linearFreq) + 0.4 * r.ctd), EC.hy2ProfileBLinearRankingFunction(ens));
    }
    // Explicitly confirm iw2ProfileB is NOT the same formula as presence via log/linear frequency
    // (different mechanism: presence-only, not damped by count) -- a real, source-grounded fact,
    // not assumed from a prior report's citation.
    {
        const counts = { LOAN_BLOCKED: 1 }; // presence=true either way
        const countsHigh = { LOAN_BLOCKED: 4 }; // presence still true, but frequency differs
        const ens1 = makeEnsembleFromCounts(counts, 5);
        const ens2 = makeEnsembleFromCounts(countsHigh, 5);
        const p1 = EC.iw2ProfileBRankingFunction(ens1), p2 = EC.iw2ProfileBRankingFunction(ens2);
        check("iw2ProfileB_presence_only_insensitive_to_count_change", p1, p2, 0); // same presence -> identical score, confirms presence-not-frequency mechanism
    }

    // ================= Research-layer architectures: fold / mink3_generalized / complementary =================
    // Independently re-derived here (not copied from section9_targeted_masks.js's closures, which
    // are not exported) -- same mathematical form the prior session's script used, cross-checked
    // against real production building blocks on real pool data below.
    const ADDITIONAL_2 = require(path.resolve(FINAL_OPT, "../../real_fault_detection_sprint/src/seven_feature_evaluator.js"));
    const AFE = require(path.resolve(FINAL_OPT, "phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js"));
    const ADVANCED_5 = AFE.ADVANCED_FEATURES;
    const ADDITIONAL_2_NAMES = ["CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS", "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"];
    const ALL_12 = ORIGINAL_5.concat(ADDITIONAL_2_NAMES, ADVANCED_5);
    if (ALL_12.length !== 12) throw new Error("expected 12 features, got " + ALL_12.length);

    function perTraceHits(EC, trace) {
        const markerSet = EC.pilotStateFeaturesHitByTrace(trace);
        const seven = ADDITIONAL_2.evaluateTrace(trace);
        const adv = AFE.evaluateTrace(trace);
        const row = {};
        for (const f of ORIGINAL_5) row[f] = markerSet.has(f) ? 1 : 0;
        for (const f of ADDITIONAL_2_NAMES) row[f] = seven[f] ? 1 : 0;
        for (const f of ADVANCED_5) row[f] = adv[f] ? 1 : 0;
        return row;
    }
    function scoreFold(EC, activeSet, counts, ctd, size) {
        let num = 0, den = 0;
        for (const f of ALL_12) {
            if (!activeSet.has(f)) continue;
            const w = ORIGINAL_5.includes(f) ? PROFILE_A[f] : 1;
            den += w; num += w * EC.pilotLogFreq(counts[f] || 0, size);
        }
        const stateTerm = den > 0 ? num / den : 0;
        return 100 * (0.5 * stateTerm + 0.5 * ctd);
    }
    function scoreComplementary(EC, activeSet, counts, ctd, size) {
        let num5 = 0, den5 = 0;
        for (const f of ORIGINAL_5) { if (!activeSet.has(f)) continue; const w = PROFILE_A[f]; den5 += w; num5 += w * EC.pilotLogFreq(counts[f] || 0, size); }
        const stateTerm5 = den5 > 0 ? num5 / den5 : 0;
        const bonusFeatures = ALL_12.slice(5).filter((f) => activeSet.has(f));
        let bonusTerm = 0;
        if (bonusFeatures.length > 0) { let b = 0; for (const f of bonusFeatures) b += EC.pilotLogFreq(counts[f] || 0, size); bonusTerm = b / bonusFeatures.length; }
        return 100 * (0.5 * stateTerm5 + 0.3 * ctd + 0.2 * bonusTerm);
    }

    // ================= SECTION 7: exhaustive real-pool verification =================
    function combinations(n, k) {
        const result = [], combo = [];
        function rec(start) { if (combo.length === k) { result.push(combo.slice()); return; } for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); } }
        rec(0); return result;
    }
    const ENSEMBLE_SIZE = 5;
    const combos = combinations(10, ENSEMBLE_SIZE); // 252
    const TWO_FEATURE_SET = new Set(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"]);
    const ORIGINAL_5_SET = new Set(ORIGINAL_5);
    const ALL_12_SET = new Set(ALL_12);

    for (const poolName of ["pool_0", "pool_1"]) {
        const pool = JSON.parse(fs.readFileSync(path.join(POOLS_DIR, poolName + ".json"), "utf8"));
        const hits = pool.map((t) => perTraceHits(EC, t));
        let mismatches_original5 = 0, mismatches_twofeat_vs_direct = 0, exclusion_violations = 0;
        const perCombo = [];
        for (const combo of combos) {
            const counts = {}; for (const f of ALL_12) counts[f] = 0;
            for (const i of combo) for (const f of ALL_12) counts[f] += hits[i][f];
            const ensemble = combo.map((i) => pool[i]);
            const ctd = EC.pilotObservationRecord(ensemble).ctd;

            // (a) fold over original-5 must EXACTLY equal the real production hy3ProfileALogRankingFunction.
            const realScore = EC.hy3ProfileALogRankingFunction(ensemble);
            const foldScore = scoreFold(EC, ORIGINAL_5_SET, counts, ctd, ENSEMBLE_SIZE);
            if (Math.abs(realScore - foldScore) > 1e-9) mismatches_original5++;

            // (b) two-feature research configuration via DIRECT real pilotHybridFrequencyImportance
            // call (3 weights pinned to 0) must exactly equal the independent scoreFold restricted
            // to the same two-feature mask.
            const pinnedWeights = { LOAN_BLOCKED: 0, BOOK_LOANED_WITH_ACTIVE_HOLD: 0, LOAN_AND_HOLD_SAME_PAIR: 0, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: PROFILE_A.BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: PROFILE_A.USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS };
            const record = EC.pilotObservationRecord(ensemble);
            const directTwoFeatStateTerm = EC.pilotHybridFrequencyImportance(record, pinnedWeights, EC.pilotLogFreq);
            const directTwoFeatScore = 100 * (0.5 * directTwoFeatStateTerm + 0.5 * ctd);
            const foldTwoFeatScore = scoreFold(EC, TWO_FEATURE_SET, counts, ctd, ENSEMBLE_SIZE);
            if (Math.abs(directTwoFeatScore - foldTwoFeatScore) > 1e-9) mismatches_twofeat_vs_direct++;

            perCombo.push({ combo, realScore, foldScore, directTwoFeatScore });
        }

        // (c) exclusion test: for TWO real, DIFFERENT ensembles sharing identical two-feature counts
        // but differing in the 3 excluded original features' counts, the pinned-weight score must be
        // bit-identical. Find two combos from this pool with equal BOOK_WITH_MULTIPLE_ACTIVE_HOLDS and
        // USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS counts but different counts for the other 3.
        const byTwoFeatSignature = new Map();
        for (let idx = 0; idx < combos.length; idx++) {
            const combo = combos[idx];
            const counts = {}; for (const f of ALL_12) counts[f] = 0;
            for (const i of combo) for (const f of ALL_12) counts[f] += hits[i][f];
            const sig = counts.BOOK_WITH_MULTIPLE_ACTIVE_HOLDS + "_" + counts.USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS;
            if (!byTwoFeatSignature.has(sig)) byTwoFeatSignature.set(sig, []);
            byTwoFeatSignature.get(sig).push({ idx, counts });
        }
        let foundExclusionPair = false;
        for (const [sig, group] of byTwoFeatSignature) {
            if (group.length < 2) continue;
            const a = group[0], b = group.find((x) => x.counts.LOAN_BLOCKED !== a.counts.LOAN_BLOCKED || x.counts.BOOK_LOANED_WITH_ACTIVE_HOLD !== a.counts.BOOK_LOANED_WITH_ACTIVE_HOLD || x.counts.LOAN_AND_HOLD_SAME_PAIR !== a.counts.LOAN_AND_HOLD_SAME_PAIR);
            if (!b) continue;
            foundExclusionPair = true;
            const ensA = combos[a.idx].map((i) => pool[i]), ensB = combos[b.idx].map((i) => pool[i]);
            const recA = EC.pilotObservationRecord(ensA), recB = EC.pilotObservationRecord(ensB);
            const pinnedWeights = { LOAN_BLOCKED: 0, BOOK_LOANED_WITH_ACTIVE_HOLD: 0, LOAN_AND_HOLD_SAME_PAIR: 0, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1 };
            const sA = EC.pilotHybridFrequencyImportance(recA, pinnedWeights, EC.pilotLogFreq);
            const sB = EC.pilotHybridFrequencyImportance(recB, pinnedWeights, EC.pilotLogFreq);
            if (Math.abs(sA - sB) > 1e-12) { exclusion_violations++; results.inclusion_exclusion.push({ pool: poolName, sig, comboA: combos[a.idx], comboB: combos[b.idx], countsA: a.counts, countsB: b.counts, stateTermA: sA, stateTermB: sB, VIOLATION: true }); }
            else results.inclusion_exclusion.push({ pool: poolName, sig, comboA: combos[a.idx], comboB: combos[b.idx], countsA: a.counts, countsB: b.counts, stateTermA: sA, stateTermB: sB, VIOLATION: false });
            break; // one confirmed pair per pool is sufficient evidence; keep runtime small
        }

        // (d) selection verification: real selector's argmax for original-5-equivalent (= the real
        // production hy3 function itself) vs. independently computed argmax over the fold formula.
        function selectBest(scoreFn) {
            let best = null, tiedIdx = [];
            for (let c = 0; c < combos.length; c++) { const s = scoreFn(c); if (best === null || s > best + 1e-12) { best = s; tiedIdx = [c]; } else if (Math.abs(s - best) <= 1e-12) tiedIdx.push(c); }
            tiedIdx.sort((x, y) => { const a2 = combos[x], b2 = combos[y]; for (let i = 0; i < a2.length; i++) if (a2[i] !== b2[i]) return a2[i] - b2[i]; return 0; });
            return { chosen: tiedIdx[0], numTies: tiedIdx.length, score: best };
        }
        const realSel = selectBest((c) => EC.hy3ProfileALogRankingFunction(combos[c].map((i) => pool[i])));
        const foldSel = selectBest((c) => perCombo[c].foldScore);
        const selectionMatches = realSel.chosen === foldSel.chosen;

        results.real_pool[poolName] = {
            combos_checked: combos.length,
            mismatches_fold_vs_real_hy3: mismatches_original5,
            mismatches_twofeat_direct_vs_fold: mismatches_twofeat_vs_direct,
            exclusion_pair_found: foundExclusionPair,
            exclusion_violations: exclusion_violations,
            selection_matches: selectionMatches,
            real_selected_combo: combos[realSel.chosen], real_selected_score: realSel.score, real_num_ties: realSel.numTies,
            fold_selected_combo: combos[foldSel.chosen], fold_selected_score: foldSel.score, fold_num_ties: foldSel.numTies,
        };
        total += 4; passed += (mismatches_original5 === 0 ? 1 : 0) + (mismatches_twofeat_vs_direct === 0 ? 1 : 0) + (exclusion_violations === 0 ? 1 : 0) + (selectionMatches ? 1 : 0);
        failed += (mismatches_original5 > 0 ? 1 : 0) + (mismatches_twofeat_vs_direct > 0 ? 1 : 0) + (exclusion_violations > 0 ? 1 : 0) + (selectionMatches ? 0 : 1);
        console.log(poolName, JSON.stringify(results.real_pool[poolName]));
    }

    results.summary = { total, passed, failed, pass_rate: passed / total };
    fs.writeFileSync(path.join(STAGE_DIR, "data", "numerical_integration_results.json"), JSON.stringify(results, null, 2));
    console.log("TOTAL=" + total, "PASSED=" + passed, "FAILED=" + failed);
}
main();
