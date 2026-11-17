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

// NOT YET ADAPTED to single-event-actions: classifyCtdCombination/ctdExtractRawValues/
// CTD_ACTION_SPEC below still assume the old data.model.name + body/path-tail shape, which no
// longer exists, so CTD Parameter Coverage silently reads 0 until this section is redesigned.

// Per-action factor spec: where to read submitted value(s) from (JSON body for create actions;
// trailing URL path segments for delete actions), and which classifier applies, in field order.
var CTD_ACTION_SPEC = {
    createBook: { kind: "body", fields: ["title"], classifiers: [classifyCtdStringValue] },
    createUser: { kind: "body", fields: ["name"], classifiers: [classifyCtdStringValue] },
    createLoan: { kind: "body", fields: ["userId", "bookId"], classifiers: [classifyCtdIdValue, classifyCtdIdValue] },
    createHold: { kind: "body", fields: ["userId", "bookId"], classifiers: [classifyCtdIdValue, classifyCtdIdValue] },
    deleteBook: { kind: "pathTail", count: 1, classifiers: [classifyCtdIdValue] },
    deleteUser: { kind: "pathTail", count: 1, classifiers: [classifyCtdIdValue] },
    deleteHold: { kind: "pathTail", count: 1, classifiers: [classifyCtdIdValue] },
    deleteLoan: { kind: "pathTail", count: 2, classifiers: [classifyCtdIdValue, classifyCtdIdValue] }
};

/**
 * Reads the raw submitted value(s) for an action's factors off the event - data.body (parsed) for
 * create actions, or trailing URL path segment(s) for delete actions. Returns null if the event
 * doesn't carry what this spec needs.
 *
 * @param {Event} event
 * @param {{kind:string, fields?:string[], count?:number}} spec
 * @returns {Array<*>|null}
 */
function ctdExtractRawValues(event, spec) {
    const d = event && event.data;
    if (!d) return null;
    if (spec.kind === "body") {
        if (typeof d.body !== "string") return null;
        let parsed;
        try { parsed = JSON.parse(d.body); } catch (e) { return null; }
        if (!parsed || typeof parsed !== "object") return null;
        return spec.fields.map(function (f) { return parsed[f]; });
    }
    // pathTail
    if (typeof d.url !== "string") return null;
    const segments = d.url.split("/").filter(function (s) { return s.length > 0; });
    if (segments.length < spec.count) return null;
    return segments.slice(segments.length - spec.count);
}

/**
 * Classifies an event into an "action:class1[,class2]" CTD combination string, or null if it's
 * not a recognized create/delete action, isn't in CTD_ACTION_SPEC, or its value(s) can't be read.
 *
 * @param {Event} event
 * @returns {string|null}
 */
function classifyCtdCombination(event) {
    const d = event && event.data;
    const name = d && d.model && typeof d.model.name === "string" ? d.model.name : null;
    if (!name) return null;

    const parenIdx = name.indexOf(" (");
    if (parenIdx === -1) return null;
    const action = name.substring(0, parenIdx);
    const spec = CTD_ACTION_SPEC[action];
    if (!spec) return null;

    const raws = ctdExtractRawValues(event, spec);
    if (raws === null) return null;

    const classes = raws.map(function (v, i) { return spec.classifiers[i](v); });
    return action + ":" + classes.join(",");
}

// The feasible-combination universe for each action, enumerated directly rather than computed as
// a cross-product of classes, since not every combination is reachable by the test generators.
var CTD_FEASIBLE_COMBINATIONS_BY_ACTION = {
    createBook: ["VALID", "MISSING", "WRONG_TYPE", "NULL", "EMPTY"],
    createUser: ["VALID", "MISSING", "WRONG_TYPE", "NULL", "EMPTY"],
    // (userId, bookId); includes combinations where one or both ids are VALID_NONEXISTENT.
    createLoan: [
        "VALID,VALID", "VALID,MISSING", "MISSING,VALID", "MISSING,MISSING",
        "WRONG_TYPE,VALID", "VALID,WRONG_TYPE", "WRONG_TYPE,WRONG_TYPE",
        "NULL,VALID", "VALID,NULL", "OUT_OF_RANGE,VALID", "VALID,OUT_OF_RANGE",
        "VALID_NONEXISTENT,VALID", "VALID_NONEXISTENT,MISSING", "VALID_NONEXISTENT,WRONG_TYPE",
        "VALID_NONEXISTENT,NULL", "VALID_NONEXISTENT,OUT_OF_RANGE",
        "VALID,VALID_NONEXISTENT", "MISSING,VALID_NONEXISTENT", "WRONG_TYPE,VALID_NONEXISTENT",
        "NULL,VALID_NONEXISTENT", "OUT_OF_RANGE,VALID_NONEXISTENT",
        "VALID_NONEXISTENT,VALID_NONEXISTENT"
    ],
    // (userId, bookId); structurally identical to createLoan.
    createHold: [
        "VALID,VALID", "VALID,MISSING", "MISSING,VALID", "MISSING,MISSING",
        "WRONG_TYPE,VALID", "VALID,WRONG_TYPE", "WRONG_TYPE,WRONG_TYPE",
        "NULL,VALID", "VALID,NULL", "OUT_OF_RANGE,VALID", "VALID,OUT_OF_RANGE",
        "VALID_NONEXISTENT,VALID", "VALID_NONEXISTENT,MISSING", "VALID_NONEXISTENT,WRONG_TYPE",
        "VALID_NONEXISTENT,NULL", "VALID_NONEXISTENT,OUT_OF_RANGE",
        "VALID,VALID_NONEXISTENT", "MISSING,VALID_NONEXISTENT", "WRONG_TYPE,VALID_NONEXISTENT",
        "NULL,VALID_NONEXISTENT", "OUT_OF_RANGE,VALID_NONEXISTENT",
        "VALID_NONEXISTENT,VALID_NONEXISTENT"
    ],
    // Single path id; MISSING/NULL/EMPTY aren't feasible for a URL path segment.
    deleteBook: ["VALID", "WRONG_TYPE", "OUT_OF_RANGE", "VALID_NONEXISTENT"],
    deleteUser: ["VALID", "WRONG_TYPE", "OUT_OF_RANGE", "VALID_NONEXISTENT"],
    deleteHold: ["VALID", "WRONG_TYPE", "OUT_OF_RANGE", "VALID_NONEXISTENT"],
    // (userId, bookId) as URL path parameters; no single-field-nonexistent combinations here.
    deleteLoan: [
        "VALID,VALID", "WRONG_TYPE,VALID", "VALID,WRONG_TYPE",
        "OUT_OF_RANGE,VALID", "VALID,OUT_OF_RANGE", "VALID_NONEXISTENT,VALID_NONEXISTENT"
    ]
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
var CTD_UNIVERSE_SIZE = CTD_UNIVERSE.length; // 72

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
 * CTD Parameter Coverage, 0-100: fraction of the fixed 72-unit feasible-combination universe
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
    for (let i = 0; i < actions.length; i++) {
        const action = actions[i];
        const combos = CTD_FEASIBLE_COMBINATIONS_BY_ACTION[action];
        const hitCombos = [];
        const missingCombos = [];
        for (let j = 0; j < combos.length; j++) {
            const unit = action + ":" + combos[j];
            (details.hit.has(unit) ? hitCombos : missingCombos).push(combos[j]);
        }
        perAction[action] = { hit: hitCombos, missing: missingCombos, universeSize: combos.length };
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
