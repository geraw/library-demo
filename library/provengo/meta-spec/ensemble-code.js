// @provengo summon ctrl

// ============================================================
// G2 Ranking Function -- reference implementation
// ============================================================
// Ranks a candidate ensemble (a set of generated test traces) by a coverage-based proxy for its
// fault-detection potential, via two combined signals: Business Coverage (does the ensemble reach
// business-rule states/sequences that, in this system's own evaluation, correlated with where
// real faults were found?) and CTD Parameter Coverage (does it submit a broad spread of
// input-value combinations to each create/delete action?). G2 does not measure detected bugs
// directly -- it measures structural and parameter coverage that was empirically associated with
// fault detection in this system; on a new system it should be read the same way, as a proxy to
// validate there, not a guarantee to assume.
//
// This file is organized to separate what is generic -- reusable, with no changes, against any
// REST API built the same way (single-event-actions: one REST call per event, logical ids in
// data.parameters, HTTP verb+URL path identify the action) -- from what is specific to this
// Library system and would need to be rebuilt from a new system's own OpenAPI spec and business
// rules. Each major section says explicitly which it is, and what adapting it to a new system
// would require. The historical ranking function this file once also exposed (a superseded,
// native-marker-only "R50 Log" design) was removed; see git history for what it was.
//
// Sections:
//   1. Ranking Configuration        -- the G2 recipe: what's combined, how much of each.
//   2. REST Event Processing        -- GENERIC. Parsing/success-gating/action-identification.
//   3. Snapshot States              -- LIBRARY-SPECIFIC. States 4, 5, 9.
//   4. Temporal Motifs               -- LIBRARY-SPECIFIC. Motif B, Motif C.
//   5. CTD Parameter Coverage       -- GENERIC ENGINE + LIBRARY-SPECIFIC CONFIG (clearly split).
//   6. Logarithmic Aggregation      -- GENERIC.
//   7. Final G2 Ranking Function    -- combines everything above.

// ============================================================
// Section 1: Ranking Configuration
// ============================================================
// Purpose: name the two tunable weights G2 combines, so the formula in Section 7 reads as
// "G2 = businessWeight*businessCoverage + ctdWeight*ctdCoverage" against named constants instead
// of inline numbers, and so a future system can see at a glance what is actually configurable
// here versus computed.
//
// General principle (reusable): any ranking function of this shape -- combine M independently-
// meaningful coverage signals with a weighted sum -- benefits from naming its weights, even when,
// as here, there happen to be only two and they are equal.
//
// Library-specific choice: the validated values below (50/50) are this system's own empirical
// result (Stage 4.57 ablation -- see Section 7's evidence comment), not a derived or universally
// optimal split.
//
// Adaptation requirement: when transferring this methodology to a new system, start from this
// same 50/50 split as the initial transfer configuration -- it is a reasonable default, not a
// value to re-derive before a first ranking function can run. Treat re-tuning the split (an
// ablation over the new system's own ensembles) as a separate, later experiment, not a
// prerequisite.

var G2_BUSINESS_WEIGHT = 0.5;
var G2_CTD_WEIGHT = 0.5;

/**
 * Ranking entry point (Provengo's implicit default when no --ranking-function is given).
 * Delegates to G2 (Section 7) -- the sole ranking implementation in this file.
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} Combined G2 coverage, 0-100.
 */
function rankingFunction(ensemble) {
    return restR50BestMotifSubsetRankingFunction(ensemble);
}

// ============================================================
// Section 2: REST Event Processing (GENERIC)
// ============================================================
// Purpose: turn a raw trace event into the handful of facts every detector in this file actually
// needs -- its URL path, whether its request was *expected* to succeed, and (optionally) which
// kind of entity it addresses -- without each detector re-parsing the event itself.
//
// Inputs and outputs: each function takes a single trace event (or its .data) and returns a
// plain value -- a path, a boolean, or an entity-type string -- or null/false on anything
// unrecognized or malformed.
//
// General principle, under this harness's specific assumptions (reusable only where those
// assumptions hold, not a universally applicable implementation): these functions are boilerplate
// for any REST API whose events carry `data.lib === "REST"`, `data.method`, a `data.url` in
// `scheme://host/path?query` form, and `data.expectedResponseCodes` -- the "single-event-actions"
// convention documented in interfaces.library.js, where one Provengo action sends exactly one
// REST request and records it as exactly one event. A new system's event schema must match this
// shape (or be adapted to it) before these functions apply; it is one convention a REST test
// harness could use, not the only possible one.
//
// Expected vs. observed (important for adaptation): restExpectsSuccess reads
// data.expectedResponseCodes -- the outcome the test generator/oracle *declared* the request
// should produce, decided when the trace was generated -- not the actual HTTP status code the SUT
// returned at runtime. A negative test that deliberately provokes a 404 correctly has
// restExpectsSuccess return false for it, even though the SUT "succeeded" at returning the
// expected error. A new system whose event schema records only the observed response, with no
// separate declared-expectation field, needs a different signal here (e.g. the observed status
// itself, if negative tests are otherwise identifiable) -- the two are not interchangeable.
//
// Library-specific implementation: only restClassifyEntityType's actual entity names (/books,
// /users, /holds, /loans) are Library's own. restPathOf and restExpectsSuccess have no
// Library-specific content, but both still depend on the schema assumptions above.
//
// Adaptation requirement for a new REST API: confirm the new system's events match the schema
// assumptions above (or adapt restPathOf/restExpectsSuccess to its actual schema); rewrite
// restClassifyEntityType's path substrings to the new system's own resource names (or generalize
// it to read them from the new system's OpenAPI paths directly).
//
// (Consolidated from two near-identical "rest"/"motif"-prefixed copies; confirmed no caller
// outside this file referenced either name, so merging changed no behavior.)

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

