// Phase E: assembles, for every selection method (8 production/research ranking functions +
// 4 experimental alternatives, computed only AFTER generation, never fed back into selection +
// 3 fixed-seed random baselines), the same facts: which candidate trace indices were selected
// (recovered by matching each ensemble trace's content hash against the fresh pool), the
// method's own reported rank/score where available, this sprint's 7-feature coverage, and
// generation cost. No fault outcome is used anywhere in this file.
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { evaluateEnsemble, SEVEN_FEATURES, CONFIGURATIONS, configCoverage } = require("./seven_feature_evaluator.js");
const { EXPERIMENTAL_FUNCTIONS } = require("./experimental_ranking_functions.js");

const DATA_DIR = path.resolve(__dirname, "..", "data");
const RESULTS_DIR = path.resolve(__dirname, "..", "results");
const LOG_FILE = path.resolve(__dirname, "..", "logs", "ensemble_generation.log");

// Hash only the content-identifying fields (method/url/parameters/expectedResponseCodes),
// excluding `callback` (a serialized Rhino function whose byte representation is not guaranteed
// stable across provengo re-serializing the same logical trace into a new ensemble file) and
// `headers` (constant). This is what makes it possible to recover which pool traces each
// ranking-selected ensemble actually chose.
function traceHash(trace) {
    const reduced = trace.map((e) => {
        const d = e.data || {};
        return { lib: d.lib, method: d.method, url: d.url, parameters: d.parameters, expectedResponseCodes: d.expectedResponseCodes };
    });
    return crypto.createHash("sha256").update(JSON.stringify(reduced)).digest("hex").slice(0, 16);
}

function parseGenerationLog() {
    // Pulls {outFile -> {rankScore, durationSeconds}} from provengo's own log lines. Random
    // baselines and experimental alternatives were never run through `provengo ensemble`, so
    // they have no entry here (reported as null, not invented).
    if (!fs.existsSync(LOG_FILE)) return {};
    const text = fs.readFileSync(LOG_FILE, "utf8");
    const lines = text.split(/\r?\n/);
    const out = {};
    let pendingDuration = null, pendingRank = null;
    for (const line of lines) {
        const dur = line.match(/Ensemble created \(duration (\d+) seconds\)/);
        if (dur) pendingDuration = Number(dur[1]);
        const rank = line.match(/generated an ensemble of size (\d+) with rank (\d+\.\d+)/);
        if (rank) pendingRank = Number(rank[2]);
        const wrote = line.match(/Writing the generated ensemble to .*[\\/]ens_(.+)\.json/);
        if (wrote) {
            out[wrote[1]] = { rankScore: pendingRank, generationDurationSeconds: pendingDuration };
            pendingDuration = null; pendingRank = null;
        }
    }
    return out;
}

function main() {
    const pool = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "fresh_pool.json"), "utf8"));
    const poolHashToIndex = new Map(pool.map((t, i) => [traceHash(t), i]));
    const genLogByFile = parseGenerationLog();

    const files = fs.readdirSync(DATA_DIR).filter((f) => f.startsWith("ens_") && f.endsWith(".json"));
    const rows = [];
    for (const file of files) {
        const stem = file.replace(/^ens_/, "").replace(/\.json$/, "");
        const ensemble = JSON.parse(fs.readFileSync(path.join(DATA_DIR, file), "utf8"));
        const selectedIndices = ensemble.map((t) => poolHashToIndex.get(traceHash(t)));
        const { ensembleUnion } = evaluateEnsemble(ensemble);
        const coverageByConfig = {};
        for (const cfg of Object.keys(CONFIGURATIONS)) coverageByConfig[cfg] = configCoverage(ensembleUnion, cfg).fraction;
        const experimentalScores = {};
        for (const [name, fn] of Object.entries(EXPERIMENTAL_FUNCTIONS)) experimentalScores[name] = fn(ensemble);

        const isRandom = stem.startsWith("random_");
        rows.push({
            method: isRandom ? stem.replace(/_size\d+$/, "") : stem.replace(/_size\d+$/, ""),
            stem,
            size: Number(stem.match(/size(\d+)/)[1]),
            isRandomBaseline: isRandom,
            selectedPoolIndices: selectedIndices,
            productionOrResearchRankScore: genLogByFile[stem] ? genLogByFile[stem].rankScore : null,
            generationDurationSeconds: genLogByFile[stem] ? genLogByFile[stem].generationDurationSeconds : null,
            sevenFeatureCoverageByConfig: coverageByConfig,
            experimentalScores,
            uniqueEnsembleComposition: [...new Set(selectedIndices)].sort((a, b) => a - b),
        });
    }

    rows.sort((a, b) => a.size - b.size || a.method.localeCompare(b.method));
    fs.writeFileSync(path.join(RESULTS_DIR, "ranking_comparison_result.json"), JSON.stringify(rows, null, 2));

    console.log(`${rows.length} ensembles compared.`);
    for (const r of rows) {
        console.log(`[size${r.size}] ${r.method}: indices=${JSON.stringify(r.selectedPoolIndices)} rank=${r.productionOrResearchRankScore} configD=${r.sevenFeatureCoverageByConfig.D.toFixed(3)}`);
    }
}

main();
