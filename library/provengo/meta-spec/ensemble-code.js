// @provengo summon ctrl

// ============================================================
// Ranking Implementations
// ============================================================
// G2 (Section 5 onward) is the sole active ranking implementation and the default Provengo entry
// point (`rankingFunction`, below `restR50BestMotifSubsetRankingFunction`). The superseded R50 Log
// ranking function (State Coverage + CTD, native-marker-only) was removed from this file -- see
// MERGE_RECONCILIATION_REPORT.md / the Stage 4.60-4.61 session notes for what it was and why.
// Its historical results and the scripts that produced them remain archived, unmodified, under
// tests/advisor_ranking_comparison, tests/ranking_function_screening, tests/bug_detection_eval,
// tests/ranking_eval_*, and tests/discrepancy_investigation -- those scripts call the removed
// functions directly via their own vm-loaded sandbox and will no longer execute against this file;
// they are kept as a historical record only, not as live/maintained code.

// ============================================================
// Section 1: Snapshot-State Feature List (G2's Business Coverage states)
// ============================================================
// Native Ctrl marker lookup - lib_stories.js (markStateFeatureOnce -> Ctrl.doMark) is the single
// source of truth for when each state is reached; this file only reads the marker back out of
// the trace.

const STATE_FEATURES = [
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS"
];

/** Whether a trace carries the native Ctrl marker for the given feature name. */
function traceHasStateFeature(trace, feature) {
    for (var j = 0; j < trace.length; j++) {
        var event = trace[j];
        if (event && event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" && event.data.value === feature) {
            return true;
        }
    }
    return false;
}

// ============================================================
// Section 2: CTD Parameter Coverage — 26 units
// ============================================================
// Measures combinations of parameter equivalence classes submitted to create/delete actions,
// rather than raw values, outcomes, or persistent state. Symmetry reduction treats user/book ids
// by class rather than numeric identity, so renaming an id does not create a new combination.
//
// Parameters are classified by type: string parameters (title/name) via classifyCtdStringValue,
// id parameters (userId/bookId/id) via classifyCtdIdValue. Id classification distinguishes VALID
// (a reference to an existing entity) from VALID_NONEXISTENT (a well-formed reference to an
// entity that was never created).
//
// Classification reads the submitted request body/URL directly rather than the SUT's response,
// since a single response code cannot reveal whether multiple fields were simultaneously invalid.
//
// CTD_FEASIBLE_COMBINATIONS_BY_ACTION enumerates, per action, the combinations its test
// generators can actually produce, rather than the full cross-product of classes - not every
// combination is reachable.

// Numbers below this threshold are treated as real ids; at or above it, as ids known not to
// exist (VALID_NONEXISTENT).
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

// Adapted to single-event-actions (see interfaces.library.js): action identity comes from HTTP
// verb + URL path (data.model no longer exists), and every action's logical ids live in
// data.parameters uniformly - title/name are the one exception, carried only in data.body.
//
// DELETED is new: a deleted entity's id is numerically identical to a currently-valid one (same
// small logical id), so it cannot be told apart from VALID by value alone. The only signal is the
// rejecting story's own data.parameters.description text ("... no longer exists" vs "... does not
// exist") - written by the specific interface function called (tryTo*WithDeleted* vs
// tryTo*WithNonexistent*) at construction time, not derived from the SUT's actual response. This
// keeps classification an event-local, single-event decision (no cross-trace history needed) and
// keeps classifying the submitted request's intent, not its outcome - same as every other class.

// Library-specific: maps (HTTP verb, URL path shape) to an action name. No data.model to read
// anymore, so this replaces the old model.name-prefix lookup entirely.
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

// Per-action factor spec: where to read each field's submitted value from, which generic
// classifier applies, and (for id fields) the description pattern that means "this field
// specifically refers to a deleted entity" - library-specific, since the wording is this
// project's own. deleteLoan is "joint": its (userId, bookId) stand for one loan relationship, not
// two independently-classifiable fields - confirmed from tryToDeleteNonexistingLoanAndExpectError/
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