// Library-specific: hardcoded resource-name substrings. Adapt per OpenAPI spec (see above).
function restClassifyEntityType(path) {
    if (!path) return null;
    if (path.indexOf("/books") !== -1) return "Book";
    if (path.indexOf("/users") !== -1) return "User";
    if (path.indexOf("/holds") !== -1) return "Hold";
    if (path.indexOf("/loans") !== -1) return "Loan";
    return null;
}

// ============================================================
// Section 3: Snapshot States (LIBRARY-SPECIFIC) -- States 4, 5, 9
// ============================================================
// Purpose: detect whether a trace reaches one of three business-rule states known (from prior
// fault-detection research) to correlate strongly with real bugs in this system -- each decidable
// by looking at the system's state at a single point in time (hence "snapshot"), as opposed to
// the temporal motifs in Section 4, which are statements about *sequences* of events.
//
// Inputs and outputs: each detector takes one trace (an array of events) and returns a boolean --
// whether that state was ever reached anywhere in the trace. traceHasStateFeatureREST dispatches
// by feature name via REST_STATE_DETECTORS.
//
// General principle, under this harness's specific assumptions (reusable where they hold, not a
// universally applicable implementation): reconstruct which entities are "currently open" purely
// from REST events (POST opens, DELETE closes), and re-check the target condition after every
// mutation. This generalizes to "did the system ever reach business condition X" for any X
// expressible over currently-open entities, and needs only the single-event-actions convention
// from Section 2 -- not a native instrumentation marker. It also assumes a POST-creates /
// DELETE-closes lifecycle; a system that models state transitions via PUT/PATCH, soft-deletes, or
// non-CRUD operations would need this reconstruction step itself adapted, not just its business
// conditions swapped in.
//
// Library-specific implementation: STATE_FEATURES and restDetectState4/5/9 encode this system's
// own business rules (what counts as a "Hold", a "Loan", "the same book" vs. "a different book",
// and which combinations matter). Ported from Stage 4.51's Python detectors; validated at 100%
// TP/FP/FN/TN parity against native Ctrl markers on a 50-trace corpus (library/provengo/meta-spec/
// tests/bug_detection_eval/research/stage4_55_coverage_guided_ensemble_selection/data/
// rest_state_parity_validation.json).
//
// Adaptation requirement for a new REST API: derive candidate states directly from the new
// system's own OpenAPI specification -- its entities, their relationships (ownership, mutual
// exclusion, blocking), cardinality constraints, and operation dependencies (what must exist
// before an action is valid, what an action invalidates) -- and from whatever business semantics
// the spec or its documentation makes available. This is a specification-reading exercise; it
// should not require, and should not wait on, knowledge of which faults were deliberately seeded
// in the target system. Once candidate states are identified this way, write one detector per
// state using the same reconstruct-and-recheck mechanism. STATE_FEATURES, restClassifyEntityType's
// resource names, and restDetectState4/5/9 would all be rewritten from scratch.
//
// Native-marker note: traceHasStateFeature (below) is a second, independent way to observe the
// same three states, via a native Ctrl.doMark marker lib_stories.js emits during generation,
// rather than REST reconstruction. G2 (Section 7) uses only the REST-reconstructed version
// (traceHasStateFeatureREST), so traces without a native marker event still score correctly.
// traceHasStateFeature is kept for existing callers only and plays no role in G2.
//
// Rhino compatibility (must be preserved): each detector below does ONE single forward pass over
// the trace, re-checking its condition immediately after every successful Hold/Loan mutation,
// rather than building a timeline of cloned per-event snapshots. An earlier version that cloned a
// snapshot object per qualifying event (via Object.assign) was found to make the real Provengo
// CLI (Rhino JS engine) hang indefinitely on a 117-event trace (killed after 18+ minutes, versus
// ~6.5 minutes for the pre-clone version on the same input) -- this inline-check form avoids
// per-event object cloning entirely and must be preserved as-is, here and in Section 4.

const STATE_FEATURES = [
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS"
];

/** Whether a trace carries the native Ctrl marker for the given feature name. See native-marker
 *  note above -- not used by G2 itself, kept for existing callers only. */
function traceHasStateFeature(trace, feature) {
    for (var j = 0; j < trace.length; j++) {
        var event = trace[j];
        if (event && event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" && event.data.value === feature) {
            return true;
        }
    }
    return false;
}

// State 4 -- BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: some book has 2+ concurrently open holds.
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

// State 5 -- USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: some user simultaneously holds an active loan
// on one book and an active hold on a *different* book.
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

// State 9 -- USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS: some user holds active holds on
// 2+ distinct books at once.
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

/** Whether a single trace reaches the given STATE_FEATURES state via the REST-reconstructed
 *  observer. This is what G2 (Section 7) actually uses. */
function traceHasStateFeatureREST(trace, feature) {
    var detector = REST_STATE_DETECTORS[feature];
    if (!detector) return false;
    return detector(trace);
}

