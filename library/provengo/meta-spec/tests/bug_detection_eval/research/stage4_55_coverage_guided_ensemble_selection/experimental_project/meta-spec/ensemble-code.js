// @provengo summon ctrl

/**
 * Events "of interest" that a selected suite should cover. Every event of this model is named
 * after its HTTP verb, so goals are expressed over the trace description in
 * data.parameters.description (see interfaces.library.js).
 */
function described(pattern) {
    return bp.EventSet("Goal " + pattern, function (e) {
        var parameters = e.data && e.data.parameters;
        return !!(parameters && parameters.description && pattern.test(String(parameters.description)));
    });
}

const GOALS = [
    described(/^Create: Loan/),
    described(/^Delete: Loan/),
    described(/^Create: Hold/),
    described(/^Delete: Hold/),
    described(/^Verify: create Loan .* is rejected because the book is on loan/),
    described(/^Verify: delete (User|Book) .* is rejected because the (reader|book) (has|is)/),
    described(/^Verify: (delete|read) .* no longer exists/),
    described(/^Verify: Book \d+ exists/)
];


/**
 * Counts how many goals are met by the passed test suite.
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @param {EventSet[]} goals Goals to be covered by the test suite.
 * @returns How many goals were met by the test suite.
 */
function countMetGoals(ensemble, goals) {
    let metGoals = 0;
    goalLoop: for (let goal of goals) {
        for ( let test of ensemble ) {
            for (let event of test) {
                if ( goal.contains(event) ) {
                    metGoals++;
                    continue goalLoop;
                }
            }
        }
    }
    return metGoals;
}

// ============================================================
// Final Ranking Implementation — R50 Log (winning research configuration)
// ============================================================
// Organized into exactly four sections, in order:
//   1. Three Active State Features
//   2. CTD Parameter Coverage — 26 units
//   3. State Logarithmic Aggregation
//   4. Final Combined R50 Log Ranking Function
// Backward-compatible aliases for superseded names are appended after section 4 - compatibility
// shims only, not a competing ranking implementation.

// ============================================================
// Section 1: Three Active State Features
// ============================================================
// State Coverage is measured over exactly three hand-picked business-rule states - 4, 5 and 9 -
// equally weighted (see Sections 3-4). All three are native Provengo marker events
// (markStateFeatureOnce(...) -> Ctrl.doMark(...) in lib_stories.js) - the model itself is the
// single source of truth for when each state is reached; this file only reads the marker back
// out of the sampled trace. State 9 (USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS) was added
// to the model as a new marker (markUserWithMultipleActiveHoldsDifferentBooks bthread) under the
// same business condition already validated by an earlier REST-observed port: a user's active
// holds span >=2 distinct books. Any trace generated before that model change has no State 9
// marker at all and will correctly score 0 for it - expected, not a bug.

const STATE_FEATURES = [
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",                    
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",                
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS"     
];

/**
 * Whether a single trace reaches the given STATE_FEATURES state - pure native Ctrl marker
 * lookup. The model (lib_stories.js) is the single source of truth for all three states; this
 * file only reads the marker event back out of the trace.
 *
 * @param {Event[]} trace
 * @param {string} feature One of STATE_FEATURES.
 * @returns {boolean}
 */
function traceHasStateFeature(trace, feature) {
    for (var j = 0; j < trace.length; j++) {
        var event = trace[j];
        if (event && event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" && event.data.value === feature) {
            return true;
        }
    }
    return false;
}

// Counts how many distinct STATE_FEATURES were observed anywhere in the ensemble. Kept under its
// original name for backward compatibility - existing tests/research scripts call this function
// and read STATE_FEATURES directly by these exact identifiers.
function distinctStateFeaturesHit(ensemble) {
    let hit = new Set();
    for (let i = 0; i < STATE_FEATURES.length; i++) {
        var feature = STATE_FEATURES[i];
        for (let test of ensemble) {
            if (traceHasStateFeature(test, feature)) { hit.add(feature); break; }
        }
    }
    return hit.size;
}

/**
 * Counts how many distinct traces contain each State Feature. Each State counts at most once per
 * trace, regardless of how many times its marker/condition fires within that trace.
 *
 * @param {Event[][]} ensemble Test suite to be measured.
 * @returns {Object<string,number>} feature name -> number of traces reaching it (0..ensemble.length).
 */
