
// ============================================================
// Stage 4.58: targeted Motif C weight optimization. Generalizes Stage 4.56/4.57's
// stateMotifLogScore(ensemble, signals) -- which averages log(1+count)/log(1+|E|) equally
// across signals -- to a WEIGHTED average, so Motif C's relative contribution inside the
// REST-States{4,5,9}+MotifB+MotifC combination (the Stage 4.57 Arm G2 winner) can be scaled
// without touching the State/Motif-vs-CTD 50/50 split, the CTD function, or any other signal.
// At weight=1 for every signal this is mathematically IDENTICAL to stateMotifLogScore (same
// sum, divided by the same count) -- verified separately in verify_lambda1_identity.js.
// ES5-only (no Object.assign/let/const/arrow functions/Set/Map), per the Stage 4.55 Rhino-hang
// lesson that still governs all new code added to the experimental ensemble-code.js.
// ============================================================

function stateMotifLogScoreWeighted(ensemble, signals, weights) {
    if (!ensemble || ensemble.length === 0) return 0;
    var denominator = Math.log(1 + ensemble.length);
    if (denominator === 0) return 0;
    var total = 0;
    var weightSum = 0;
    for (var s = 0; s < signals.length; s++) {
        var signal = signals[s];
        var weight = weights[s];
        var count = 0;
        for (var t = 0; t < ensemble.length; t++) {
            var trace = ensemble[t];
            var hit;
            if (signal === "MOTIF_A_PRESENT" || signal === "MOTIF_B_PRESENT" || signal === "MOTIF_C_PRESENT") {
                hit = traceHasMotif(trace, signal);
            } else {
                hit = traceHasStateFeatureREST(trace, signal);
            }
            if (hit) count++;
        }
        total += weight * (Math.log(1 + count) / denominator);
        weightSum += weight;
    }
    if (weightSum === 0) return 0;
    return total / weightSum;
}

// lambda-parameterized core: signals = [State4, State5, State9, MotifB, MotifC], weights =
// [1,1,1,1,lambda]. At lambda=1 this is byte-for-byte equivalent to
// restR50BestMotifSubsetRankingFunction's stateMotifLogScore(ensemble, STATE_FEATURES.concat(
// ["MOTIF_B_PRESENT", "MOTIF_C_PRESENT"])) call, since stateMotifLogScore's unweighted average
// over 5 signals is mathematically (sum of 5 terms)/5, and stateMotifLogScoreWeighted with all
// weights=1 produces (sum of the same 5 terms)/5 as well.
function restR50MotifBCWeightedScore(ensemble, lambda) {
    var signals = STATE_FEATURES.concat(["MOTIF_B_PRESENT", "MOTIF_C_PRESENT"]);
    var weights = [1, 1, 1, 1, lambda];
    var stateMotif = stateMotifLogScoreWeighted(ensemble, signals, weights);
    var parameter = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * stateMotif + 0.5 * parameter);
}

// G2-C150: Motif C weight = 1.5 (State4/5/9 and Motif B stay at weight 1). CTD stays 50%.
function restR50BestMotifSubsetWeightedC150RankingFunction(ensemble) {
    return restR50MotifBCWeightedScore(ensemble, 1.5);
}

// G2-C200: Motif C weight = 2.0 (State4/5/9 and Motif B stay at weight 1). CTD stays 50%.
function restR50BestMotifSubsetWeightedC200RankingFunction(ensemble) {
    return restR50MotifBCWeightedScore(ensemble, 2.0);
}

// Reference-reproduction check callable from the CLI's ranking-function slot too, if ever
// needed: lambda=1 wrapper, kept separate from the original restR50BestMotifSubsetRankingFunction
// so the original (Stage 4.56/4.57) function is never modified or shadowed.
function restR50BestMotifSubsetWeightedC100RankingFunction(ensemble) {
    return restR50MotifBCWeightedScore(ensemble, 1.0);
}