// ============================================================
// Section 4: Temporal Motifs (LIBRARY-SPECIFIC) -- Motif B, Motif C
// ============================================================
// Purpose: detect two sequence-dependent conditions that a single-point-in-time check (Section 3)
// cannot express, because they are statements about *order*: something closing fully and then
// being acted on again, and something being released and then reused. Prior research found these
// two the most fault-correlated of several candidate motifs (a third, "relationship-chain", was
// evaluated and found saturated/non-discriminating -- Stage 4.56 Part 10 -- and is deliberately
// not implemented here).
//
// Inputs and outputs: motifBPresent/motifCPresent each take one trace and return a boolean.
// Internally they build "interval" lists -- {entity id or pair, startIdx, endIdx} -- from the
// trace's own POST (open) / DELETE (close) events, then reason about those intervals.
//
// General principle, under this harness's specific assumptions (reusable where they hold, not a
// universally applicable implementation): track open/close lifecycles for REST-created entities
// as start/end index intervals (again assuming a POST-creates / DELETE-closes lifecycle, as in
// Section 3), then look for a temporal pattern over those intervals. motifOpenCountAt is generic
// interval arithmetic once given any such intervals; motifHoldIntervals/motifLoanIntervals are a
// reusable mechanism (open on POST, close on DELETE, keyed by id or a composite field key) under
// that same lifecycle assumption -- only the "Hold"/"Loan" type names and the userId/bookId field
// names are Library's own.
//
// Library-specific implementation: Motif B ("DEFERRED_EFFECT_ON_LAST_RELEASE") = a book blocked
// by 2+ concurrent holds/loans, a request referencing it captured during the block, every
// blocking relationship released, then a later request referencing it observed strictly after
// that release. Motif C ("REUSE_AFTER_RELEASE") = the identical (userId, bookId) pair released
// and then reopened. Ported from Stage 4.51's Python predicates (motif_b_deferred_effect.py,
// motif_c_reuse_after_release.py); validated at 100% parity against those originals on a 58-trace
// mixed population.
//
// Known implementation details (accurate as of this restructuring; deliberately NOT changed):
//   - motifBookReferencingEventIdxs (Motif B's "capture"/"final observation" check) does not call
//     restExpectsSuccess -- unlike the success-gated interval-opening events in
//     motifHoldIntervals/motifLoanIntervals, a rejected request referencing the book still counts.
//   - motifPairReuseCyclePresent (Motif C) sorts a pair's intervals by startIdx and returns true
//     once an earlier interval was eventually released (`endIdx !== -1`) before a later one for
//     the same pair -- it does not separately verify endIdx <= the later interval's startIdx. In
//     this system, real create/delete semantics make genuine overlap for the same pair unlikely
//     in practice, so this has held up in validation here -- but that is a property observed in
//     this system, not a general guarantee. A new system should NOT assume overlapping intervals
//     for the same logical pair are impossible; if its semantics permit overlap, this check would
//     need an explicit endIdx <= next-startIdx verification added before being trusted.
//
// Adaptation requirement for a new REST API: derive candidate temporal patterns the same way as
// Section 3's states -- from the new system's own OpenAPI specification, entity relationships,
// operation dependencies, and available business semantics, without requiring knowledge of which
// faults were seeded in the target system. Express each pattern as intervals plus a condition
// over those intervals, and rewrite the entity classification / field names (currently Hold/Loan,
// userId/bookId) to the new system's own.
//
// Rhino compatibility (ES5-only throughout this section -- no Object.assign, no let/const/arrow
// functions, no Set/Map, no Array.from): Section 3's header comment explains why -- Object.assign
// per-event cloning made the real CLI's Rhino engine hang for 18+ minutes on a 117-event trace.
// This section avoids every construct implicated in that and must be preserved as-is.

/** All Hold intervals: {holdId, userId, bookId, startIdx, endIdx (-1 if never closed)}. */
function motifHoldIntervals(trace) {
    var openHolds = {}; // holdId -> interval object (mutated in place, then closed)
    var intervals = [];
    for (var idx = 0; idx < trace.length; idx++) {
        var ev = trace[idx];
        var data = ev && ev.data;
        if (!data || data.lib !== "REST") continue;
        if (restClassifyEntityType(restPathOf(ev)) !== "Hold") continue;
        if (!restExpectsSuccess(data)) continue;
        var params = data.parameters || {};
        if (data.method === "POST") {
            var hid = params.id, hu = params.userId, hb = params.bookId;
            if (hid === undefined || hu === undefined || hb === undefined) continue;
            var rec = { holdId: hid, userId: hu, bookId: hb, startIdx: idx, endIdx: -1 };
            openHolds[hid] = rec;
            intervals.push(rec);
        } else if (data.method === "DELETE") {
            var did = params.id;
            if (openHolds[did] !== undefined) {
                openHolds[did].endIdx = idx;
                delete openHolds[did];
            }
        }
    }
    return intervals;
}

/** All Loan intervals, keyed by (userId,bookId) pair -- matches real API semantics. */
function motifLoanIntervals(trace) {
    var openLoans = {}; // "userId,bookId" -> interval object
    var intervals = [];
    for (var idx = 0; idx < trace.length; idx++) {
        var ev = trace[idx];
        var data = ev && ev.data;
        if (!data || data.lib !== "REST") continue;
        if (restClassifyEntityType(restPathOf(ev)) !== "Loan") continue;
        if (!restExpectsSuccess(data)) continue;
        var params = data.parameters || {};
        if (data.method === "POST") {
            var lu = params.userId, lb = params.bookId;
            if (lu === undefined || lb === undefined) continue;
            var key = lu + "," + lb;
            var rec = { userId: lu, bookId: lb, startIdx: idx, endIdx: -1 };
            openLoans[key] = rec;
            intervals.push(rec);
        } else if (data.method === "DELETE") {
            var du = params.userId, db = params.bookId;
            if (du === undefined || db === undefined) continue;
            var dkey = du + "," + db;
            if (openLoans[dkey] !== undefined) {
                openLoans[dkey].endIdx = idx;
                delete openLoans[dkey];
            }
        }
    }
    return intervals;
}

// Not success-gated -- see Section 4's "known implementation details" note above.
function motifBookReferencingEventIdxs(trace, bookId) {
    var out = [];
    var bookIdStr = String(bookId);
    for (var idx = 0; idx < trace.length; idx++) {
        var data = trace[idx] && trace[idx].data;
        if (!data || data.lib !== "REST") continue;
        var params = data.parameters || {};
        if (String(params.bookId) === bookIdStr || String(params.q) === bookIdStr || String(params.id) === bookIdStr) out.push(idx);
    }
    return out;
}

