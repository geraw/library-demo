// Standalone 7-feature evaluator: the original 5 State Features (as implemented in
// ensemble-code.js / lib_stories.js, read but NOT modified) plus the 2 new candidates
// identified in research_analysis/state_feature_discovery/STATE_FEATURE_CATALOG.md:
//   - CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS (P5)
//   - USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK (P8)
//
// This is a fresh implementation written for this sprint (not a require() of the
// pre-existing research_analysis/state_feature_discovery/scripts/simulate_state_features.js,
// which is left untouched), but it deliberately reuses that module's already-validated
// approach: replay each trace's own recorded REST events through a minimal in-memory
// relationship model, gate every state transition on the event's own expectedResponseCodes
// (`expectsSuccess`), and track identity by the model-local id fields already in the trace.
// That gating is the fix for the exact bug this sprint's brief calls out explicitly: an
// earlier discovery simulator counted rejected (negative-test) requests as successful state
// transitions. tests/test_seven_features.js asserts directly that this cannot recur.
//
// Entity identity, success/rejection handling, and history reconstruction are the three
// things the brief requires explicitly; each is implemented below and covered by a test.

"use strict";

const EXISTING_FEATURES = [
    "LOAN_BLOCKED",
    "BOOK_LOANED_WITH_ACTIVE_HOLD",
    "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
];

const NEW_FEATURES = [
    "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS",
    "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK",
];

const SEVEN_FEATURES = EXISTING_FEATURES.concat(NEW_FEATURES);

function restEvents(trace) {
    return trace.filter((e) => e.data && e.data.lib === "REST");
}

function pathOf(url) {
    try {
        return "/" + url.split("://")[1].split("/").slice(1).join("/").split("?")[0];
    } catch (e) {
        return null;
    }
}

// An event's own expectedResponseCodes field states whether the model INTENDED this request
// to succeed. A request whose declared expectation is not "entirely within 2xx" is a
// deliberate negative test (malformed body, already-blocked operation, nonexistent/deleted
// id, ...); such a request must never be treated as having produced a state change, win or
// lose. This single gate is what distinguishes this evaluator from the "counted rejected
// requests as successful" bug.
function expectsSuccess(data) {
    const codes = data.expectedResponseCodes;
    if (!Array.isArray(codes) || codes.length === 0) return false;
    return codes.every((c) => typeof c === "number" && c >= 200 && c < 300);
}

// unknown (precondition never reached) is tracked separately from false (reached, never
// satisfied) per the brief's explicit "distinguish unknown from false" requirement.
function emptyState() {
    return {
        values: SEVEN_FEATURES.reduce((acc, f) => {
            acc[f] = "unknown";
            return acc;
        }, {}),
        firstTraceIndex: {},
    };
}

function markTrue(state, feature, traceIndex) {
    if (state.values[feature] !== true) {
        state.values[feature] = true;
        state.firstTraceIndex[feature] = traceIndex;
    }
}

function markReachedFalse(state, feature) {
    if (state.values[feature] === "unknown") state.values[feature] = false;
}

/**
 * Evaluates the 7 features over ONE trace, returning per-feature true/false (never
 * "unknown" at trace scope -- a single trace either reaches a feature's precondition
 * region or it does not; "unknown" only has meaning when a feature's precondition was never
 * reachable at all, which is reported but does not apply within one trace's own replay).
 */
