// @provengo summon ctrl

/**
 * ============================================================================
 * G2 Ranking Function — Presentation Copy
 * ============================================================================
 *
 * This file is a clean, self-contained presentation copy of the current
 * experimentally validated winning test-suite ranking function for the
 * Provengo `ensemble` command. It is NOT the production file — the project's
 * real ranking implementation lives at
 * library/provengo/meta-spec/ensemble-code.js and is untouched by this copy.
 * This file exists only so the scoring logic can be read and explained in one
 * place, without the surrounding research scaffolding (losing ablation arms,
 * unfinished pilots, dead code).
 *
 * WHAT A "RANKING FUNCTION" DOES
 * A ranking function takes an ensemble (a test suite — an array of traces,
 * each trace an array of events) and returns a single number, 0-100, scoring
 * how good a suite that is. Provengo's genetic ensemble search uses this
 * score to select which generated test suites to keep. A higher score should
 * mean a more useful, more bug-revealing test suite.
 *
 * BUSINESS COVERAGE FEATURES
 * Raw code coverage (which lines ran) says nothing about whether a test
 * suite exercised the *business scenarios* that are actually risky in this
 * domain — e.g. two readers fighting over the same book, or a hold outliving
 * the loan it was meant to block. BUSINESS_COVERAGE_FEATURES are five such
 * scenarios, hand-picked because they are where the library's business rules
 * (not just its code paths) get stressed. They split into two kinds:
 *
 *   - SNAPSHOT STATE FEATURES (3): true/false facts about the system's state
 *     that can be read off from a count of what is open *right now* — e.g.
 *     "does any book currently have 2+ active holds?". No history is needed,
 *     only a snapshot.
 *
 *   - TEMPORAL STATE FEATURES (2, "Motifs"): patterns that can only be seen
 *     by watching how holds/loans open and close *over time* in a trace — a
 *     single snapshot can never reveal them, because they are about ORDER
 *     (something must happen, then later something else must happen).
 *
 * CTD PARAMETER COVERAGE
 * Separately from business scenarios, CTD (Combinatorial Test Design)
 * Parameter Coverage measures how many of a fixed, enumerated set of 26
 * "interesting" parameter combinations (valid id / nonexistent id / deleted
 * id / empty string, etc., crossed per API action) a suite actually submits
 * to the SUT — rejected or accepted. It is complementary to Business
 * Coverage: Business Coverage asks "did the suite reach a risky system
 * state?"; CTD asks "did the suite probe a risky combination of inputs?".
 *
 * HOW THE SCORES COMBINE
 * The combined G2 score is a flat 50/50 split between Business Coverage and
 * CTD Parameter Coverage:
 *
 *   g_i(E)            = log(1 + count_i(E)) / log(1 + |E|)
 *                        -- for each of the 5 Business Coverage signals,
 *                        where count_i(E) is how many distinct traces in
 *                        ensemble E reach signal i, and |E| is the ensemble
 *                        size. The log damps the score so that, e.g., going
 *                        from 1 to 2 hits matters more than from 8 to 9.
 *
 *   BusinessCoverage(E) = (g_SNAPSHOT4 + g_SNAPSHOT5 + g_SNAPSHOT9
 *                          + g_MOTIF_B + g_MOTIF_C) / 5
 *
 *   CTD(E)            = (number of the 26 feasible parameter combinations
 *                         hit anywhere in E) / 26
 *
 *   G2(E) = 100 * (0.5 * BusinessCoverage(E) + 0.5 * CTD(E))
 *
 * CURRENT WINNER AND ITS EVIDENCE
 * The configuration implemented below — three Snapshot States (4, 5, 9) plus
 * Motif B (deferred effect) and Motif C (reuse after release), each counted
 * via the REST-reconstructed observer so all five signals are measured the
 * same way, combined 50/50 with the 26-unit CTD universe — is registered in
 * the research codebase as `restR50BestMotifSubsetRankingFunction` (Stage
 * 4.56/4.57's "Arm G2"). It is the latest *completed, real-SUT-validated*
 * configuration as of this writing:
 *
 *   - Stage 4.57 ablation, arm "armG2_mixed_bestmotifs_repl", 12 real-SUT
 *     validated ensembles: mean 13.25/14 known faults detected, median 13/14,
 *     standard deviation ~0.72, all 6 basic faults (B1-B6) detected in 12/12
 *     ensembles.
 *   - It beat REST-R50 alone (no motifs; arm D2: mean 10.08/14) and either
 *     motif alone (Motif B alone: mean 13.00/14; Motif C alone: mean
 *     11.67/14) — the combination of both motifs together with the three
 *     snapshot states is the best completed configuration found.
 *   - A further attempt to upweight Motif C (Stage 4.58, weights 1.5x/2.0x)
 *     was started but is NOT complete (only 6 of 8 planned selections were
 *     validated for the 1.5x variant, 0 of 8 for the 2.0x variant, and no
 *     summary comparison exists). Per the standing instruction not to treat
 *     an unfinished experiment as a new winner, Stage 4.58 is NOT adopted
 *     here — this file implements the unweighted Stage 4.57 "G2" winner.
 *
 * This is a presentation artifact: exact in its logic, but simplified in
 * organization relative to the research project it was extracted from.
 * ============================================================================
 */


