// Stage 1.5 Part B7/B8: for one pool file, extract (per trace) the 2 additional + 5 advanced
// state features (via the real, unmodified seven_feature_evaluator.js / advanced_feature_evaluator.js)
// and the 26-unit CTD coverage (via ensemble-code.js's real, unmodified ctdParameterCoverageDetails,
// loaded read-only in a vm sandbox -- same established pattern as extract_pool_features.js).
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const poolPath = process.argv[2];
const ENSEMBLE_CODE = path.resolve(__dirname, "../../../../../../ensemble-code.js");
const SEVEN = require(path.resolve(__dirname, "../../../../real_fault_detection_sprint/src/seven_feature_evaluator.js"));
const ADV = require(path.resolve(__dirname, "../../phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js"));

function loadEnsembleCode() {
  const src = fs.readFileSync(ENSEMBLE_CODE, "utf-8");
  const sandbox = {
    bp: { EventSet: function (name, fn) { return { name, contains: fn }; } },
    module: {}, exports: {}, console,
  };
  vm.createContext(sandbox);
  const expose = "\n;module.exports = { ctdParameterCoverageDetails: ctdParameterCoverageDetails, CTD_UNIVERSE_SIZE: CTD_UNIVERSE_SIZE };\n";
  vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
  return sandbox.module.exports;
}

function main() {
  const pool = JSON.parse(fs.readFileSync(poolPath, "utf-8"));
  const EC = loadEnsembleCode();
  const perTrace = pool.map((trace) => {
    // evaluateTrace() returns a flat {featureName: bool} object directly for both evaluators
    // (confirmed by reading each script's own `return hit;` / `return hit;` statement) -- NOT a
    // {features: {...}} wrapper as an earlier draft of this extractor wrongly assumed, which
    // silently dropped the whole field via JSON.stringify's undefined-key omission. SEVEN's own
    // SEVEN_FEATURES = EXISTING_FEATURES(5 original, its own internal REST-reconstruction) +
    // NEW_FEATURES(the 2 additional) -- only the 2 additional are kept here, since the original 5
    // already have a separately-validated, authoritative reconstruction (Stage 1.2/3.7's
    // reconstruct_original5_from_rest.py, called from Python, not duplicated here).
    const sevenRes = SEVEN.evaluateTrace(trace);
    const twoAdditional = {
      CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: sevenRes.CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS,
      USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: sevenRes.USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK,
    };
    const advRes = ADV.evaluateTrace(trace);
    const ctd = EC.ctdParameterCoverageDetails([trace]);
    return {
      two_additional_features: twoAdditional,
      advanced_features: advRes,
      ctd_units_hit: Array.from(ctd.hit || []),
      ctd_units_hit_count: (ctd.hit || new Set()).size,
      ctd_universe_size: EC.CTD_UNIVERSE_SIZE,
    };
  });
  console.log(JSON.stringify({ n_traces: pool.length, per_trace: perTrace }));
}

main();
