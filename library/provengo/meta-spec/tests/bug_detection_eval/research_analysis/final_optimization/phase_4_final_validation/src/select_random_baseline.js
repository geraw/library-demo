// Phase 4: deterministic random-baseline selector, seeded from the pool id (reproducible, not
// re-rolled). Uses a simple xorshift32 PRNG seeded from a string hash of the pool id -- adequate
// for an unbiased uniform sample over C(poolSize, size) combinations via reservoir-style random
// index selection, not claimed cryptographically secure (not needed for this purpose).
"use strict";
const fs = require("fs");

function hashSeed(s) {
    let h = 2166136261 >>> 0;
    for (let i = 0; i < s.length; i++) {
        h = Math.imul(h ^ s.charCodeAt(i), 16777619) >>> 0;
    }
    return h >>> 0 || 1;
}

function xorshift32(seed) {
    let x = seed;
    return function () {
        x ^= x << 13; x >>>= 0;
        x ^= x >>> 17;
        x ^= x << 5; x >>>= 0;
        return x / 4294967296;
    };
}

function randomCombo(n, k, rng) {
    const indices = Array.from({ length: n }, (_, i) => i);
    for (let i = n - 1; i > 0; i--) {
        const j = Math.floor(rng() * (i + 1));
        [indices[i], indices[j]] = [indices[j], indices[i]];
    }
    return indices.slice(0, k).sort((a, b) => a - b);
}

function main() {
    const poolPath = process.argv[2];
    const poolId = process.argv[3];
    const outPath = process.argv[4];
    const size = parseInt(process.argv[5] || "5", 10);
    const pool = JSON.parse(fs.readFileSync(poolPath, "utf8"));
    const rng = xorshift32(hashSeed(poolId));
    const indices = randomCombo(pool.length, size, rng);
    const result = { selected_indices: indices, method: "random_baseline", seed_source: poolId, pool_size: pool.length, ensemble_size: size };
    fs.writeFileSync(outPath, JSON.stringify(result, null, 2));
    console.log(`[random] ${poolId}: selected ${JSON.stringify(indices)}`);
}
main();
