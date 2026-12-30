// Development-time cross-check ONLY (per the brief: historical data may be used for
// development, never as independent validation). Runs this sprint's seven_feature_evaluator
// over the 132 pre-existing 3-fault-pilot candidates and compares its 5-existing-feature
// ensemble-level union against the real Ctrl markers already extracted for those same
// candidates in research_analysis/state_feature_discovery/scripts/simulated_feature_data.json
// (the "existing_simulated" column, itself already cross-validated 0 mismatches against the
// real markers per STATE_FEATURE_CATALOG.md). Agreement here means this sprint's independently
// written evaluator reproduces the same existing-feature results as the already-validated one,
// NOT that it has been validated against live SUT markers directly (that validation already
// happened, elsewhere, against the real markers -- not repeated here).
"use strict";
const fs = require("fs");
const path = require("path");
const { evaluateEnsemble, EXISTING_FEATURES } = require("../src/seven_feature_evaluator.js");

const EVAL_DIR = path.resolve(__dirname, "..", "..");
const PILOT_DIR = path.join(EVAL_DIR, "ranking_pilot_3fault");
const SIMULATED = path.join(EVAL_DIR, "research_analysis", "state_feature_discovery", "scripts", "simulated_feature_data.json");

const manifest = JSON.parse(fs.readFileSync(path.join(PILOT_DIR, "raw_results", "manifest.json"), "utf8"));
const priorRows = JSON.parse(fs.readFileSync(SIMULATED, "utf8"));
const priorByCandidate = {};
for (const r of priorRows) priorByCandidate[r.candidate_id] = r.existing_simulated;

let compared = 0, mismatches = 0;
const mismatchDetail = [];
for (const entry of manifest) {
    const ensPath = path.join(PILOT_DIR, "raw_ensembles", entry.candidate_id + ".json");
    if (!fs.existsSync(ensPath)) continue;
    const ensemble = JSON.parse(fs.readFileSync(ensPath, "utf8"));
    const { ensembleUnion } = evaluateEnsemble(ensemble);
    const prior = priorByCandidate[entry.candidate_id];
    if (!prior) continue;
    compared++;
    for (const f of EXISTING_FEATURES) {
        if (Boolean(ensembleUnion[f]) !== Boolean(prior[f])) {
            mismatches++;
            mismatchDetail.push({ candidate: entry.candidate_id, feature: f, thisSprintEval: ensembleUnion[f], prior: prior[f] });
        }
    }
}

console.log(`Compared ${compared} candidates x ${EXISTING_FEATURES.length} existing features = ${compared * EXISTING_FEATURES.length} checks.`);
console.log(`Mismatches: ${mismatches}`);
if (mismatchDetail.length) console.log(JSON.stringify(mismatchDetail.slice(0, 10), null, 2));

fs.writeFileSync(
    path.join(__dirname, "..", "results", "crosscheck_against_historical_result.json"),
    JSON.stringify({ compared, checks: compared * EXISTING_FEATURES.length, mismatches, mismatchDetail }, null, 2)
);
