
// ============================================================
// Stage 4.55 EXPERIMENTAL extension -- lives only in this experimental project's own copy of
// ensemble-code.js (research/stage4_55_coverage_guided_ensemble_selection/experimental_project/
// meta-spec/ensemble-code.js). The official file at library/provengo/meta-spec/ensemble-code.js
// is NEVER modified -- confirmed byte-identical up to this marker via diff before every append.
// Everything above this marker is the unmodified official R50 Log.
// ============================================================

// ---- REST-based State 4/5/9 reconstruction -----------------------------------------------
// JS port of Stage 4.51's official_states_detector.py (read, not modified), validated at 100%
// TP/FP/FN/TN parity against native Ctrl markers on the 50-trace Arm A natural corpus -- see
// research/stage4_55_coverage_guided_ensemble_selection/data/rest_state_parity_validation.json.
// Exists so hand-built synthetic REST-only traces (which never carry native Ctrl.marker events)
// are not unconditionally scored zero on State coverage purely because of how they were produced.
//
// Each detector does ONE single forward pass over the trace, checking its condition immediately
// after every successful Hold/Loan mutation -- mirroring the Python original's generator
// semantics (yield right after a mutation, consumer checks before the generator resumes) WITHOUT
// ever materializing a timeline of cloned snapshots. An earlier version of this file built a
// shared timeline array with one Object.assign({}, ...) clone per qualifying event and was found
// to make the real Provengo CLI (Rhino JS engine) hang indefinitely on a 117-event trace (killed
// after 18+ minutes, versus ~6.5 minutes for the pre-fix, pre-clone version on the same input) --
// this inline-check rewrite avoids per-event object cloning entirely.

function restPathOf(event) {
    var url = event && event.data && event.data.url;
    if (!url) return null;
    try {
        var afterScheme = url.split("://")[1] || url;
        var afterHost = afterScheme.split("/").slice(1).join("/");
        return "/" + afterHost.split("?")[0];
    } catch (e) { return null; }
}

function restExpectsSuccess(data) {
    var codes = data && data.expectedResponseCodes;
    if (!codes || typeof codes.length !== "number" || codes.length === 0) return false;
    for (var i = 0; i < codes.length; i++) {
        var c = codes[i];
        if (typeof c !== "number" || c < 200 || c >= 300) return false;
    }
    return true;
}

function restClassifyEntityType(path) {
    if (!path) return null;
    if (path.indexOf("/books") !== -1) return "Book";
    if (path.indexOf("/users") !== -1) return "User";
    if (path.indexOf("/holds") !== -1) return "Hold";
    if (path.indexOf("/loans") !== -1) return "Loan";
    return null;
}

function restDetectState4(trace) {
    var openHolds = {}; // holdId -> {userId, bookId}
    for (var idx = 0; idx < trace.length; idx++) {
        var ev = trace[idx];
        var data = ev && ev.data;
        if (!data || data.lib !== "REST") continue;
        var etype = restClassifyEntityType(restPathOf(ev));
        if (etype !== "Hold") continue;
        if (!restExpectsSuccess(data)) continue;
        var params = data.parameters || {};
        if (data.method === "POST") {
            var hid = params.id, hu = params.userId, hb = params.bookId;
            if (hid !== undefined && hu !== undefined && hb !== undefined) {
                openHolds[hid] = { userId: hu, bookId: hb };
            }
        } else if (data.method === "DELETE") {
            delete openHolds[params.id];
        } else {
            continue;
        }
        var byBook = {};
        for (var k in openHolds) {
            var b = openHolds[k].bookId;
            byBook[b] = (byBook[b] || 0) + 1;
            if (byBook[b] >= 2) return true;
        }
    }
    return false;
}

function restDetectState5(trace) {
    var openHolds = {};      // holdId -> {userId, bookId}
    var openLoanBook = {};   // userId -> bookId (first match, mirrors Python dict.setdefault)
    for (var idx = 0; idx < trace.length; idx++) {
        var ev = trace[idx];
        var data = ev && ev.data;
        if (!data || data.lib !== "REST") continue;
        var etype = restClassifyEntityType(restPathOf(ev));
        if (etype !== "Hold" && etype !== "Loan") continue;
        if (!restExpectsSuccess(data)) continue;
        var params = data.parameters || {};
        var changed = false;
        if (etype === "Hold") {
            if (data.method === "POST") {
                var hid = params.id, hu = params.userId, hb = params.bookId;
                if (hid !== undefined && hu !== undefined && hb !== undefined) {
                    openHolds[hid] = { userId: hu, bookId: hb };
                    changed = true;
                }
            } else if (data.method === "DELETE") {
                if (openHolds[params.id] !== undefined) changed = true;
                delete openHolds[params.id];
            }
        } else {
            if (data.method === "POST") {
                var lu = params.userId, lb = params.bookId;
                if (lu !== undefined && lb !== undefined) {
                    if (!(String(lu) in openLoanBook)) openLoanBook[String(lu)] = lb;
                    changed = true;
                }
            } else if (data.method === "DELETE") {
                var du = params.userId;
                if (du !== undefined && String(du) in openLoanBook) {
                    delete openLoanBook[String(du)];
                    changed = true;
                }
            }
        }
        if (!changed) continue;
        for (var k in openHolds) {
            var hUser = String(openHolds[k].userId), hBook = String(openHolds[k].bookId);
            if (hUser in openLoanBook && String(openLoanBook[hUser]) !== hBook) return true;
        }
    }
    return false;
}