// The feasible-combination universe for each action, enumerated directly from the actual
// generator functions in interfaces.library.js (tryTo*WithNonexistent*/tryTo*WithDeleted* pairs),
// not a cross-product of theoretical classes - MISSING/NULL/WRONG_TYPE/OUT_OF_RANGE classes are
// unreachable now that the fuzzing/variant layer is gone (classifyCtdIdValue/classifyCtdStringValue
// still produce them if given such a value - no generator does, so they stay generic/unused).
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

// ============================================================
// Section 3: Ranking Entry Point
// ============================================================

/**
 * Ranking entry point (Provengo's implicit default when no --ranking-function is given).
 * Delegates to G2 (Section 6 below) -- the sole ranking implementation in this file. See this
 * file's header comment and Section 6 for the supporting evidence.
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} Combined G2 coverage, 0-100.
 */
function rankingFunction(ensemble) {
    return restR50BestMotifSubsetRankingFunction(ensemble);
}

// ============================================================
// Section 4: REST-Based Snapshot State Reconstruction (States 4, 5, 9)
// ============================================================
// JS port of Stage 4.51's official_states_detector.py (read, not modified), validated at 100%
// TP/FP/FN/TN parity against native Ctrl markers on the 50-trace Arm A natural corpus -- see
// research/stage4_55_coverage_guided_ensemble_selection/data/rest_state_parity_validation.json.
// Reuses the same STATE_FEATURES names declared in Section 1 -- these are the same three
// business-rule states, just observed a different way: directly from the REST events in a
// trace, by reconstructing hold/loan open/close lifecycles, rather than from a native Ctrl
// marker. This exists so that hand-built or REST-only traces, which never carry a native marker
// event, are not scored zero on State Coverage purely because of how they were produced -- and
// is what G2 (Section 6) uses, so that all five of its signals (3 states + 2 motifs below) are
// measured the same way.
//
// Each detector does ONE single forward pass over the trace, checking its condition immediately
// after every successful Hold/Loan mutation -- mirroring a generator's yield-right-after-a-
// mutation semantics WITHOUT ever materializing a timeline of cloned snapshots. An earlier
// version that cloned a snapshot object per qualifying event (via Object.assign) was found to
// make the real Provengo CLI (Rhino JS engine) hang indefinitely on a 117-event trace (killed
// after 18+ minutes, versus ~6.5 minutes for the pre-clone version on the same input) -- this
// inline-check form avoids per-event object cloning entirely and must be preserved as-is.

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

/**
 * Whether a single trace reaches the given STATE_FEATURES state via the REST-reconstructed
 * observer. Used by G2 (Section 6) -- the Section 1 traceHasStateFeature (native-marker-only) is
 * untouched and still backs the superseded combinedCoverageFunctionV3 (R50 Log).
 */
function traceHasStateFeatureREST(trace, feature) {
    var detector = REST_STATE_DETECTORS[feature];
    if (!detector) return false;
    return detector(trace);
}

// ============================================================
// Section 5: Temporal State Detection -- Motif B and Motif C
// ============================================================
// JS ports of Stage 4.51's motif present() predicates (motifs/motif_b_deferred_effect.py,
// motif_c_reuse_after_release.py -- read, not modified), each validated at 100% parity against
// the Python originals on a 58-trace mixed population before being wired into any ranking
// function. Unlike the Snapshot States in Section 5, these cannot be decided from any single
// point in the trace -- they are statements about the *order* in which holds and loans on a
// book, or on a (user, book) pair, open and close. A third candidate motif ("Motif A",
// relationship-chain) was evaluated in research but found to be present in nearly every ensemble
// regardless of selection pressure (Stage 4.56 Part 10 analysis) -- i.e. saturated and
// non-discriminating on this population -- and is deliberately NOT implemented here; G2 uses
// only Motif B and Motif C (the "best motif subset", Stage 4.57 Arm G2).
//
// ES5-only throughout (no Object.assign, no let/const/arrow functions, no Set/Map, no
// Array.from) -- Section 5 above found that Object.assign made the real CLI's Rhino engine hang
// for 18+ minutes on a 117-event trace; this code avoids every construct implicated in that.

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

