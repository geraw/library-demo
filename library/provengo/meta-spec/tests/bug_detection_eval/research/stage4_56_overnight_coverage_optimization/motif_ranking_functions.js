
// ============================================================
// Stage 4.56 scoring architectures (Part 5.4, candidates C-F): REST-R50 + generic Motif
// combinations. All reuse the SAME CTD function and 50/50 weighting as the official R50 Log --
// only the State/Motif component changes. ES5-only (see motifs_extension.js header for why).
// ============================================================

function stateMotifLogScore(ensemble, signals) {
    if (!ensemble || ensemble.length === 0) return 0;
    var denominator = Math.log(1 + ensemble.length);
    if (denominator === 0) return 0;
    var total = 0;
    for (var s = 0; s < signals.length; s++) {
        var signal = signals[s];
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
        total += Math.log(1 + count) / denominator;
    }
    return total / signals.length;
}

function restR50MotifARankingFunction(ensemble) {
    var stateMotif = stateMotifLogScore(ensemble, STATE_FEATURES.concat(["MOTIF_A_PRESENT"]));
    var parameter = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * stateMotif + 0.5 * parameter);
}

function restR50MotifBRankingFunction(ensemble) {
    var stateMotif = stateMotifLogScore(ensemble, STATE_FEATURES.concat(["MOTIF_B_PRESENT"]));
    var parameter = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * stateMotif + 0.5 * parameter);
}

function restR50MotifCRankingFunction(ensemble) {
    var stateMotif = stateMotifLogScore(ensemble, STATE_FEATURES.concat(["MOTIF_C_PRESENT"]));
    var parameter = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * stateMotif + 0.5 * parameter);
}

function restR50AllMotifsRankingFunction(ensemble) {
    var stateMotif = stateMotifLogScore(ensemble, STATE_FEATURES.concat(["MOTIF_A_PRESENT", "MOTIF_B_PRESENT", "MOTIF_C_PRESENT"]));
    var parameter = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * stateMotif + 0.5 * parameter);
}

// Reduced-subset challenger (Part 5.4.G). Finalized after the Stage 4.56 offline Part 10
// analysis over the 58-trace mixed pool's ground-truth motif labels: Motif A (relationship
// chain) is present in ~5/5 traces of nearly every real genetic-selected ensemble regardless
// of arm (avg 4.83-5.00 traces/ensemble across Arms C/D/E) -- i.e. it is saturated/non-discriminating
// on this population and contributes no real selection pressure. Motif B (deferred-effect) and
// Motif C (reuse-after-release) are NOT saturated (avg ~2.0/~3.0 traces/ensemble under Arm
// C/D vs ~4.0/~4.67 under the all-motifs Arm E ranking function) and their elevated presence
// in Arm E's selections corresponds to Arm E's real-SUT mean detection (11.75/14) exceeding
// Arm D's REST-R50-alone mean (10.75/14). Best reduced subset = Motif B + Motif C, Motif A dropped.
function restR50BestMotifSubsetRankingFunction(ensemble) {
    var stateMotif = stateMotifLogScore(ensemble, STATE_FEATURES.concat(["MOTIF_B_PRESENT", "MOTIF_C_PRESENT"]));
    var parameter = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * stateMotif + 0.5 * parameter);
}
