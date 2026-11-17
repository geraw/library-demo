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
// State Coverage
// ============================================================
// Measures how many distinct, hand-picked "suspicious state features" an ensemble reaches. Each
// feature corresponds to an interesting business-rule state in the SUT. Coverage is a Set of
// distinct features hit, so reaching the same state multiple times does not increase the score.
//
// HOLD_CREATABLE is excluded because it has no restricting condition and cannot discriminate
// between scenarios.
const STATE_FEATURES = [
    "LOAN_BLOCKED",
    "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"
];

// Counts how many distinct STATE_FEATURES markers were observed anywhere in the ensemble.
function distinctStateFeaturesHit(ensemble) {
    let hit = new Set();
    for (let test of ensemble)
        for (let event of test)
            if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" && STATE_FEATURES.indexOf(event.data.value) !== -1)
                hit.add(event.data.value);
    return hit.size;
}

/**
 * State Coverage ranking function: the fraction of STATE_FEATURES reached by this ensemble. A
 * score below 100 reflects the marker not being observed, not necessarily that the underlying
 * state never occurred.
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns State-feature coverage, 0-100.
 */
function rankingFunction(ensemble) {
    return (distinctStateFeaturesHit(ensemble) / STATE_FEATURES.length) * 100;
}

// ============================================================
// CTD Parameter Coverage (combinatorial, symmetry-reduced)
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
 * separately for inspection (same relationship coverageBreakdownV3 has to rankingFunction).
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
// Combined Ranking (active)
// ============================================================
// Combines State Coverage and CTD Parameter Coverage into a single weighted score. This is the
// active ranking function for `provengo ensemble --ranking-function=combinedCoverageFunctionV3`.

var COVERAGE_WEIGHTS_V3 = {
    state: 0.50,
    parameter: 0.50
};

function validateCoverageWeightsV3(weights) {
    if (!weights || typeof weights !== "object") {
        throw new Error("combinedCoverageFunctionV3: weights must be an object");
    }
    const state = weights.state;
    if (typeof state !== "number" || isNaN(state) || state < 0 || state > 1) {
        throw new Error("combinedCoverageFunctionV3: weight 'state' must be a number in [0,1], got " + state);
    }
    const parameter = weights.parameter;
    if (typeof parameter !== "number" || isNaN(parameter) || parameter < 0 || parameter > 1) {
        throw new Error("combinedCoverageFunctionV3: weight 'parameter' must be a number in [0,1], got " + parameter);
    }
    if (Math.abs(state + parameter - 1) > 1e-9) {
        throw new Error("combinedCoverageFunctionV3: weights.state + weights.parameter must sum to 1, got " + (state + parameter));
    }
}

/**
 * @param {Event[][]} ensemble Test suite to be measured.
 * @param {{state:number, parameter:number}} [weights] Defaults to COVERAGE_WEIGHTS_V3.
 * @returns {{state:number, parameter:number, combined:number}} state/parameter in [0,1];
 *   combined in [0,100].
 */
function coverageBreakdownV3(ensemble, weights) {
    weights = weights || COVERAGE_WEIGHTS_V3;
    validateCoverageWeightsV3(weights);

    const state = distinctStateFeaturesHit(ensemble) / STATE_FEATURES.length;
    const parameter = ctdParameterCoverageFunction(ensemble) / 100;

    return {
        state: state,
        parameter: parameter,
        combined: 100 * (weights.state * state + weights.parameter * parameter)
    };
}

/**
 * Ranking-function entry point for
 * `provengo ensemble --ranking-function=combinedCoverageFunctionV3`.
 *
 * @param {Event[][]} ensemble Test suite to be ranked.
 * @returns {number} Combined coverage (V3), 0-100.
 */
function combinedCoverageFunctionV3(ensemble) {
    return coverageBreakdownV3(ensemble, COVERAGE_WEIGHTS_V3).combined;
}

// ============================================================
// Pilot Ranking Functions (screening study, 2026-11)
// ============================================================
// Seven candidate ranking functions chosen by the ranking-function screening pilot and its
// robustness follow-up (see meta-spec/tests/ranking_function_screening/). Each reuses
// distinctStateFeaturesHit/STATE_FEATURES and ctdParameterCoverageDetails/CTD_UNIVERSE_SIZE
// above unmodified - no new State/CTD classification logic. combinedCoverageFunctionV3 above
// remains the default production ranking function; these are additional, independently
// selectable candidates for `provengo ensemble --ranking-function=<name>`.
//
// None of these are claimed to detect more bugs - that evaluation is a separate, later step
// (see the pilot/robustness reports). This section only makes the seven selected candidates
// usable by a real Provengo run.

