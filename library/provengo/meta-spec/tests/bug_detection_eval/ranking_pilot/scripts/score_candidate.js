// Scores an arbitrary candidate ensemble (array of trace indices into a pool) with all 8
// ranking functions, reusing the existing, unmodified recompute_lib.js read-only.
const fs = require("fs");
const path = require("path");
const RECOMPUTE_LIB = path.join(__dirname, "..", "..", "..", "ranking_eval_post_fuzzing", "scripts", "recompute_lib.js");
const { loadSandbox, FUNCS, sha256 } = require(RECOMPUTE_LIB);

const [, , poolPath, ensemblePath] = process.argv;
const sandbox = loadSandbox();
const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
const ensembleFile = JSON.parse(fs.readFileSync(ensemblePath, "utf8"));
const ensemble = Array.isArray(ensembleFile) ? ensembleFile : ensembleFile.ensemble;

// Identify which pool indices this ensemble corresponds to, by trace hash (same technique
// already used elsewhere in this research program for cross-file trace identity).
const poolHashes = pool.map(sha256);
const indices = ensemble.map(t => {
    const h = sha256(t);
    const idx = poolHashes.indexOf(h);
    return idx;
});

const scores = {};
for (const f of FUNCS) scores[f] = sandbox[f](ensemble);
const breakdown = sandbox.coverageBreakdownV3(ensemble);

console.log(JSON.stringify({ poolIndices: indices, size: ensemble.length, scores, stateCoveragePct: breakdown.state * 100, ctdCoveragePct: breakdown.parameter * 100 }, null, 2));