// ============================================================================
// SECTION A — Business Coverage Features
// ============================================================================
// Five signals: three Snapshot States, two Temporal States ("Motifs"). All
// five are measured the same way for G2 — by reconstructing hold/loan
// lifecycles directly from the REST events in a trace, not from native
// Provengo Ctrl markers. This REST-based state reconstruction was validated
// at 100% TP/FP/FN/TN parity against the native markers (see Stage 4.55's
// rest_state_parity_validation.json) before being used here; it exists so
// that hand-built or REST-only traces, which never carry a native marker
// event, are not scored zero on Business Coverage purely because of how they
// were produced. The Motif detectors below are JS ports of Stage 4.51's
// Python motif predicates, each separately validated at 100% parity against
// those Python originals on a 58-trace mixed population before being wired
// into any ranking function.

var SNAPSHOT_STATE_FEATURES = [
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",                  // State 4
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",               // State 5
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS"    // State 9
];

// ---------------------------------------------------------------------
// A.1 — Snapshot State Features (4, 5, 9): REST-based reconstruction
// ---------------------------------------------------------------------
// Each detector makes a single forward pass over the trace, checking its
// condition immediately after every successful Hold/Loan mutation. This
// mirrors generator semantics (yield right after a mutation) WITHOUT ever
// cloning a timeline of snapshot objects: an earlier version that cloned a
// snapshot per event (via Object.assign) was found to make the real
// Provengo CLI's Rhino engine hang indefinitely (18+ minutes, killed, on a
// 117-event trace) — this inline-check form avoids per-event object cloning
// entirely and must be preserved as-is.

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

// State 4 — BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: some book has 2+ concurrently
// open holds.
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

// State 5 — USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: some user simultaneously
// holds an active loan on one book and an active hold on a *different*
// book.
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

// State 9 — USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS: some user holds
// active holds on 2+ distinct books at once.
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

var SNAPSHOT_STATE_DETECTORS = {
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS": restDetectState4,
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS": restDetectState5,
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS": restDetectState9
};

function traceHasSnapshotState(trace, feature) {
    var detector = SNAPSHOT_STATE_DETECTORS[feature];
    if (!detector) return false;
    return detector(trace);
}

// ---------------------------------------------------------------------
// A.2 — Temporal State Features ("Motifs" B and C): REST-based, order-
// sensitive reconstruction
// ---------------------------------------------------------------------
// Unlike the Snapshot States above, these cannot be decided from any single
// point in the trace — they are statements about the *order* in which holds
// and loans on a book, or a (user, book) pair, open and close. These are
// genuinely REST-reconstructed signals, not a presentation relabeling of a
// native Provengo Ctrl marker — no such marker exists for either motif.

function motifPathOf(event) {
    var url = event && event.data && event.data.url;
    if (!url) return null;
    try {
        var afterScheme = url.split("://")[1] || url;
        var afterHost = afterScheme.split("/").slice(1).join("/");
        return "/" + afterHost.split("?")[0];
    } catch (e) { return null; }
}

function motifExpectsSuccess(data) {
    var codes = data && data.expectedResponseCodes;
    if (!codes || typeof codes.length !== "number" || codes.length === 0) return false;
    for (var i = 0; i < codes.length; i++) {
        var c = codes[i];
        if (typeof c !== "number" || c < 200 || c >= 300) return false;
    }
    return true;
}

function motifClassifyEntityType(path) {
    if (!path) return null;
    if (path.indexOf("/books") !== -1) return "Book";
    if (path.indexOf("/users") !== -1) return "User";
    if (path.indexOf("/holds") !== -1) return "Hold";
    if (path.indexOf("/loans") !== -1) return "Loan";
    return null;
}

