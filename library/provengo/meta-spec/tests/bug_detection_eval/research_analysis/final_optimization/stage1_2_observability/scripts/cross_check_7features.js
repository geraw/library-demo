// Stage 1.2, Section 5: cross-check the production seven_feature_evaluator.js (JS, the actual
// implementation used in experiments) against an INDEPENDENTLY, freshly-derived Python
// reconstruction (independent_reference_7and12.py) for the 2 additional features, on real traces.
"use strict";
const fs = require("fs");
const path = require("path");
const { evaluateTrace } = require(path.resolve(
    __dirname, "../../../../real_fault_detection_sprint/src/seven_feature_evaluator.js"
));

const pools = process.argv.slice(2);
const out = [];
for (const poolPath of pools) {
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    pool.forEach((trace, idx) => {
        const hit = evaluateTrace(trace);
        out.push({
            pool: path.basename(poolPath),
            traceIndex: idx,
            CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: hit.CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS,
            USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: hit.USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK,
        });
    });
}
console.log(JSON.stringify(out));
