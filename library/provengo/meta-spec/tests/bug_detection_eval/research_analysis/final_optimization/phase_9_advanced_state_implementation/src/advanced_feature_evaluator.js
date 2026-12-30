// Phase 9: JS implementation of the 5 candidate State Features Phase 7 prioritized and Phase 8
// confirmed reachable on existing Traces:
//   - DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD
//   - USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS
//   - HOLD_CREATED_WHILE_BOOK_ON_LOAN
//   - HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED  (its reverse-order sibling)
//   - ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT
//
// Predicate semantics are taken VERBATIM from Phase 8's validated reachability scanner
// (research_analysis/final_optimization/phase_8_reachability_triage/scripts/reachability_scan.py,
// function evaluate_trace) -- NOT re-derived from the feature identifiers. This file is a faithful
// JS port of that already-validated (hand-traced, see phase_8 TRACE_EVIDENCE.md) Python logic, so
// that it can run inside the vm-sandboxed selection pipeline (subset_select_7.js's pattern) used by
// every real-replay experiment this session. Ported, not reimplemented from scratch: every branch
// below has a 1:1 counterpart in reachability_scan.py's evaluate_trace.
//
// Same success/rejection gate as the existing seven_feature_evaluator.js and reachability_scan.py:
// a REST event only causes a state transition when its OWN expectedResponseCodes declare success
// (entirely 2xx). A rejected request is a deliberate negative test and must never be treated as a
// real relationship change -- this is the exact bug class the original discovery simulator had and
// that seven_feature_evaluator.js's header documents fixing.
"use strict";

const ADVANCED_FEATURES = [
    "DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD",
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS",
    "HOLD_CREATED_WHILE_BOOK_ON_LOAN",
    "HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED",
    "ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT",
];

// Reported alongside for cross-checking only -- NOT one of the 5 features this phase implements,
// kept only so validate_against_phase8.js can report the LOOSE/STRICT gap Phase 7/8 flagged as an
// open design question (resolved in favor of STRICT for implementation, per the brief).
const LOOSE_FOR_REFERENCE_ONLY = "ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_LOOSE";

function restEvents(trace) {
    return trace.filter((e) => e && e.data && e.data.lib === "REST");
}

function pathOf(url) {
    try {
        return "/" + url.split("://")[1].split("/").slice(1).join("/").split("?")[0];
    } catch (e) {
        return null;
    }
}

function expectsSuccess(data) {
    const codes = data.expectedResponseCodes;
    if (!Array.isArray(codes) || codes.length === 0) return false;
    return codes.every((c) => typeof c === "number" && c >= 200 && c < 300);
}

/**
 * Evaluates ONE trace for the 5 advanced features (+ LOOSE reference). Returns {feature: bool}.
 * Mirrors reachability_scan.py's evaluate_trace exactly, field for field.
 */