/** How many of the given intervals are open at trace index idx. Fully generic interval math. */
function motifOpenCountAt(intervals, idx, endDefault) {
    var count = 0;
    for (var i = 0; i < intervals.length; i++) {
        var end = intervals[i].endIdx === -1 ? endDefault : intervals[i].endIdx;
        if (intervals[i].startIdx <= idx && idx < end) count++;
    }
    return count;
}

// Motif B -- DEFERRED_EFFECT_ON_LAST_RELEASE: a book is blocked by 2+ concurrent holds/loans at
// once (a "multi-blocked window"); while blocked, some request referencing that book is captured
// (not success-gated here -- see Section 4's note above); later, every blocking relationship on
// that book is released (motifOpenCountAt(...) === 0 at the final release); and finally, a
// request referencing the book is observed strictly after that last release. All four conditions
// must hold on the same book for the motif to be present on a trace. userId/bookId flow through
// unchanged (numeric or string) via String() coercion throughout, so either representation is
// handled.
function motifBPresent(trace) {
    var holds = motifHoldIntervals(trace);
    var loans = motifLoanIntervals(trace);
    var byBook = {};
    var i;
    for (i = 0; i < holds.length; i++) {
        var hb = holds[i].bookId;
        if (!byBook[hb]) byBook[hb] = [];
        byBook[hb].push(holds[i]);
    }
    for (i = 0; i < loans.length; i++) {
        var lb = loans[i].bookId;
        if (!byBook[lb]) byBook[lb] = [];
        byBook[lb].push(loans[i]);
    }
    var endDefault = trace.length;
    for (var bookId in byBook) {
        var intervals = byBook[bookId];
        var multiWindow = false;
        var idx;
        for (idx = 0; idx < endDefault; idx++) {
            if (motifOpenCountAt(intervals, idx, endDefault) >= 2) { multiWindow = true; break; }
        }
        if (!multiWindow) continue;

        var bookEventIdxs = motifBookReferencingEventIdxs(trace, bookId);
        // multi-blocked window set, for capture lookup
        var inMultiWindow = {};
        for (idx = 0; idx < endDefault; idx++) {
            if (motifOpenCountAt(intervals, idx, endDefault) >= 2) inMultiWindow[idx] = true;
        }
        var captureIdx = -1;
        for (i = 0; i < bookEventIdxs.length; i++) {
            if (inMultiWindow[bookEventIdxs[i]]) { captureIdx = bookEventIdxs[i]; break; }
        }
        if (captureIdx === -1) continue;

        var releaseIdxs = [];
        for (i = 0; i < intervals.length; i++) {
            if (intervals[i].endIdx !== -1) releaseIdxs.push(intervals[i].endIdx);
        }
        releaseIdxs.sort(function (a, b) { return a - b; });
        if (releaseIdxs.length === 0) continue;
        var finalRelease = releaseIdxs[releaseIdxs.length - 1];
        var intermediateCount = releaseIdxs.length - 1; // all but the last
        if (intermediateCount < 1) continue;
        if (motifOpenCountAt(intervals, finalRelease, endDefault) !== 0) continue;

        var observationIdx = -1;
        for (i = 0; i < bookEventIdxs.length; i++) {
            if (bookEventIdxs[i] > finalRelease) { observationIdx = bookEventIdxs[i]; break; }
        }
        if (observationIdx === -1) continue;

        return true; // this book qualifies -- motif present
    }
    return false;
}

// Motif C -- REUSE_AFTER_RELEASE: the SAME logical (userId, bookId) pair -- not merely the same
// numeric entity id reused for an unrelated pair -- is released (hold or loan closed) and then a
// later interval opens again for that identical pair. Loan and hold reuse are checked
// independently and either is sufficient. Does not separately verify end-before-next-start
// ordering -- see Section 4's note above.
function motifPairReuseCyclePresent(intervals) {
    var byPair = {};
    for (var i = 0; i < intervals.length; i++) {
        var key = intervals[i].userId + "," + intervals[i].bookId;
        if (!byPair[key]) byPair[key] = [];
        byPair[key].push(intervals[i]);
    }
    for (var pairKey in byPair) {
        var ivs = byPair[pairKey].slice().sort(function (a, b) { return a.startIdx - b.startIdx; });
        for (var j = 0; j < ivs.length - 1; j++) {
            if (ivs[j].endIdx !== -1) return true; // released, then a later create exists for the same pair
        }
    }
    return false;
}

function motifCPresent(trace) {
    var holds = motifHoldIntervals(trace);
    var loans = motifLoanIntervals(trace);
    return motifPairReuseCyclePresent(loans) || motifPairReuseCyclePresent(holds);
}

var MOTIF_DETECTORS = {
    "MOTIF_B_PRESENT": motifBPresent,
    "MOTIF_C_PRESENT": motifCPresent
};

function traceHasMotif(trace, motifName) {
    var fn = MOTIF_DETECTORS[motifName];
    if (!fn) return false;
    return fn(trace);
}