/**
 * Per-trace state-feature set - same marker-matching rule as distinctStateFeaturesHit, but kept
 * per trace rather than unioned across the ensemble, so pilotObservationRecord can count how many
 * of the ensemble's traces independently reach each feature (at most once per trace, regardless
 * of how many times that trace's marker fires - mirrors markStateFeatureOnce's own per-trace
 * dedup in lib_stories.js).
 *
 * @param {Event[]} trace
 * @returns {Set<string>}
 */
function pilotStateFeaturesHitByTrace(trace) {
    const hit = new Set();
    for (let event of trace)
        if (event.data && event.data.lib === "Ctrl" && event.data.verb === "marker" && STATE_FEATURES.indexOf(event.data.value) !== -1)
            hit.add(event.data.value);
    return hit;
}

/**
 * Builds the {state, ctd, perFeatureTraceCount} observation record the seven pilot ranking
 * functions below are defined over. Reuses ctdParameterCoverageDetails and the per-trace state
 * reconstruction above - no new classification logic.
 *
 * @param {Event[][]} ensemble
 * @returns {{state:number, ctd:number, perFeatureTraceCount:Object<string,number>, size:number}}
 *   state/ctd in [0,1]; perFeatureTraceCount[f] is how many of the ensemble's traces reach
 *   feature f (0..ensemble.length); size is the ensemble's trace count.
 */
function pilotObservationRecord(ensemble) {
    const stateUnion = new Set();
    const perFeatureTraceCount = {};
    // Per-trace processing is factored into its own function, called once per trace, rather
    // than using an intermediate `const traceFeatures = ...` read by a nested forEach - same
    // Rhino per-iteration-binding issue as ctdParameterCoverageDetails above: left as a loop-body
    // local, it silently reprocesses only the first trace's feature set on every iteration.
    function recordTrace(trace) {
        const traceFeatures = pilotStateFeaturesHitByTrace(trace);
        traceFeatures.forEach(function (f) {
            stateUnion.add(f);
            perFeatureTraceCount[f] = (perFeatureTraceCount[f] || 0) + 1;
        });
    }
    for (let trace of ensemble) recordTrace(trace);
    const ctdHit = ctdParameterCoverageDetails(ensemble).hit;
    return {
        state: stateUnion.size / STATE_FEATURES.length,
        ctd: ctdHit.size / CTD_UNIVERSE_SIZE,
        perFeatureTraceCount: perFeatureTraceCount,
        size: ensemble.length
    };
}

function pilotFeatureCount(record, feature) {
    return record.perFeatureTraceCount[feature] || 0;
}

// MIN-k state term: each feature's credit saturates at k distinct traces reaching it. Bounded in
// [0,1] for any k>=1 regardless of record.size, since min(count,k) <= k always.
function pilotMinKState(record, k) {
    let sum = 0;
    for (let i = 0; i < STATE_FEATURES.length; i++) {
        sum += Math.min(pilotFeatureCount(record, STATE_FEATURES[i]), k) / k;
    }
    return sum / STATE_FEATURES.length;
}

// Importance-weighted presence: feature counts only as hit/not-hit, weighted by a SUBJECTIVE
// importance profile (not empirically validated against bug-detection data).
// `f`/`w` use `var`, not `const`/`let` - see pilotHybridFrequencyImportance's comment below for why.
function pilotImportanceWeightedPresence(record, weights) {
    let num = 0, den = 0;
    for (let i = 0; i < STATE_FEATURES.length; i++) {
        var f = STATE_FEATURES[i], w = weights[f];
        den += w;
        if (pilotFeatureCount(record, f) >= 1) num += w;
    }
    return num / den;
}

// Per-feature trace-frequency normalized to [0,1] by the ENSEMBLE'S ACTUAL trace count (not a
// hardcoded constant), so this stays bounded for any `provengo ensemble --size=N`, not only the
// N=5 the pilot study happened to use throughout.
function pilotLinearFreq(count, size) { return size > 0 ? count / size : 0; }
function pilotLogFreq(count, size) { return size > 0 ? Math.log(1 + count) / Math.log(1 + size) : 0; }