function evaluateTrace(trace) {
    const rest = restEvents(trace);
    const activeLoans = new Map(); // userId -> bookId
    const activeHolds = []; // {id, userId, bookId}
    const everReturnedPairs = new Set(); // "userId:bookId"
    const pendingHoldWhileFree = new Map(); // "userId:bookId" -> bool (hold created while book was free)

    const lastRejectedBothBlocked = new Map(); // "book:id" | "user:id" -> true
    const strictOk = new Map(); // same keys -> true (saw an intervening one-blocker rejection)

    const hit = {};
    for (const f of ADVANCED_FEATURES) hit[f] = false;
    hit[LOOSE_FOR_REFERENCE_ONLY] = false;

    function holdsForBook(b) {
        return activeHolds.filter((h) => h.bookId === b);
    }
    function holdsForUser(u) {
        return activeHolds.filter((h) => h.userId === u);
    }
    function hasLoanForBook(b) {
        return [...activeLoans.values()].includes(b);
    }
    function hasLoanForUser(u) {
        return activeLoans.has(u);
    }
    function hasHoldForBook(b) {
        return holdsForBook(b).length > 0;
    }
    function hasHoldForUser(u) {
        return holdsForUser(u).length > 0;
    }

    for (const ev of rest) {
        const d = ev.data;
        const p = d.parameters || {};
        const path_ = pathOf(d.url);
        if (!path_) continue;
        const method = d.method;
        const succeeds = expectsSuccess(d);

        if (method === "DELETE" && path_.startsWith("/books/")) {
            const bid = p.id;
            if (bid === undefined || bid === null) continue;
            const key = "book:" + bid;
            const bothBlockedNow = hasLoanForBook(bid) && hasHoldForBook(bid);
            const oneBlockedNow = hasLoanForBook(bid) !== hasHoldForBook(bid);
            if (!succeeds) {
                if (bothBlockedNow) {
                    hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD = true;
                    lastRejectedBothBlocked.set(key, true);
                } else if (oneBlockedNow && lastRejectedBothBlocked.get(key)) {
                    strictOk.set(key, true);
                }
            } else {
                if (lastRejectedBothBlocked.get(key) && !hasLoanForBook(bid) && !hasHoldForBook(bid)) {
                    hit[LOOSE_FOR_REFERENCE_ONLY] = true;
                    if (strictOk.get(key)) {
                        hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT = true;
                    }
                }
            }
            continue;
        }
        if (method === "DELETE" && path_.startsWith("/users/")) {
            const uid = p.id;
            if (uid === undefined || uid === null) continue;
            const key = "user:" + uid;
            const bothBlockedNow = hasLoanForUser(uid) && hasHoldForUser(uid);
            const oneBlockedNow = hasLoanForUser(uid) !== hasHoldForUser(uid);
            if (!succeeds) {
                if (bothBlockedNow) {
                    hit.DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD = true;
                    lastRejectedBothBlocked.set(key, true);
                } else if (oneBlockedNow && lastRejectedBothBlocked.get(key)) {
                    strictOk.set(key, true);
                }
            } else {
                if (lastRejectedBothBlocked.get(key) && !hasLoanForUser(uid) && !hasHoldForUser(uid)) {
                    hit[LOOSE_FOR_REFERENCE_ONLY] = true;
                    if (strictOk.get(key)) {
                        hit.ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT = true;
                    }
                }
            }
            continue;
        }
        if (method === "DELETE" && path_.startsWith("/loans/")) {
            if (!succeeds) continue;
            const userId = p.userId, bookId = p.bookId;
            if (activeLoans.get(userId) === bookId) {
                activeLoans.delete(userId);
                everReturnedPairs.add(userId + ":" + bookId);
            }
            continue;
        }
        if (method === "DELETE" && path_.startsWith("/holds/")) {
            if (!succeeds) continue;
            const hid = p.id;
            const idx = activeHolds.findIndex((h) => h.id === hid);
            if (idx >= 0) activeHolds.splice(idx, 1);
            continue;
        }
        if (method === "POST" && path_ === "/loans") {
            const userId = p.userId, bookId = p.bookId;
            if (!succeeds) continue;
            if (userId === undefined || userId === null || bookId === undefined || bookId === null) continue;
            // resolve pending "hold created while book was free" markers for this book
            for (const [k, flag] of pendingHoldWhileFree.entries()) {
                const [hu, hb] = k.split(":").map(Number);
                if (hb === bookId && hu !== userId && flag) {
                    hit.HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED = true;
                    pendingHoldWhileFree.set(k, false); // count once per hold instance
                }
            }
            activeLoans.set(userId, bookId);
            continue;
        }
        if (method === "POST" && path_ === "/holds") {
            if (!succeeds) continue;
            const userId = p.userId, bookId = p.bookId, hid = p.id;
            if (userId === undefined || userId === null || bookId === undefined || bookId === null) continue;
            const wasLoaned = hasLoanForBook(bookId);
            let loanerId = null;
            for (const [u, b] of activeLoans.entries()) if (b === bookId) { loanerId = u; break; }
            if (wasLoaned && loanerId !== userId) {
                hit.HOLD_CREATED_WHILE_BOOK_ON_LOAN = true;
            }
            if (!wasLoaned) {
                pendingHoldWhileFree.set(userId + ":" + bookId, true);
            }
            activeHolds.push({ id: hid, userId, bookId });
            if (holdsForUser(userId).length >= 1) {
                const distinctBooks = new Set(holdsForUser(userId).map((h) => h.bookId));
                if (distinctBooks.size >= 2) {
                    hit.USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS = true;
                }
            }
            continue;
        }
    }

    return hit;
}

function evaluateEnsemble(ensemble) {
    const perTrace = ensemble.map((trace, i) => ({ traceIndex: i, hit: evaluateTrace(trace) }));
    const ensembleUnion = ADVANCED_FEATURES.concat([LOOSE_FOR_REFERENCE_ONLY]).reduce((acc, f) => {
        acc[f] = perTrace.some((t) => t.hit[f]);
        return acc;
    }, {});
    return { perTrace, ensembleUnion };
}

module.exports = {
    ADVANCED_FEATURES,
    LOOSE_FOR_REFERENCE_ONLY,
    expectsSuccess,
    pathOf,
    evaluateTrace,
    evaluateEnsemble,
};