// ============================================================
// Section 5: CTD Parameter Coverage (GENERIC ENGINE + LIBRARY-SPECIFIC CONFIG)
// ============================================================
// Purpose: measure how broad a spread of input-value *equivalence classes* (not raw values, not
// outcomes, not persistent state) an ensemble submitted to each create/delete action -- a
// combinatorial-testing coverage metric, independent of Business Coverage.
//
// Inputs and outputs: ctdParameterCoverageFunction(ensemble) -> 0-100; ctdParameterCoverageDetails
// /ctdParameterCoverageBreakdown(ensemble) -> the same, broken down for inspection rather than
// ranking.
//
// General principle (reusable, but under specific assumptions -- see caveat below): classify each
// create/delete request's submitted values into a small set of equivalence classes (VALID,
// VALID_NONEXISTENT, DELETED, MISSING, NULL, WRONG_TYPE, OUT_OF_RANGE/EMPTY), combine them per
// action into one "action:class1[,class2]" string, enumerate which combinations the test
// generators can actually reach, and score coverage as the fraction of that declared universe hit
// by the ensemble. This classify -> combine -> enumerate -> score pipeline is the ENGINE below
// (classifyCtdIdValue/classifyCtdStringValue, ctdExtractFieldValue/ctdExtractRawValues,
// ctdIdentifyAction, classifyCtdCombination, ctdParameterCoverage*) and needs no changes as long as
// the new system's own CONFIG (below) fits its actual schema; it is driven entirely by that CONFIG.
//
// Reusable-under-assumptions caveat: classifyCtdIdValue's VALID/VALID_NONEXISTENT split assumes
// ids are integers with a reserved high range meaning "deliberately nonexistent"
// (CTD_NONEXISTENT_ID_THRESHOLD) and that a Provengo RTV template string is also a valid id
// (CTD_RTV_TEMPLATE_PATTERN); classifyCtdCombination's DELETED override assumes a deleted entity
// is distinguishable only via error-description text, not via its own response code or field.
// None of this is a universal REST convention -- it is specific to how this harness's own
// generators construct ids and error messages. A new system may use UUIDs, soft-delete flags, or
// distinct response codes for "deleted" vs. "never existed", any of which would need different
// classifiers, not just different CTD_ACTION_SPEC values.
//
// Library-specific implementation (CONFIG): CTD_ACTION_ROUTES (verb+path -> action name),
// CTD_ACTION_SPEC (per-action fields, their source and classifier, and the deleted-entity
// description-text patterns), CTD_FEASIBLE_COMBINATIONS_BY_ACTION/CTD_UNIVERSE (the declared
// 26-unit universe, enumerated from what this system's generators in interfaces.library.js can
// actually produce -- not a full theoretical cross-product), and CTD_NONEXISTENT_ID_THRESHOLD/
// CTD_RTV_TEMPLATE_PATTERN (this system's id/RTV conventions, per the caveat above). See each
// declaration's own comment.
//
// Adaptation requirement for a new REST API: rebuild every CONFIG item from the new system's own
// OpenAPI spec and generator functions, and confirm the ENGINE's id/string classification
// assumptions above actually fit that system before reusing classifyCtdIdValue/
// classifyCtdStringValue unchanged; the rest of the ENGINE needs no changes, as long as the new
// system's events are also single-event-actions REST events (Section 2).

// Numbers below this threshold are treated as real ids; at or above it, as ids known not to
// exist (VALID_NONEXISTENT). Library-specific convention.
var CTD_NONEXISTENT_ID_THRESHOLD = 1000000;
// RTV template referencing a created entity, e.g. "@{USER3}", "@{BOOK12}", "@{HOLD5}". Provengo
// RTV convention, not Library-specific, but a config knob nonetheless.
var CTD_RTV_TEMPLATE_PATTERN = /^@\{[A-Z]+\d+\}$/;

// Library-specific: maps (HTTP verb, URL path shape) to an action name.
var CTD_ACTION_ROUTES = [
    { method: "POST", path: /^\/books$/, action: "createBook" },
    { method: "POST", path: /^\/users$/, action: "createUser" },
    { method: "POST", path: /^\/loans$/, action: "createLoan" },
    { method: "POST", path: /^\/holds$/, action: "createHold" },
    { method: "DELETE", path: /^\/books\/[^/]+$/, action: "deleteBook" },
    { method: "DELETE", path: /^\/users\/[^/]+$/, action: "deleteUser" },
    { method: "DELETE", path: /^\/holds\/[^/]+$/, action: "deleteHold" },
    { method: "DELETE", path: /^\/loans\/[^/]+\/[^/]+$/, action: "deleteLoan" }
];

// Library-specific: field names, sources, classifiers and deleted-detection patterns, per action.
// deleteLoan is "joint": its (userId, bookId) stand for one loan relationship, not two
// independently-classifiable fields - confirmed from tryToDeleteNonexistingLoanAndExpectError/
// tryToDeleteDeletedLoanAndExpectError, which always send both ids the same way (both plain, or
// both RTV-resolved) - no generator produces "one side deleted, the other fine" for a loan delete.
var CTD_ACTION_SPEC = {
    createBook: { fields: [{ name: "title", source: "body", classifier: classifyCtdStringValue }] },
    createUser: { fields: [{ name: "name", source: "body", classifier: classifyCtdStringValue }] },
    createLoan: {
        fields: [
            { name: "userId", source: "parameters", classifier: classifyCtdIdValue, deletedPattern: /the reader no longer exists/ },
            { name: "bookId", source: "parameters", classifier: classifyCtdIdValue, deletedPattern: /the book no longer exists/ }
        ]
    },
    createHold: {
        fields: [
            { name: "userId", source: "parameters", classifier: classifyCtdIdValue, deletedPattern: /the reader no longer exists/ },
            { name: "bookId", source: "parameters", classifier: classifyCtdIdValue, deletedPattern: /the book no longer exists/ }
        ]
    },
    deleteBook: { fields: [{ name: "id", source: "parameters", classifier: classifyCtdIdValue, deletedPattern: /the book no longer exists/ }] },
    deleteUser: { fields: [{ name: "id", source: "parameters", classifier: classifyCtdIdValue, deletedPattern: /the reader no longer exists/ }] },
    deleteHold: { fields: [{ name: "id", source: "parameters", classifier: classifyCtdIdValue, deletedPattern: /the hold no longer exists/ }] },
    deleteLoan: { joint: true, deletedPattern: /the loan no longer exists/, nonexistentPattern: /the loan does not exist/ }
};

