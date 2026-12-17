
// ============================================================
// Stage 4.56 EXPERIMENTAL extension -- appended ONLY to the experimental project's own copy of
// ensemble-code.js (which already carries Stage 4.55's rest_r50_extension.js verbatim below the
// official R50 Log). The official file at library/provengo/meta-spec/ensemble-code.js is never
// modified. ES5-only throughout (no Object.assign, no let/const/arrow functions, no Set/Map,
// no Array.from) -- Stage 4.55 found that Object.assign made the real CLI's Rhino engine hang
// for 18+ minutes on a 117-event trace; this file avoids every construct implicated in that.
//
// JS ports of Stage 4.51's motif present() predicates (motifs/motif_a_relationship_chain.py,
// motif_b_deferred_effect.py, motif_c_reuse_after_release.py -- read, not modified), each
// validated at 100% parity against the Python originals on the full 58-trace Stage 4.55
// population before being wired into any ranking function.
// ============================================================

// ---- shared REST interval helpers (ES5, no cloning) ---------------------------------------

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

/** All Hold intervals: {userId, bookId, startIdx, endIdx (-1 if never closed)}. */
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

function motifIntervalsOverlap(a, b, endDefault) {
    var aEnd = a.endIdx === -1 ? endDefault : a.endIdx;
    var bEnd = b.endIdx === -1 ? endDefault : b.endIdx;
    return a.startIdx < bEnd && b.startIdx < aEnd;
}

// ---- Motif A: MULTI_ENTITY_RELATIONSHIP_CHAIN ---------------------------------------------

function motifAPresent(trace) {
    var holds = motifHoldIntervals(trace);
    var loans = motifLoanIntervals(trace);

    // undirected bipartite User-Book adjacency, from EVERY create seen (deletes don't erase
    // the relationship graph's shape -- matches the Python original exactly).
    var adj = {}; // "User:x" / "Book:y" -> {neighborKey: true}
    function addEdge(u, b) {
        var uk = "User:" + u, bk = "Book:" + b;
        if (!adj[uk]) adj[uk] = {};
        if (!adj[bk]) adj[bk] = {};
        adj[uk][bk] = true;
        adj[bk][uk] = true;
    }
    var i;
    for (i = 0; i < holds.length; i++) addEdge(holds[i].userId, holds[i].bookId);
    for (i = 0; i < loans.length; i++) addEdge(loans[i].userId, loans[i].bookId);

    // graph diameter via BFS from every node (small graphs only -- same as Python original).
    var chainDepth = 0;
    var nodes = [];
    for (var k in adj) nodes.push(k);
    for (i = 0; i < nodes.length; i++) {
        var start = nodes[i];
        var dist = {};
        dist[start] = 0;
        var queue = [start];
        var qi = 0;
        while (qi < queue.length) {
            var cur = queue[qi]; qi++;
            var neighbors = adj[cur];
            for (var nb in neighbors) {
                if (dist[nb] === undefined) {
                    dist[nb] = dist[cur] + 1;
                    queue.push(nb);
                }
            }
        }
        for (var dk in dist) {
            if (dist[dk] > chainDepth) chainDepth = dist[dk];
        }
    }
    if (chainDepth >= 3) return true;

    // crossed_relationship_pairs: u1 loans b1 & holds b2 (b2!=b1), different u2 loans b2 & holds b1.
    var loansByUser = {}, holdsByUser = {};
    for (i = 0; i < loans.length; i++) {
        var lu = loans[i].userId;
        if (!loansByUser[lu]) loansByUser[lu] = {};
        loansByUser[lu][loans[i].bookId] = true;
    }
    for (i = 0; i < holds.length; i++) {
        var hu = holds[i].userId;
        if (!holdsByUser[hu]) holdsByUser[hu] = {};
        holdsByUser[hu][holds[i].bookId] = true;
    }
    for (var u1 in loansByUser) {
        for (var b1 in loansByUser[u1]) {
            var u1HoldSet = holdsByUser[u1] || {};
            for (var b2 in u1HoldSet) {
                if (b2 === b1) continue;
                for (var u2 in loansByUser) {
                    if (u2 === u1) continue;
                    if (!loansByUser[u2][b2]) continue;
                    var u2HoldSet = holdsByUser[u2] || {};
                    if (u2HoldSet[b1]) return true;
                }
            }
        }
    }
    return false;
}

// ---- Motif B: DEFERRED_EFFECT_ON_LAST_RELEASE ----------------------------------------------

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

// ---- Motif C: REUSE_AFTER_RELEASE -----------------------------------------------------------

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
    "MOTIF_A_PRESENT": motifAPresent,
    "MOTIF_B_PRESENT": motifBPresent,
    "MOTIF_C_PRESENT": motifCPresent
};

function traceHasMotif(trace, motifName) {
    var fn = MOTIF_DETECTORS[motifName];
    if (!fn) return false;
    return fn(trace);
}
