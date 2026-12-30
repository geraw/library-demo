// Phase 2 (final-optimization campaign) primary experiment: exhaustive size-5 selection for ALL
// 7 research ranking functions (+ production, computed too as a built-in cross-check that
// ws1Balanced === combinedCoverageFunctionV3 on real data, confirming Phase 1's source-level
// finding empirically) on one pool.
//
// Calls the REAL, UNMODIFIED functions from ensemble-code.js directly (vm-sandboxed, same
// technique as ranking_framework_v4/src/extract_pool_features.js) rather than reimplementing any
// formula by hand -- this means no separate "regression test reproduces the original score"
// step is needed for these 7: there is no reimplementation gap to validate, the sandbox calls
// the production source verbatim. ensemble-code.js itself is never written to.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ENSEMBLE_CODE = path.resolve(__dirname, "../../../../../../ensemble-code.js");

const FUNCTIONS = [
    "combinedCoverageFunctionV3",
    "ws1BalancedRankingFunction",
    "mink2RankingFunction",
    "mink3RankingFunction",
    "mink5RankingFunction",
    "iw2ProfileBRankingFunction",
    "hy2ProfileBLinearRankingFunction",
    "hy3ProfileALogRankingFunction",
];

function loadSandbox() {
    const src = fs.readFileSync(ENSEMBLE_CODE, "utf8");
    const sandbox = {
        bp: { EventSet: function (name, fn) { return { name, contains: fn }; } },
        module: {}, exports: {}, console,
    };
    vm.createContext(sandbox);
    const expose = `\n;module.exports = { ${FUNCTIONS.join(", ")}, STATE_FEATURES, CTD_UNIVERSE_SIZE };`;
    vm.runInContext(src + expose, sandbox, { filename: "ensemble-code.js" });
    return sandbox.module.exports;
}

function combinations(n, k) {
    const result = [];
    const combo = [];
    function rec(start) {
        if (combo.length === k) { result.push(combo.slice()); return; }
        for (let i = start; i < n; i++) { combo.push(i); rec(i + 1); combo.pop(); }
    }
    rec(0);
    return result;
}

function selectForFunction(EC, fnName, pool, size) {
    const fn = EC[fnName];
    const combos = combinations(pool.length, size);
    let bestScore = null, bestCombo = null, tied = [];
    for (const combo of combos) {
        const ensemble = combo.map((i) => pool[i]);
        const s = fn(ensemble);
        if (bestScore === null || s > bestScore + 1e-12) {
            bestScore = s; bestCombo = combo; tied = [combo];
        } else if (Math.abs(s - bestScore) <= 1e-12) {
            tied.push(combo);
        }
    }
    // Deterministic neutral tie-break: lowest lexicographic combo among EXACT float ties.
    tied.sort((a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    const chosen = tied[0];
    return {
        function: fnName,
        selected_indices: chosen,
        score: bestScore,
        num_exact_ties: tied.length,
        tied_combos: tied.slice(0, 50),
        pool_size: pool.length,
        ensemble_size: size,
        total_combos_searched: combos.length,
    };
}

function main() {
    const poolPath = process.argv[2];
    const outDir = process.argv[3];
    const size = parseInt(process.argv[4] || "5", 10);
    if (!poolPath || !outDir) {
        console.error("usage: node select_all_functions.js <pool.json> <outDir> [size=5]");
        process.exit(1);
    }
    const EC = loadSandbox();
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    fs.mkdirSync(outDir, { recursive: true });
    const summary = [];
    for (const fnName of FUNCTIONS) {
        const result = selectForFunction(EC, fnName, pool, size);
        const outPath = path.join(outDir, `select_${fnName}.json`);
        fs.writeFileSync(outPath, JSON.stringify(result, null, 2));
        summary.push({ function: fnName, score: result.score, indices: result.selected_indices, ties: result.num_exact_ties });
        console.log(`${fnName}: score=${result.score.toFixed(6)} indices=${JSON.stringify(result.selected_indices)} exact_ties=${result.num_exact_ties}`);
    }
    fs.writeFileSync(path.join(outDir, "summary.json"), JSON.stringify(summary, null, 2));
}
main();