// Motif B -- DEFERRED_EFFECT_ON_LAST_RELEASE: a book is blocked by 2+ concurrent holds/loans at
// once (a "multi-blocked window"); while blocked, some successful request referencing that book
// is captured (gated by motifExpectsSuccess, so a rejected probe does not count); later, every
// blocking relationship on that book is released (motifOpenCountAt(...) === 0 at the final
// release); and finally, a request referencing the book is observed strictly after that last
// release. All four conditions must hold on the same book for the motif to be present on a
// trace. userId/bookId flow through unchanged (numeric or string) via String() coercion
// throughout, so either representation is handled.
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
// independently and either is sufficient.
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
// Section 6: G2 -- Final Combined Ranking Function (current production default)
// ============================================================
//
// Current production configuration ("G2"):
//
// Business Coverage (3 Snapshot States + Motif B + Motif C, equally weighted): 50%
// CTD Parameter Coverage:                                                     50%
//
// Snapshot States: 4, 5, 9 (REST-reconstructed, Section 5)
// Temporal States: Motif B, Motif C (REST-reconstructed, Section 5)
// Equal signal weighting: 1/5 each
// Signal aggregation: Logarithmic (same log(1+count)/log(1+|E|) damping as R50 Log)
// CTD universe: 26 feasible combinations (Section 2, unchanged)
//
// This is the active ranking function for
// `provengo ensemble --ranking-function=restR50BestMotifSubsetRankingFunction`, and is also what
// the default `rankingFunction()` entry point above now calls.
//
// Evidence (Stage 4.57 ablation, "armG2_mixed_bestmotifs_repl", 12 real-SUT-validated
// ensembles): mean 13.25/14 known faults detected, median 13/14, stdev ~0.72, basic faults
// B1-B6 detected in 12/12 ensembles. Beat REST-R50 alone (no motifs: mean 10.08/14) and either
// motif alone (Motif B alone: mean 13.00/14; Motif C alone: mean 11.67/14). A further attempt to
// upweight Motif C's contribution (Stage 4.58) was started but left incomplete (partial
// validation only, no comparison summary) and is therefore NOT implemented here -- this section
// is the last fully completed, real-SUT-validated configuration.
// ============================================================

/**
 * Averages the per-signal log-damped trace-frequency g_i(E) equally across however many signals
 * are passed in. G2 below calls this with exactly 5 signals: the 3 Snapshot States (Section 5)
 * plus Motif B and Motif C (Section 5).
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @param {string[]} signals Signal names, each either a STATE_FEATURES entry or "MOTIF_B_PRESENT"/"MOTIF_C_PRESENT".
 * @returns {number} Business Coverage in [0,1].
 */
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

/**
 * G2 -- the current production-default Ranking Function. "Best motif subset" refers to the
 * Stage 4.56 finding that a third candidate motif (relationship-chain) added no real
 * discriminating signal and is correctly excluded.
 * Use with: provengo ensemble --ranking-function=restR50BestMotifSubsetRankingFunction
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} Combined G2 coverage, 0-100.
 */
function restR50BestMotifSubsetRankingFunction(ensemble) {
    var businessCoverage = stateMotifLogScore(ensemble, STATE_FEATURES.concat(["MOTIF_B_PRESENT", "MOTIF_C_PRESENT"]));
    var ctdCoverage = ctdParameterCoverageFunction(ensemble) / 100;
    return 100 * (0.5 * businessCoverage + 0.5 * ctdCoverage);
}