function stateFeatureTraceCounts(ensemble) {
    const counts = {};
    for (let i = 0; i < STATE_FEATURES.length; i++) {
        counts[STATE_FEATURES[i]] = 0;
    }
    for (let i = 0; i < ensemble.length; i++) {
        var trace = ensemble[i];
        for (let j = 0; j < STATE_FEATURES.length; j++) {
            var feature = STATE_FEATURES[j];
            if (traceHasStateFeature(trace, feature)) counts[feature] += 1;
        }
    }
    return counts;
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
// Section 3: State Logarithmic Aggregation
// ============================================================

/**
 * R50 Log State Coverage, normalized to [0,1]: per-feature trace-count credit, damped
 * logarithmically by the ensemble's own trace count, averaged equally over the 3 active features.
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} State Coverage in [0,1].
 */
function stateCoverageLogScore(ensemble) {
    if (!ensemble || ensemble.length === 0) return 0;
    const counts = stateFeatureTraceCounts(ensemble);
    const denominator = Math.log(1 + ensemble.length);
    if (denominator === 0) return 0;

    let total = 0;
    for (let i = 0; i < STATE_FEATURES.length; i++) {
        const count = counts[STATE_FEATURES[i]] || 0;
        total += Math.log(1 + count) / denominator;
    }
    return total / STATE_FEATURES.length;
}

/**
 * State Coverage as a percentage (0-100).
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} State Coverage, 0-100.
 */
function stateCoverageFunction(ensemble) {
    return stateCoverageLogScore(ensemble) * 100;
}

// ============================================================
// Section 4: Final Combined R50 Log Ranking Function
// ============================================================
//
// Winning research configuration:
//
// State Coverage:          50%
// CTD Parameter Coverage:  50%
//
// Active States: 4, 5, 9
// Equal State weighting: 1/3 each
// State aggregation: Logarithmic
// CTD universe: 26 feasible combinations
//
// This is the active ranking function for `provengo ensemble --ranking-function=combinedCoverageFunctionV3`
// (and the default `rankingFunction` entry point below).
// ============================================================

var R50_LOG_WEIGHTS = {
    state: 0.50,
    parameter: 0.50
};

/**
 * Validates the R50 Log weights.
 */
function validateR50LogWeights(weights) {
    if (!weights || typeof weights !== "object") {
        throw new Error("R50 Log: weights must be an object");
    }
    const state = weights.state;
    const parameter = weights.parameter;
    if (typeof state !== "number" || isNaN(state) || state < 0 || state > 1) {
        throw new Error("R50 Log: state weight must be a number in [0,1]");
    }
    if (typeof parameter !== "number" || isNaN(parameter) || parameter < 0 || parameter > 1) {
        throw new Error("R50 Log: CTD weight must be a number in [0,1]");
    }
    if (Math.abs(state + parameter - 1) > 1e-9) {
        throw new Error("R50 Log: weights must sum to 1");
    }
}

/**
 * Returns State, CTD, and combined scores separately.
 * State and CTD are normalized to [0,1]. Combined score is normalized to [0,100].
 *
 * @param {Event[][]} ensemble Test suite to be measured.
 * @param {{state:number, parameter:number}} [weights] Defaults to R50_LOG_WEIGHTS.
 * @returns {{state:number, parameter:number, combined:number}}
 */
function r50LogCoverageBreakdown(ensemble, weights) {
    weights = weights || R50_LOG_WEIGHTS;
    validateR50LogWeights(weights);

    const state = stateCoverageLogScore(ensemble);
    const parameter = ctdParameterCoverageFunction(ensemble) / 100;

    return {
        state: state,
        parameter: parameter,
        combined: 100 * (weights.state * state + weights.parameter * parameter)
    };
}

/**
 * Winning R50 Log Ranking Function.
 * Use with: provengo ensemble --ranking-function=combinedCoverageFunctionV3
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} Combined R50 Log coverage, 0-100.
 */
function combinedCoverageFunctionV3(ensemble) {
    return r50LogCoverageBreakdown(ensemble, R50_LOG_WEIGHTS).combined;
}

/**
 * Backward-compatible ranking entry point (Provengo's implicit default when no
 * --ranking-function is given).
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} Combined R50 Log coverage, 0-100.
 */
function rankingFunction(ensemble) {
    return combinedCoverageFunctionV3(ensemble);
}

// ============================================================
// Backward-compatible aliases (compatibility shims only - NOT a competing ranking
// implementation; both simply delegate to the R50 Log logic above under superseded names that
// existing tests/research scripts still call directly).
// ============================================================

// Existing callers read this name directly; it now points at the R50 Log weights rather than the
// superseded linear weights.
var COVERAGE_WEIGHTS_V3 = R50_LOG_WEIGHTS;

// Existing callers call this name directly; it now returns the R50 Log breakdown rather than the
// superseded linear/5-feature breakdown.
function coverageBreakdownV3(ensemble, weights) {
    return r50LogCoverageBreakdown(ensemble, weights);
}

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