/** All Hold intervals: {holdId, userId, bookId, startIdx, endIdx (-1 if never closed)}. */
function motifHoldIntervals(trace) {
    var openHolds = {}; // holdId -> interval object (mutated in place, then closed)
    var intervals = [];
    for (var idx = 0; idx < trace.length; idx++) {
        var ev = trace[idx];
        var data = ev && ev.data;
        if (!data || data.lib !== "REST") continue;
        if (motifClassifyEntityType(motifPathOf(ev)) !== "Hold") continue;
        if (!motifExpectsSuccess(data)) continue;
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
        if (motifClassifyEntityType(motifPathOf(ev)) !== "Loan") continue;
        if (!motifExpectsSuccess(data)) continue;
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

function motifOpenCountAt(intervals, idx, endDefault) {
    var count = 0;
    for (var i = 0; i < intervals.length; i++) {
        var end = intervals[i].endIdx === -1 ? endDefault : intervals[i].endIdx;
        if (intervals[i].startIdx <= idx && idx < end) count++;
    }
    return count;
}

// Motif B — DEFERRED_EFFECT_ON_LAST_RELEASE: a book is blocked by 2+
// concurrent holds/loans at once (a "multi-blocked window"); while blocked,
// some request referencing that book is captured (gated by
// motifExpectsSuccess / the response-code check above, so a rejected probe
// does not count); later, every blocking relationship on that book is
// released (motifOpenCountAt(...) === 0, i.e. fully open-count zero, at the
// final release — numeric 0, not a truthy/falsy check, so it tolerates
// either numeric or string ids flowing through intervals' startIdx/endIdx
// bookkeeping above); and finally, a request referencing the book is
// observed strictly after that last release. All four conditions must hold
// on the same book for the motif to be present on a trace.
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

// Motif C — REUSE_AFTER_RELEASE: the SAME logical (userId, bookId) pair — not
// merely the same numeric entity id reused for an unrelated pair — is
// released (hold or loan closed) and then a later interval opens again for
// that identical pair. Loan and hold reuse are checked independently and
// either is sufficient.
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

var TEMPORAL_STATE_DETECTORS = {
    "MOTIF_B_PRESENT": motifBPresent,
    "MOTIF_C_PRESENT": motifCPresent
};

function traceHasTemporalState(trace, motifName) {
    var fn = TEMPORAL_STATE_DETECTORS[motifName];
    if (!fn) return false;
    return fn(trace);
}

// ---------------------------------------------------------------------
// A.3 — Combined Business Coverage score
// ---------------------------------------------------------------------
// Averages the per-signal log-damped trace-frequency g_i(E) (see the header
// formula) equally across however many signals are passed in. G2 calls this
// with exactly 5 signals: the 3 Snapshot States plus Motif B and Motif C.

function businessCoverageLogScore(ensemble, signals) {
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
                hit = traceHasTemporalState(trace, signal);
            } else {
                hit = traceHasSnapshotState(trace, signal);
            }
            if (hit) count++;
        }
        total += Math.log(1 + count) / denominator;
    }
    return total / signals.length;
}


// ============================================================================
// SECTION B — CTD Parameter Coverage (26 units)
// ============================================================================
// Measures combinations of parameter equivalence classes submitted to
// create/delete actions, rather than raw values, outcomes, or persistent
// state. Symmetry reduction treats user/book ids by class rather than
// numeric identity, so renaming an id does not create a new combination.
//
// Parameters are classified by type: string parameters (title/name) via
// classifyCtdStringValue, id parameters (userId/bookId/id) via
// classifyCtdIdValue. Id classification distinguishes VALID (a reference to
// an existing entity) from VALID_NONEXISTENT (a well-formed reference to an
// entity that was never created).
//
// Classification reads the submitted request body/URL directly rather than
// the SUT's response, since a single response code cannot reveal whether
// multiple fields were simultaneously invalid.
//
// CTD_FEASIBLE_COMBINATIONS_BY_ACTION enumerates, per action, the
// combinations its test generators can actually produce, rather than the
// full cross-product of classes — not every combination is reachable. This
// is the project's exact official implementation, preserved unchanged.

// Numbers below this threshold are treated as real ids; at or above it, as
// ids known not to exist (VALID_NONEXISTENT).
var CTD_NONEXISTENT_ID_THRESHOLD = 1000000;
// RTV template referencing a created entity, e.g. "@{USER3}", "@{BOOK12}", "@{HOLD5}".
var CTD_RTV_TEMPLATE_PATTERN = /^@\{[A-Z]+\d+\}$/;

