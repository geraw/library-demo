// Research-only experimental ranking/scoring alternatives (Phase E #2 of the sprint brief).
// Operate ENTIRELY on this sprint's own seven_feature_evaluator output. Never touch, import for
// mutation, or redefine anything in ensemble-code.js. Each formula is kept small and explicit
// per the brief's "keep experimental formulas mathematically explicit" instruction.
"use strict";
const { evaluateEnsemble, SEVEN_FEATURES } = require("./seven_feature_evaluator.js");

/** 1. Seven-feature binary coverage: fraction of the 7 features reached by ANY trace in the
 * ensemble (a direct 7-feature analogue of ensemble-code.js's own 5-feature `rankingFunction`,
 * reimplemented independently here, not by calling it). Range [0,100]. */
function sevenFeatureBinaryCoverage(ensemble) {
    const { ensembleUnion } = evaluateEnsemble(ensemble);
    const hit = SEVEN_FEATURES.filter((f) => ensembleUnion[f]).length;
    return (hit / SEVEN_FEATURES.length) * 100;
}

/** 2. Repetition-sensitive coverage: rewards a feature firing in MULTIPLE traces of the
 * ensemble, not just once. For feature f, let c(f) = number of traces in the ensemble where f
 * fires (0..ensembleSize). Score = average over the 7 features of c(f)/ensembleSize, as a
 * percentage. A feature hit in every trace scores 100% on that feature; hit in none scores 0%. */
function repetitionSensitiveCoverage(ensemble) {
    const { perTrace } = evaluateEnsemble(ensemble);
    const n = ensemble.length || 1;
    let sum = 0;
    for (const f of SEVEN_FEATURES) {
        const c = perTrace.filter((t) => t.hit[f]).length;
        sum += c / n;
    }
    return (sum / SEVEN_FEATURES.length) * 100;
}

/** 3. MIN-k style 7-feature coverage: the `mink2/mink3/mink5` family in ensemble-code.js
 * credits a feature fully only once it has fired in >=k distinct traces (diminishing credit
 * below k), to discourage ensembles that satisfy every feature from a single lucky trace. Here
 * reimplemented over the 7-feature set, k=2 (an ensemble of only size 3 can still reach k=2;
 * k=3/5 would saturate trivially for size-3 ensembles and are not meaningful at that size).
 * Score = average over the 7 features of min(c(f), k)/k, as a percentage. */
function minKSevenFeatureCoverage(ensemble, k = 2) {
    const { perTrace } = evaluateEnsemble(ensemble);
    let sum = 0;
    for (const f of SEVEN_FEATURES) {
        const c = perTrace.filter((t) => t.hit[f]).length;
        sum += Math.min(c, k) / k;
    }
    return (sum / SEVEN_FEATURES.length) * 100;
}

/** 4. Interaction-aware coverage: rewards ensembles where DIFFERENT features co-occur within
 * the SAME single trace (not merely scattered one-per-trace across the ensemble), since a
 * single trace that reaches several features simultaneously is closer to the kind of
 * multi-entity scenario several real faults (B2/B5/CROSSED_LOAN_HOLD, F3/BOOK_WITH_LOAN_AND_
 * TWO_HOLDS-style) actually require. Score = (number of the C(7,2)=21 possible feature PAIRS
 * that co-occur within at least one single trace of the ensemble) / 21, as a percentage. */
function interactionAwareCoverage(ensemble) {
    const { perTrace } = evaluateEnsemble(ensemble);
    const pairsHit = new Set();
    for (const { hit } of perTrace) {
        const present = SEVEN_FEATURES.filter((f) => hit[f]);
        for (let i = 0; i < present.length; i++) {
            for (let j = i + 1; j < present.length; j++) {
                pairsHit.add(present[i] + "|" + present[j]);
            }
        }
    }
    const totalPairs = (SEVEN_FEATURES.length * (SEVEN_FEATURES.length - 1)) / 2; // 21
    return (pairsHit.size / totalPairs) * 100;
}

const EXPERIMENTAL_FUNCTIONS = {
    sevenFeatureBinaryCoverage,
    repetitionSensitiveCoverage,
    minKSevenFeatureCoverage: (ens) => minKSevenFeatureCoverage(ens, 2),
    interactionAwareCoverage,
};

module.exports = { EXPERIMENTAL_FUNCTIONS, sevenFeatureBinaryCoverage, repetitionSensitiveCoverage, minKSevenFeatureCoverage, interactionAwareCoverage };