function restDetectState9(trace) {
    var openHolds = {}; // holdId -> {userId, bookId}
    for (var idx = 0; idx < trace.length; idx++) {
        var ev = trace[idx];
        var data = ev && ev.data;
        if (!data || data.lib !== "REST") continue;
        var etype = restClassifyEntityType(restPathOf(ev));
        if (etype !== "Hold") continue;
        if (!restExpectsSuccess(data)) continue;
        var params = data.parameters || {};
        if (data.method === "POST") {
            var hid = params.id, hu = params.userId, hb = params.bookId;
            if (hid !== undefined && hu !== undefined && hb !== undefined) {
                openHolds[hid] = { userId: hu, bookId: hb };
            }
        } else if (data.method === "DELETE") {
            delete openHolds[params.id];
        } else {
            continue;
        }
        var booksByUser = {};
        for (var k in openHolds) {
            var u = String(openHolds[k].userId), b = String(openHolds[k].bookId);
            if (!booksByUser[u]) booksByUser[u] = {};
            booksByUser[u][b] = true;
            var distinctCount = 0;
            for (var bb in booksByUser[u]) distinctCount++;
            if (distinctCount >= 2) return true;
        }
    }
    return false;
}

var REST_STATE_DETECTORS = {
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS": restDetectState4,
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS": restDetectState5,
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS": restDetectState9
};

/**
 * Whether a single trace reaches the given STATE_FEATURES state via the REST-reconstructed
 * observer. Used ONLY by the experimental ranking functions below -- the official
 * traceHasStateFeature (native-marker-only) above this marker is untouched and still backs the
 * official rankingFunction / combinedCoverageFunctionV3.
 */
function traceHasStateFeatureREST(trace, feature) {
    var detector = REST_STATE_DETECTORS[feature];
    if (!detector) return false;
    return detector(trace);
}

function stateFeatureTraceCountsREST(ensemble) {
    var counts = {};
    for (var i = 0; i < STATE_FEATURES.length; i++) counts[STATE_FEATURES[i]] = 0;
    for (var i2 = 0; i2 < ensemble.length; i2++) {
        var trace = ensemble[i2];
        for (var j = 0; j < STATE_FEATURES.length; j++) {
            var feature = STATE_FEATURES[j];
            if (traceHasStateFeatureREST(trace, feature)) counts[feature] += 1;
        }
    }
    return counts;
}

function stateCoverageLogScoreREST(ensemble) {
    if (!ensemble || ensemble.length === 0) return 0;
    var counts = stateFeatureTraceCountsREST(ensemble);
    var denominator = Math.log(1 + ensemble.length);
    if (denominator === 0) return 0;
    var total = 0;
    for (var i = 0; i < STATE_FEATURES.length; i++) {
        var count = counts[STATE_FEATURES[i]] || 0;
        total += Math.log(1 + count) / denominator;
    }
    return total / STATE_FEATURES.length;
}

/**
 * Family B ("REST-R50"): identical R50 Log math (same CTD function, same 50/50 weights, same
 * log aggregation) to the official rankingFunction -- ONLY the state-observation path is
 * swapped from native-marker-only to the validated REST reconstruction. Isolates the
 * observation-path effect from any new coverage feature (motifs, Family C/D).
 * Use with: provengo ensemble --ranking-function=restR50RankingFunction
 */
function r50LogCoverageBreakdownREST(ensemble, weights) {
    weights = weights || R50_LOG_WEIGHTS;
    validateR50LogWeights(weights);
    var state = stateCoverageLogScoreREST(ensemble);
    var parameter = ctdParameterCoverageFunction(ensemble) / 100;
    return {
        state: state,
        parameter: parameter,
        combined: 100 * (weights.state * state + weights.parameter * parameter)
    };
}

function restR50RankingFunction(ensemble) {
    return r50LogCoverageBreakdownREST(ensemble, R50_LOG_WEIGHTS).combined;
}