// Library-specific: enumerated directly from the actual generator functions in
// interfaces.library.js (tryTo*WithNonexistent*/tryTo*WithDeleted* pairs), not a cross-product of
// theoretical classes - MISSING/NULL/WRONG_TYPE/OUT_OF_RANGE classes are unreachable now that the
// fuzzing/variant layer is gone (the classifiers below still produce them if given such a value -
// no generator does, so they stay generic/unused).
var CTD_FEASIBLE_COMBINATIONS_BY_ACTION = {
    createBook: ["VALID"],
    createUser: ["VALID"],
    // (userId, bookId); DELETED,DELETED and DELETED,VALID_NONEXISTENT are not feasible - no
    // generator (tryToCreateLoanWithDeletedUserAndBookAndExpectError etc.) produces them.
    createLoan: [
        "VALID,VALID", "VALID,VALID_NONEXISTENT", "VALID_NONEXISTENT,VALID", "VALID_NONEXISTENT,VALID_NONEXISTENT",
        "DELETED,VALID", "VALID,DELETED"
    ],
    // (userId, bookId); structurally identical to createLoan.
    createHold: [
        "VALID,VALID", "VALID,VALID_NONEXISTENT", "VALID_NONEXISTENT,VALID", "VALID_NONEXISTENT,VALID_NONEXISTENT",
        "DELETED,VALID", "VALID,DELETED"
    ],
    deleteBook: ["VALID", "VALID_NONEXISTENT", "DELETED"],
    deleteUser: ["VALID", "VALID_NONEXISTENT", "DELETED"],
    deleteHold: ["VALID", "VALID_NONEXISTENT", "DELETED"],
    // Joint relationship class - see CTD_ACTION_SPEC.deleteLoan's comment.
    deleteLoan: ["VALID", "VALID_NONEXISTENT", "DELETED"]
};

/**
 * Generic: classifies a submitted id-typed value into MISSING/NULL/WRONG_TYPE/OUT_OF_RANGE/
 * VALID/VALID_NONEXISTENT, using only the two config constants above.
 *
 * @param {*} raw
 * @returns {string}
 */
function classifyCtdIdValue(raw) {
    if (raw === undefined) return "MISSING";
    if (raw === null) return "NULL";
    if (typeof raw === "boolean") return "WRONG_TYPE";
    if (typeof raw === "object") return "WRONG_TYPE"; // plain objects and arrays alike
    if (typeof raw === "string") {
        if (CTD_RTV_TEMPLATE_PATTERN.test(raw)) return "VALID";
        if (/^-?\d+$/.test(raw)) {
            const n = parseInt(raw, 10);
            if (n <= 0) return "OUT_OF_RANGE";
            return n >= CTD_NONEXISTENT_ID_THRESHOLD ? "VALID_NONEXISTENT" : "VALID";
        }
        return "WRONG_TYPE"; // non-numeric, non-template string, e.g. "bad-id"
    }
    if (typeof raw === "number") {
        if (isNaN(raw)) return "WRONG_TYPE";
        if (raw <= 0) return "OUT_OF_RANGE";
        return raw >= CTD_NONEXISTENT_ID_THRESHOLD ? "VALID_NONEXISTENT" : "VALID";
    }
    return "WRONG_TYPE";
}

/**
 * Generic: classifies a submitted string-typed value into MISSING/NULL/WRONG_TYPE/EMPTY/VALID.
 * No existing/nonexistent distinction - title/name aren't entity references.
 *
 * @param {*} raw
 * @returns {string}
 */
function classifyCtdStringValue(raw) {
    if (raw === undefined) return "MISSING";
    if (raw === null) return "NULL";
    if (typeof raw !== "string") return "WRONG_TYPE";
    return raw === "" ? "EMPTY" : "VALID";
}

/**
 * Generic: reads one field's raw submitted value per its spec entry's declared source:
 * data.parameters (every single-event action's logical ids, and description) or data.body
 * (JSON-parsed - title/name are not carried in parameters). Returns undefined if the event
 * doesn't carry it.
 *
 * @param {Event} event
 * @param {{name:string, source:string}} fieldSpec
 * @returns {*}
 */
function ctdExtractFieldValue(event, fieldSpec) {
    const d = event && event.data;
    if (!d) return undefined;
    if (fieldSpec.source === "parameters") {
        return d.parameters ? d.parameters[fieldSpec.name] : undefined;
    }
    if (typeof d.body !== "string") return undefined;
    let parsed;
    try { parsed = JSON.parse(d.body); } catch (e) { return undefined; }
    return parsed && typeof parsed === "object" ? parsed[fieldSpec.name] : undefined;
}

/**
 * Generic: reads the raw submitted value(s) for a (non-joint) action's fields off the event, in
 * field order. Returns null for a joint spec - those are classified directly from description
 * text, not via per-field raw values.
 *
 * @param {Event} event
 * @param {Object} spec One CTD_ACTION_SPEC entry.
 * @returns {Array<*>|null}
 */
function ctdExtractRawValues(event, spec) {
    const d = event && event.data;
    if (!d || spec.joint) return null;
    return spec.fields.map(function (f) { return ctdExtractFieldValue(event, f); });
}

/**
 * Generic engine, library-specific config: identifies the action an event performs from its HTTP
 * verb + URL path, per CTD_ACTION_ROUTES. Returns null for anything else (reads, unrecognized
 * routes, or malformed/missing method/url).
 *
 * @param {Event} event
 * @returns {string|null}
 */