// Hybrid state term: full per-feature trace-frequency (not just presence), weighted by a
// subjective importance profile and damped by freqFn.
// `f`/`w` are declared with `var`, not `const`/`let` - a `const`/`let` declared directly in a
// loop body here does not reliably get a fresh value per iteration under Rhino once read inside
// a function call (same root cause as the two fixes above); `var` has no per-iteration binding to
// get stuck, so it is not affected.
function pilotHybridFrequencyImportance(record, weights, freqFn) {
    let num = 0, den = 0;
    for (let i = 0; i < STATE_FEATURES.length; i++) {
        var f = STATE_FEATURES[i], w = weights[f];
        den += w;
        num += w * freqFn(pilotFeatureCount(record, f), record.size);
    }
    return num / den;
}

// Subjective state-importance profiles (judgment calls, not derived from bug-detection evidence -
// see the pilot report for the full rationale and the two profiles not carried into production,
// A/C/D, which were excluded as redundant with each other and with the WS/NL family).
var PILOT_PROFILE_B = {
    LOAN_BLOCKED: 2, BOOK_LOANED_WITH_ACTIVE_HOLD: 1, LOAN_AND_HOLD_SAME_PAIR: 2,
    BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 1, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 4
};
var PILOT_PROFILE_A = {
    LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 3, LOAN_AND_HOLD_SAME_PAIR: 3,
    BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1
};

/**
 * Balanced 50/50 State+CTD. Mirrors combinedCoverageFunctionV3's weights; kept as an
 * independently-selectable, differently-named candidate for the pilot's own comparisons.
 * `provengo ensemble --ranking-function=ws1BalancedRankingFunction`.
 */
function ws1BalancedRankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.5 * r.state + 0.5 * r.ctd);
}

/** MIN-2 state redundancy + CTD, 50/50. `--ranking-function=mink2RankingFunction`. */
function mink2RankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.5 * pilotMinKState(r, 2) + 0.5 * r.ctd);
}

/** MIN-3 state redundancy + CTD, 50/50. `--ranking-function=mink3RankingFunction`. */
function mink3RankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.5 * pilotMinKState(r, 3) + 0.5 * r.ctd);
}

/**
 * MIN-5 state redundancy (unanimous) + CTD, 50/50. `--ranking-function=mink5RankingFunction`.
 * Validated at ensemble size 5 (this repo's production default); below size 5 the k=5 threshold
 * cannot saturate (min(count,5) is capped at the ensemble's own trace count), so it degrades
 * toward plain per-feature frequency - see the robustness report's documented ceiling effect.
 */
function mink5RankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.5 * pilotMinKState(r, 5) + 0.5 * r.ctd);
}

/**
 * Cross-entity importance profile (Profile B) + CTD, 70/30. `--ranking-function=iw2ProfileBRankingFunction`.
 * Flagged in the robustness report as the least-robust of the seven: its independence from the
 * balanced baseline did not replicate within single independent trace pools, only across a mix
 * of pools with different characteristics. Kept because no alternative importance profile tested
 * was any less redundant with the baseline.
 */
function iw2ProfileBRankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.7 * pilotImportanceWeightedPresence(r, PILOT_PROFILE_B) + 0.3 * r.ctd);
}

/**
 * Profile B importance + linear per-feature frequency + CTD, 60/40.
 * `--ranking-function=hy2ProfileBLinearRankingFunction`. The most robustly independent of all
 * 20 pilot candidates relative to the balanced baseline, confirmed across ensemble sizes 3-5 and
 * all 4 independent trace pools tested.
 */
function hy2ProfileBLinearRankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.6 * pilotHybridFrequencyImportance(r, PILOT_PROFILE_B, pilotLinearFreq) + 0.4 * r.ctd);
}

/**
 * Profile A importance + log-dampened per-feature frequency + CTD, 50/50.
 * `--ranking-function=hy3ProfileALogRankingFunction`. Second most robustly independent candidate;
 * uses diminishing returns per extra trace reaching a feature, a different damping mechanism
 * than hy2ProfileBLinearRankingFunction's linear credit.
 */
function hy3ProfileALogRankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.5 * pilotHybridFrequencyImportance(r, PILOT_PROFILE_A, pilotLogFreq) + 0.5 * r.ctd);
}