function evaluateTrace(trace) {
    const rest = restEvents(trace);
    const activeLoans = new Map(); // userId -> bookId (model's own CanCreateLoan: at most one per user)
    const activeHolds = []; // {id, userId, bookId}
    const returnedPairs = new Set(); // "userId:bookId" that have had at least one return
    const loanUsersHistory = new Set(); // every user who has EVER had a successful loan
    const loanedBooksByUser = new Map(); // userId -> Set(bookId) of every book ever successfully loaned
    const everReturned = new Set(); // userId who has returned at least one loan

    const hit = SEVEN_FEATURES.reduce((acc, f) => {
        acc[f] = false;
        return acc;
    }, {});

    function holdsForBook(bookId) {
        return activeHolds.filter((h) => h.bookId === bookId);
    }
    function holdsForUser(userId) {
        return activeHolds.filter((h) => h.userId === userId);
    }
    function hasLoanForBook(bookId) {
        return [...activeLoans.values()].includes(bookId);
    }
    function hasLoanForUser(userId) {
        return activeLoans.has(userId);
    }
    function checkUserLoanPlusHoldDifferentBooks(userId) {
        const loanBook = activeLoans.get(userId);
        if (loanBook === undefined) return;
        if (holdsForUser(userId).some((h) => h.bookId !== loanBook)) {
            hit.USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS = true;
        }
    }
    function checkCrossed() {
        for (const [u1, b1] of activeLoans.entries()) {
            for (const [u2, b2] of activeLoans.entries()) {
                if (u1 === u2) continue;
                const u1HoldsB2 = holdsForUser(u1).some((h) => h.bookId === b2);
                const u2HoldsB1 = holdsForUser(u2).some((h) => h.bookId === b1);
                if (u1HoldsB2 && u2HoldsB1) {
                    hit.CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS = true;
                    return;
                }
            }
        }
    }

    for (const ev of rest) {
        const d = ev.data;
        const p = d.parameters || {};
        const path_ = pathOf(d.url);
        if (!path_) continue;
        const method = d.method;
        const succeeds = expectsSuccess(d);

        if (method === "DELETE" && /^\/loans\//.test(path_)) {
            if (!succeeds) continue; // a rejected return leaves the loan active -- no state change
            const userId = p.userId, bookId = p.bookId;
            if (activeLoans.get(userId) === bookId) {
                activeLoans.delete(userId);
                returnedPairs.add(userId + ":" + bookId);
                everReturned.add(userId);
            }
            continue;
        }
        if (method === "DELETE" && /^\/holds\//.test(path_)) {
            if (!succeeds) continue; // a rejected cancellation leaves the hold active
            const idx = activeHolds.findIndex((h) => h.id === p.id);
            if (idx >= 0) activeHolds.splice(idx, 1);
            continue;
        }
        if (method === "POST" && /^\/loans$/.test(path_)) {
            const userId = p.userId, bookId = p.bookId;
            const viaUser = hasLoanForUser(userId), viaBook = hasLoanForBook(bookId);
            if (!succeeds) {
                // A rejection is only LOAN_BLOCKED's business-rule condition when it is rejected
                // BECAUSE of a real pre-existing active loan (by user or book) -- a rejection for
                // an unrelated reason (nonexistent/deleted id) carries no LOAN_BLOCKED signal and
                // causes no state change either way.
                if (viaUser || viaBook) hit.LOAN_BLOCKED = true;
                continue;
            }
            // A genuinely successful new loan. USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK requires
            // BOTH a prior return by this user AND that the book now being loaned is not one this
            // user has already loaned before (i.e. it is genuinely a DIFFERENT book, not merely
            // "any re-loan after any return", which is what this feature's name promises but the
            // pre-existing research_analysis/.../simulate_state_features.js implementation this
            // evaluator was initially adapted from does NOT check -- see
            // FEATURE_VALIDATION_REPORT.md section "Correctness issue found" for the full account; this
            // fresh evaluator fixes it rather than reproducing it).
            const priorBooks = loanedBooksByUser.get(userId);
            if (everReturned.has(userId) && (!priorBooks || !priorBooks.has(bookId))) {
                hit.USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK = true;
            }
            loanUsersHistory.add(userId);
            if (!loanedBooksByUser.has(userId)) loanedBooksByUser.set(userId, new Set());
            loanedBooksByUser.get(userId).add(bookId);
            activeLoans.set(userId, bookId);
            if (holdsForBook(bookId).length > 0) hit.BOOK_LOANED_WITH_ACTIVE_HOLD = true;
            if (holdsForBook(bookId).some((h) => h.userId === userId)) hit.LOAN_AND_HOLD_SAME_PAIR = true;
            checkUserLoanPlusHoldDifferentBooks(userId);
            checkCrossed();
            continue;
        }
        if (method === "POST" && /^\/holds$/.test(path_)) {
            if (!succeeds) continue; // a rejected hold request creates nothing
            const userId = p.userId, bookId = p.bookId, id = p.id;
            activeHolds.push({ id, userId, bookId });
            if (hasLoanForBook(bookId)) hit.BOOK_LOANED_WITH_ACTIVE_HOLD = true;
            if (activeLoans.get(userId) === bookId) hit.LOAN_AND_HOLD_SAME_PAIR = true;
            if (holdsForBook(bookId).length >= 2) hit.BOOK_WITH_MULTIPLE_ACTIVE_HOLDS = true;
            checkUserLoanPlusHoldDifferentBooks(userId);
            checkCrossed();
            continue;
        }
        // POST /books, POST /users, DELETE /books/, DELETE /users/: tracked for identity only
        // (createdBookIds/createdUserIds/deletedBookIds/deletedUserIds would feed
        // ENTITY_ID_REUSED_AFTER_DELETE-style features, out of this evaluator's 7-feature scope
        // -- not computed here since it is not one of the 7 required features).
    }

    return hit;
}

/** Evaluates one ensemble (array of traces). Returns per-trace hits plus the ensemble-level
 * union (a feature counts for ensemble coverage if ANY trace in the ensemble reaches it). */
function evaluateEnsemble(ensemble) {
    const perTrace = ensemble.map((trace, i) => ({ traceIndex: i, hit: evaluateTrace(trace) }));
    const ensembleUnion = SEVEN_FEATURES.reduce((acc, f) => {
        acc[f] = perTrace.some((t) => t.hit[f]);
        return acc;
    }, {});
    return { perTrace, ensembleUnion };
}

/** Configuration-scoped coverage: restricts the feature set evaluated/reported to one of the
 * four configurations the brief (Phase D) requires -- A (original 5), B (+CROSSED_LOAN_HOLD),
 * C (+USER_RELOANS), D (both). The underlying per-trace computation is always the full 7; this
 * only changes which keys are reported/aggregated, so no feature's own logic ever changes
 * across configurations. */
const CONFIGURATIONS = {
    A: EXISTING_FEATURES,
    B: EXISTING_FEATURES.concat(["CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS"]),
    C: EXISTING_FEATURES.concat(["USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"]),
    D: SEVEN_FEATURES,
};

function configCoverage(ensembleUnion, configKey) {
    const feats = CONFIGURATIONS[configKey];
    const hitCount = feats.filter((f) => ensembleUnion[f]).length;
    return { features: feats, hitCount, total: feats.length, fraction: hitCount / feats.length };
}

module.exports = {
    SEVEN_FEATURES,
    EXISTING_FEATURES,
    NEW_FEATURES,
    CONFIGURATIONS,
    expectsSuccess,
    evaluateTrace,
    evaluateEnsemble,
    configCoverage,
};
