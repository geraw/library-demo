// Phase 9: builds the distinct (pool, ensemble-indices) replay plan from subset_select_9's output,
// decides config D from real selection-change evidence, and checks which pairs are already covered
// by Phase 6's master replay cache (consolidating Phase 2/4/5/6) so only genuinely new ensemble
// selections are replayed -- exact selection-identity dedup, per the brief's section 5/7 instruction.
"use strict";
const fs = require("fs");
const path = require("path");

const DATA_DIR = path.resolve(__dirname, "../data");
const sel = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "subset_select_9_results.json"), "utf8"));

function pyJsonArray(indices) {
    // Matches Python's json.dumps(list) default separators (", " between items) exactly, since
    // the master cache's keys were built by a Python script (build_master_cache.py).
    return "[" + [...indices].sort((a, b) => a - b).join(", ") + "]";
}
function keyOf(pool, indices) {
    return `${pool}|${pyJsonArray(indices)}`;
}

// 1. Selection-change analysis vs A, per config, per pool.
const changeCounts = {};
for (const [poolName, poolResults] of Object.entries(sel.results)) {
    const aIdx = JSON.stringify(poolResults.A.selected_indices);
    for (const [cfgName, r] of Object.entries(poolResults)) {
        if (cfgName === "A") continue;
        if (!changeCounts[cfgName]) changeCounts[cfgName] = 0;
        if (JSON.stringify(r.selected_indices) !== aIdx) changeCounts[cfgName]++;
    }
}
console.log("Selection changes vs A, per config (out of 11 pools):");
for (const [c, n] of Object.entries(changeCounts)) console.log(`  ${c}: ${n}`);

// 2. Decide D: the two single-feature configs (B_*) with the MOST real selection changes vs A,
// combined together with the retained baseline -- a data-driven, parsimonious choice (not the
// highest development MEAN, consistent with the brief's anti-selection-bias instruction; this is
// chosen on SELECTION BEHAVIOR evidence alone, before any fault-detection outcome is observed).
const bConfigs = Object.entries(changeCounts).filter(([k]) => k.startsWith("B_"));
bConfigs.sort((a, b) => b[1] - a[1]);
const top2 = bConfigs.slice(0, 2).map(([k]) => k.replace("B_", ""));
console.log("Config D (top-2 by selection-change count):", top2);

// 3. Collect ALL distinct (pool, indices) pairs across A, all B_*, C needed for replay.
const allPairs = new Map();
for (const [poolName, poolResults] of Object.entries(sel.results)) {
    for (const [cfgName, r] of Object.entries(poolResults)) {
        const k = keyOf(poolName, r.selected_indices);
        if (!allPairs.has(k)) allPairs.set(k, { pool: poolName, indices: r.selected_indices, configs: [] });
        allPairs.get(k).configs.push(cfgName);
    }
}

// 4. Check Phase 6 master cache (and Phase 2/4/5 sources it already consolidates) for coverage.
const FO = path.resolve(DATA_DIR, "../..");
const masterCachePaths = [
    path.join(FO, "phase_6_final_state_validation/data/master_replay_cache.json"),
    path.join(FO, "phase_6_final_state_validation/data/replay_cache_master.json"),
];
let masterCacheRaw = null;
for (const p of masterCachePaths) {
    if (fs.existsSync(p)) { masterCacheRaw = JSON.parse(fs.readFileSync(p, "utf8")); break; }
}
// master_replay_cache.json is {provenance, cache: {"pool|[i, j, ...]": {faultId: status, ...}}}
let masterCache = (masterCacheRaw && masterCacheRaw.cache) ? masterCacheRaw.cache : (masterCacheRaw || {});
console.log(`master cache entries found: ${Object.keys(masterCache).length}`);

const uncached = [];
const cached = [];
for (const [k, v] of allPairs.entries()) {
    if (masterCache[k]) cached.push({ key: k, ...v, cached_status: masterCache[k] });
    else uncached.push({ key: k, ...v });
}

const plan = {
    total_distinct_pairs: allPairs.size,
    already_cached: cached.length,
    needs_replay: uncached.length,
    config_D_features: top2,
    selection_change_counts_vs_A: changeCounts,
    cached_pairs: cached,
    uncached_pairs: uncached,
};
fs.writeFileSync(path.join(DATA_DIR, "replay_plan.json"), JSON.stringify(plan, null, 2));
console.log(`\nTotal distinct (pool,ensemble) pairs: ${allPairs.size}; already cached: ${cached.length}; need replay: ${uncached.length}`);
console.log("wrote data/replay_plan.json");