function ctdIdentifyAction(event) {
    const d = event && event.data;
    if (!d || typeof d.method !== "string" || typeof d.url !== "string") return null;
    let path;
    try { path = "/" + d.url.split("://")[1].split("/").slice(1).join("/").split("?")[0]; }
    catch (e) { return null; }
    // Indexed directly (not via an intermediate per-iteration const) - Rhino caches that
    // intermediate binding's first value across the whole loop instead of re-reading it on every
    // iteration, so every event would otherwise be tested only against CTD_ACTION_ROUTES[0]. This
    // is a Rhino compatibility constraint, not a Library-specific detail - preserve the direct
    // indexing form in any reuse of this function.
    for (let i = 0; i < CTD_ACTION_ROUTES.length; i++) {
        if (d.method === CTD_ACTION_ROUTES[i].method && CTD_ACTION_ROUTES[i].path.test(path)) {
            return CTD_ACTION_ROUTES[i].action;
        }
    }
    return null;
}

/**
 * Generic engine: classifies an event into an "action:class1[,class2]" CTD combination string, or
 * null if it's not a recognized create/delete action, isn't in CTD_ACTION_SPEC, or its value(s)
 * can't be read. DELETED is library-specific in origin (see CTD_ACTION_SPEC's deletedPattern
 * comments) but the override mechanism itself -- description-text signals a class the raw value
 * alone cannot distinguish -- is a reusable idea for any system with a similar "deleted looks like
 * valid" ambiguity.
 *
 * @param {Event} event
 * @returns {string|null}
 */
function classifyCtdCombination(event) {
    const action = ctdIdentifyAction(event);
    if (!action) return null;
    const spec = CTD_ACTION_SPEC[action];
    if (!spec) return null;
    const d = event.data;
    const description = (d.parameters && typeof d.parameters.description === "string") ? d.parameters.description : "";

    if (spec.joint) {
        let cls = "VALID";
        if (spec.deletedPattern.test(description)) cls = "DELETED";
        else if (spec.nonexistentPattern.test(description)) cls = "VALID_NONEXISTENT";
        return action + ":" + cls;
    }

    const raws = ctdExtractRawValues(event, spec);
    if (raws === null) return null;

    const classes = raws.map(function (v, i) {
        const fieldSpec = spec.fields[i];
        let cls = fieldSpec.classifier(v);
        if (cls === "VALID" && fieldSpec.deletedPattern && fieldSpec.deletedPattern.test(description)) {
            cls = "DELETED";
        }
        return cls;
    });
    return action + ":" + classes.join(",");
}

// Generic derivation from the (library-specific) feasible-combinations table above.
var CTD_UNIVERSE = (function () {
    const units = [];
    const actions = Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);
    // Indexed directly (not via an intermediate per-iteration const) - Rhino does not give that
    // intermediate binding a fresh value per outer-loop iteration when read by a nested loop,
    // silently rebuilding the whole universe from only the first action's combos. Rhino
    // compatibility constraint, not library-specific - preserve in any reuse.
    for (let i = 0; i < actions.length; i++) {
        for (let j = 0; j < CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]].length; j++) {
            units.push(actions[i] + ":" + CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]][j]);
        }
    }
    return units;
})();
var CTD_UNIVERSE_SET = new Set(CTD_UNIVERSE);
var CTD_UNIVERSE_SIZE = CTD_UNIVERSE.length; // 26

/**
 * Generic: distinct feasible CTD combinations hit (Set - repeats count once), plus any classified
 * combination OUTSIDE the declared universe - diagnostic only, never counted in the score. A
 * non-empty outsideUniverse would mean the enumeration is missing a generator case.
 *
 * @param {Event[][]} ensemble Test suite to be measured.
 * @returns {{hit: Set<string>, outsideUniverse: Set<string>}}
 */
function ctdParameterCoverageDetails(ensemble) {
    const hit = new Set();
    const outsideUniverse = new Set();
    // classification+recording is factored into its own function, called once per event, rather
    // than using an intermediate `const combo = ...` declared directly in the loop body - Rhino
    // does not give that kind of per-iteration binding a fresh value on every pass through a
    // nested loop (same root cause as the CTD_UNIVERSE fix above), silently classifying every
    // event in the ensemble as if it were the very first one. Rhino compatibility constraint.
    function classifyAndRecord(event) {
        var combo = classifyCtdCombination(event);
        if (combo === null) return;
        if (CTD_UNIVERSE_SET.has(combo)) hit.add(combo);
        else outsideUniverse.add(combo);
    }
    for (let test of ensemble) for (let event of test) classifyAndRecord(event);
    return { hit: hit, outsideUniverse: outsideUniverse };
}

/**
 * Generic: CTD Parameter Coverage, 0-100: fraction of the fixed 26-unit feasible-combination
 * universe attempted by this ensemble (accepted or rejected). Deterministic, monotonic, 0 for an
 * empty ensemble.
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns CTD Parameter coverage, 0-100.
 */
function ctdParameterCoverageFunction(ensemble) {
    return (ctdParameterCoverageDetails(ensemble).hit.size / CTD_UNIVERSE_SIZE) * 100;
}

/**
 * Generic: reporting breakdown, NOT the ranking score itself - per-action hit/missing combination
 * lists plus outside-universe classifications. Not used by ctdParameterCoverageFunction; call
 * separately for inspection.
 *
 * @param {Event[][]} ensemble Test suite to be measured.
 * @returns {{unitsHit:number, universeSize:number, perAction:Object<string,{hit:string[],
 *   missing:string[], universeSize:number}>, outsideUniverse:string[]}}
 */
