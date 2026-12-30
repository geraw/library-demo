// Scores a small, fixed set of additional candidates (beyond the 8 CLI-selected + random ones)
// by exhaustively enumerating C(n,k) combinations and sampling a few for diversity -- not used
// unless the primary 20-candidate set needs supplementing. Kept here for reproducibility/
// extension, not invoked by run_pilot.sh by default.
const fs = require("fs");
const path = require("path");
const RECOMPUTE_LIB = path.join(__dirname, "..", "..", "..", "ranking_eval_post_fuzzing", "scripts", "recompute_lib.js");
const { loadSandbox, FUNCS } = require(RECOMPUTE_LIB);

const [, , poolPath, k, outPath] = process.argv;
const K = parseInt(k, 10);
const sandbox = loadSandbox();
const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
const n = pool.length;

function combinations(arr, k) {
    const results = [];
    const combo = [];
    function recurse(start) {
        if (combo.length === k) { results.push(combo.slice()); return; }
        for (let i = start; i < arr.length; i++) { combo.push(arr[i]); recurse(i + 1); combo.pop(); }
    }
    recurse(0);
    return results;
}

const allCombos = combinations(Array.from({ length: n }, (_, i) => i), K);
const rows = allCombos.map(combo => {
    const ensemble = combo.map(i => pool[i]);
    const scores = {};
    for (const f of FUNCS) scores[f] = sandbox[f](ensemble);
    return { indices: combo, scores };
});
fs.writeFileSync(outPath, JSON.stringify(rows, null, 2));
console.log(`wrote ${rows.length} exhaustive C(${n},${K}) scores to ${outPath}`);
