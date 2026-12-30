// Phase D: compares the 4 required feature configurations (A=original 5, B=+CROSSED_LOAN_HOLD,
// C=+USER_RELOANS, D=both) on the FRESH candidate pool (data/fresh_pool.json, 10 traces) and on
// every fresh ensemble already generated (data/ens_*.json). All numbers below come from this
// sprint's own seven_feature_evaluator.js; nothing here reads or depends on fault outcomes, so
// this phase cannot be biased by which candidates later turn out to detect anything.
"use strict";
const fs = require("fs");
const path = require("path");
const { evaluateTrace, SEVEN_FEATURES, CONFIGURATIONS, configCoverage } = require("./seven_feature_evaluator.js");

const DATA_DIR = path.resolve(__dirname, "..", "data");
const RESULTS_DIR = path.resolve(__dirname, "..", "results");

function phi(aArr, bArr) {
    // 2x2 phi coefficient over paired boolean arrays of equal length.
    let n11 = 0, n10 = 0, n01 = 0, n00 = 0;
    for (let i = 0; i < aArr.length; i++) {
        if (aArr[i] && bArr[i]) n11++;
        else if (aArr[i] && !bArr[i]) n10++;
        else if (!aArr[i] && bArr[i]) n01++;
        else n00++;
    }
    const n1x = n11 + n10, n0x = n01 + n00, nx1 = n11 + n01, nx0 = n10 + n00;
    const denom = Math.sqrt(n1x * n0x * nx1 * nx0);
    if (denom === 0) return null; // undefined: at least one marginal is constant
    return (n11 * n00 - n10 * n01) / denom;
}

function mean(arr) { return arr.reduce((a, b) => a + b, 0) / arr.length; }
function variance(arr) { const m = mean(arr); return mean(arr.map((x) => (x - m) ** 2)); }

function poolLevelAnalysis() {
    const pool = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "fresh_pool.json"), "utf8"));
    const perTraceHits = pool.map((t) => evaluateTrace(t)); // array of {feature: bool}
    const n = pool.length;

    const frequency = {};
    const asBoolArray = {};
    for (const f of SEVEN_FEATURES) {
        asBoolArray[f] = perTraceHits.map((h) => h[f]);
        frequency[f] = { count: asBoolArray[f].filter(Boolean).length, of: n };
    }

    const varianceByFeature = {};
    for (const f of SEVEN_FEATURES) {
        varianceByFeature[f] = variance(asBoolArray[f].map((b) => (b ? 1 : 0)));
    }

    const pairwiseCorrelation = [];
    for (let i = 0; i < SEVEN_FEATURES.length; i++) {
        for (let j = i + 1; j < SEVEN_FEATURES.length; j++) {
            const fi = SEVEN_FEATURES[i], fj = SEVEN_FEATURES[j];
            pairwiseCorrelation.push({ a: fi, b: fj, phi: phi(asBoolArray[fi], asBoolArray[fj]) });
        }
    }

    return { n, frequency, varianceByFeature, pairwiseCorrelation };
}

function ensembleLevelAnalysis() {
    const files = fs.readdirSync(DATA_DIR).filter((f) => f.startsWith("ens_") && f.endsWith(".json"));
    const rows = [];
    for (const file of files) {
        const ensemble = JSON.parse(fs.readFileSync(path.join(DATA_DIR, file), "utf8"));
        const perTraceHits = ensemble.map((t) => evaluateTrace(t));
        const union = SEVEN_FEATURES.reduce((acc, f) => {
            acc[f] = perTraceHits.some((h) => h[f]);
            return acc;
        }, {});
        const row = { file, numTraces: ensemble.length };
        for (const cfg of Object.keys(CONFIGURATIONS)) {
            row[`config_${cfg}`] = configCoverage(union, cfg);
        }
        rows.push(row);
    }
    return rows;
}

function candidateDiscrimination(ensembleRows) {
    // For each configuration, the variance of coverage FRACTION across all generated ensembles:
    // near-zero variance means that configuration cannot discriminate between these candidates.
    const out = {};
    for (const cfg of Object.keys(CONFIGURATIONS)) {
        const fractions = ensembleRows.map((r) => r[`config_${cfg}`].fraction);
        out[cfg] = { fractions, variance: variance(fractions), min: Math.min(...fractions), max: Math.max(...fractions) };
    }
    return out;
}

function main() {
    const pool = poolLevelAnalysis();
    const ensembles = ensembleLevelAnalysis();
    const discrimination = ensembles.length ? candidateDiscrimination(ensembles) : null;
    const out = { pool, ensembles, discrimination, numEnsemblesAvailableAtRunTime: ensembles.length };
    fs.writeFileSync(path.join(RESULTS_DIR, "coverage_comparison_result.json"), JSON.stringify(out, null, 2));
    console.log(`Pool: ${pool.n} traces. Ensembles analyzed: ${ensembles.length}.`);
    console.log("Per-feature frequency (of pool):");
    for (const f of SEVEN_FEATURES) console.log(`  ${f}: ${pool.frequency[f].count}/${pool.frequency[f].of}`);
    if (discrimination) {
        console.log("Candidate discrimination (coverage-fraction variance across all generated ensembles):");
        for (const cfg of Object.keys(discrimination)) {
            console.log(`  Config ${cfg}: variance=${discrimination[cfg].variance.toFixed(4)} range=[${discrimination[cfg].min.toFixed(3)},${discrimination[cfg].max.toFixed(3)}]`);
        }
    }
}

main();