function ctdParameterCoverageBreakdown(ensemble) {
    const details = ctdParameterCoverageDetails(ensemble);
    const actions = Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);
    const perAction = {};
    // Indexed directly (not via an intermediate per-iteration const) - same Rhino caching issue
    // as ctdIdentifyAction above.
    for (let i = 0; i < actions.length; i++) {
        const hitCombos = [];
        const missingCombos = [];
        for (let j = 0; j < CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]].length; j++) {
            const unit = actions[i] + ":" + CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]][j];
            (details.hit.has(unit) ? hitCombos : missingCombos).push(CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]][j]);
        }
        perAction[actions[i]] = { hit: hitCombos, missing: missingCombos, universeSize: CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]].length };
    }
    return {
        unitsHit: details.hit.size,
        universeSize: CTD_UNIVERSE_SIZE,
        perAction: perAction,
        outsideUniverse: Array.from(details.outsideUniverse)
    };
}

// ============================================================
// Section 6: Logarithmic Aggregation (GENERIC, with one important caveat)
// ============================================================
// Purpose: combine several independent "did the ensemble ever reach signal X" booleans into one
// [0,1] Business Coverage number, damping each signal's contribution by how many of the
// ensemble's traces hit it, relative to the ensemble's own size -- so a signal hit by every trace
// isn't worth proportionally more than one hit by just one trace out of many.
//
// Inputs and outputs: stateMotifLogScore(ensemble, signals) -> a number in [0,1]; signals is an
// array of signal-name strings.
//
// General principle (the aggregation math itself IS fully generic): for each signal, count how
// many traces in the ensemble hit it, divide its log(1+count) by the ensemble's own
// log(1+ensemble.length), and average that equally across however many signals were passed in.
// This formula has no idea what a "state" or a "motif" is and works for any N named signals.
//
// The one part that is NOT generic: for each signal name, this function must decide HOW to check
// whether a given trace hits it -- and that dispatch is currently a hardcoded, explicit string
// comparison against the two literal motif names ("MOTIF_B_PRESENT"/"MOTIF_C_PRESENT"), routing
// to traceHasMotif for exactly those two and to traceHasStateFeatureREST for everything else. It
// does not consult the MOTIF_DETECTORS/REST_STATE_DETECTORS registries themselves to decide which
// path to take (traceHasMotif does that internally, once dispatch has already been decided here).
// A new system reusing this aggregation would need to either keep this same two-tier convention
// (a fixed set of "extra" named signals detected one way, everything else detected another way)
// or generalize the dispatch - not done in this restructuring.
//
// @param {Event[][]} ensemble Test suite to be ranked.
// @param {string[]} signals Signal names, each either a STATE_FEATURES entry or "MOTIF_B_PRESENT"/"MOTIF_C_PRESENT".
// @returns {number} Business Coverage in [0,1].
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
            if (signal === "MOTIF_B_PRESENT" || signal === "MOTIF_C_PRESENT") {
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

// ============================================================
// Section 7: Final G2 Ranking Function (current production default)
// ============================================================
//
// Current production configuration ("G2"):
//
// Business Coverage (3 Snapshot States + Motif B + Motif C, equally weighted): 50% (G2_BUSINESS_WEIGHT)
// CTD Parameter Coverage:                                                     50% (G2_CTD_WEIGHT)
//
// Snapshot States: 4, 5, 9 (REST-reconstructed, Section 3)
// Temporal Motifs: Motif B, Motif C (REST-reconstructed, Section 4)
// Equal signal weighting: 1/5 each (stateMotifLogScore divides by signals.length)
// Signal aggregation: Logarithmic (Section 6)
// CTD universe: 26 feasible combinations (Section 5, unchanged)
//
// This is the active ranking function for
// `provengo ensemble --ranking-function=restR50BestMotifSubsetRankingFunction`, and is also what
// the default `rankingFunction()` entry point (Section 1) calls.
//
// Evidence (Stage 4.57 ablation, "armG2_mixed_bestmotifs_repl", 12 real-SUT-validated
// ensembles): mean 13.25/14 known faults detected, median 13/14, stdev ~0.72, basic faults
// B1-B6 detected in 12/12 ensembles. Beat REST-R50 alone (no motifs: mean 10.08/14) and either
// motif alone (Motif B alone: mean 13.00/14; Motif C alone: mean 11.67/14). A further attempt to
// upweight Motif C's contribution (Stage 4.58) was started but left incomplete (partial
// validation only, no comparison summary) and is therefore NOT implemented here -- this section
// is the last fully completed, real-SUT-validated configuration. This evidence is what justifies
// treating G2's coverage score as a proxy for fault-detection potential in this system; it is not
// itself a fault count, and how strongly that proxy relationship holds on a new system is an
// empirical question to validate there, not an assumption to import along with the formula.
//
// "Best motif subset" in the function name refers to the Stage 4.56 finding that a third
// candidate motif (relationship-chain) added no real discriminating signal and is correctly
// excluded (see Section 4).
//
// Reusable shape vs. library-specific wiring: combining a Business Coverage aggregate with a CTD
// Parameter Coverage aggregate via a weighted sum is a reusable template (see Section 1); what's
// library-specific is the signal list fed to stateMotifLogScore and the validated 50/50 split.
//
// @param {Event[][]} ensemble Test suite to be ranked.
// @returns {number} Combined G2 coverage, 0-100.
function restR50BestMotifSubsetRankingFunction(ensemble) {
    var businessCoverage = stateMotifLogScore(ensemble, STATE_FEATURES.concat(["MOTIF_B_PRESENT", "MOTIF_C_PRESENT"]));
    var ctdCoverage = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (G2_BUSINESS_WEIGHT * businessCoverage + G2_CTD_WEIGHT * ctdCoverage);
}