/**
 * Classifies a submitted id-typed value into MISSING/NULL/WRONG_TYPE/OUT_OF_RANGE/VALID/
 * VALID_NONEXISTENT. See the section comment above for VALID vs VALID_NONEXISTENT.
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
 * Classifies a submitted string-typed value into MISSING/NULL/WRONG_TYPE/EMPTY/VALID. No
 * existing/nonexistent distinction - title/name aren't entity references.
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

// Action identity comes from HTTP verb + URL path; every action's logical
// ids live in data.parameters uniformly -- title/name are the one
// exception, carried only in data.body.
//
// DELETED is new: a deleted entity's id is numerically identical to a
// currently-valid one (same small logical id), so it cannot be told apart
// from VALID by value alone. The only signal is the rejecting story's own
// data.parameters.description text ("... no longer exists" vs "... does not
// exist") -- written by the specific interface function called
// (tryTo*WithDeleted* vs tryTo*WithNonexistent*) at construction time, not
// derived from the SUT's actual response. This keeps classification an
// event-local, single-event decision (no cross-trace history needed) and
// keeps classifying the submitted request's intent, not its outcome -- same
// as every other class.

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

// Per-action factor spec: where to read each field's submitted value from,
// which generic classifier applies, and (for id fields) the description
// pattern that means "this field specifically refers to a deleted entity".
// deleteLoan is "joint": its (userId, bookId) stand for one loan
// relationship, not two independently-classifiable fields -- no generator
// produces "one side deleted, the other fine" for a loan delete.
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

/**
 * Reads one field's raw submitted value per its spec entry's declared source: data.parameters
 * (every single-event action's logical ids, and description) or data.body (JSON-parsed - title/
 * name are not carried in parameters). Returns undefined if the event doesn't carry it.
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
 * Reads the raw submitted value(s) for a (non-joint) action's fields off the event, in field
 * order. Returns null for a joint spec - those are classified directly from description text, not
 * via per-field raw values.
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
 * Identifies the action an event performs from its HTTP verb + URL path, per CTD_ACTION_ROUTES.
 * Returns null for anything else (reads, unrecognized routes, or malformed/missing method/url).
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
    // iteration, so every event would otherwise be tested only against CTD_ACTION_ROUTES[0].
    for (let i = 0; i < CTD_ACTION_ROUTES.length; i++) {
        if (d.method === CTD_ACTION_ROUTES[i].method && CTD_ACTION_ROUTES[i].path.test(path)) {
            return CTD_ACTION_ROUTES[i].action;
        }
    }
    return null;
}

/**
 * Classifies an event into an "action:class1[,class2]" CTD combination string, or null if it's
 * not a recognized create/delete action, isn't in CTD_ACTION_SPEC, or its value(s) can't be read.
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

// The feasible-combination universe for each action, enumerated directly
// from the actual generator functions in interfaces.library.js
// (tryTo*WithNonexistent*/tryTo*WithDeleted* pairs), not a cross-product of
// theoretical classes -- MISSING/NULL/WRONG_TYPE/OUT_OF_RANGE classes are
// unreachable now that the fuzzing/variant layer is gone (the classifiers
// above still produce them if given such a value -- no generator does, so
// they stay generic/unused).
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

var CTD_UNIVERSE = (function () {
    const units = [];
    const actions = Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);
    // Indexed directly (not via an intermediate per-iteration const) - Rhino does not give that
    // intermediate binding a fresh value per outer-loop iteration when read by a nested loop,
    // silently rebuilding the whole universe from only the first action's combos.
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
 * Distinct feasible CTD combinations hit (Set - repeats count once), plus any classified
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
    // event in the ensemble as if it were the very first one.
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
 * CTD Parameter Coverage, 0-100: fraction of the fixed 26-unit feasible-combination universe
 * attempted by this ensemble (accepted or rejected). Deterministic, monotonic, 0 for an empty
 * ensemble.
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns CTD Parameter coverage, 0-100.
 */
function ctdParameterCoverageFunction(ensemble) {
    return (ctdParameterCoverageDetails(ensemble).hit.size / CTD_UNIVERSE_SIZE) * 100;
}

/**
 * Reporting breakdown, NOT the ranking score itself - per-action hit/missing combination lists
 * plus outside-universe classifications. Not used by ctdParameterCoverageFunction; call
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
    // as ctdIdentifyAction above: an intermediate const bound to actions[i]/the combos array
    // would keep its first value for the whole loop instead of being re-read per iteration.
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


// ============================================================================
// SECTION C — The Winning G2 Ranking Function
// ============================================================================
// Registered in the research codebase under the CLI-facing name
// `restR50BestMotifSubsetRankingFunction` — kept here unchanged, because that
// exact identifier (not a presentation-friendly rename) is what
// `provengo ensemble --ranking-function=...` must be given to reproduce this
// scoring function. "Best motif subset" refers to the Stage 4.56 finding
// that a third candidate motif ("Motif A", relationship-chain) was present
// in nearly every ensemble regardless of selection pressure and so added no
// real discriminating signal; it is correctly excluded from both this file
// and the winning formula.

function restR50BestMotifSubsetRankingFunction(ensemble) {
    var businessCoverage = businessCoverageLogScore(
        ensemble,
        SNAPSHOT_STATE_FEATURES.concat(["MOTIF_B_PRESENT", "MOTIF_C_PRESENT"])
    );
    var ctdCoverage = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * businessCoverage + 0.5 * ctdCoverage);
}

// Presentation-only alias, for readability in talks/slides. Delegates to the
// exact CLI-registered function above — identical return value, nothing
// recomputed differently.
function G2RankingFunction(ensemble) {
    return restR50BestMotifSubsetRankingFunction(ensemble);
}
