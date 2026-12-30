// Merges: (a) the full_five baseline (Phase 2's real hy3 replay, all 11 pools), (b) the LOO
// selections cross-referenced against the Phase 2 replay cache (data/loo_resolved.json), and
// (c) the newly-run replays (data/new_replays/*.json) into one unified per-pool, per-config
// fault-detection table. Primary metric: distinct faults detected among the 9-fault primary
// inventory (B1,F1,F6,F2,F5,F3,F4,C3,B2), excluding C1 from the denominator per Phase 4's
// established convention (C1 status is still recorded, never discarded).
"use strict";
const fs = require("fs");
const PRIMARY_FAULTS = ["B1", "F1", "F6", "F2", "F5", "F3", "F4", "C3", "B2"];

const pools = ["v4_pool_0", "v4_pool_1", "v4_pool_2", "v5_pool_0", "v5_pool_1", "v5_pool_2", "v5_pool_3", "v5_pool_4", "v5_pool_5", "v5_pool_6", "v5_pool_7"];

const baseline = JSON.parse(fs.readFileSync("data/full_five_baseline.json", "utf8"));
const resolved = JSON.parse(fs.readFileSync("data/loo_resolved.json", "utf8"));

// index all new replays by pool_key + sorted indices
const newReplays = {};
for (const f of fs.readdirSync("data/new_replays")) {
    if (!f.endsWith(".json")) continue;
    const r = JSON.parse(fs.readFileSync(`data/new_replays/${f}`, "utf8"));
    const key = r.pool_key + "|" + JSON.stringify([...r.indices].sort((a, b) => a - b));
    newReplays[key] = r.status_by_fault;
}

function countDetected(statusByFault) {
    return PRIMARY_FAULTS.filter((f) => statusByFault[f] === "DETECTED").length;
}

const table = {};
for (const p of pools) {
    table[p] = {};
    // full_five baseline from Phase 2's real hy3 replay
    table[p]["full_five"] = { indices: baseline[p].indices, status_by_fault: baseline[p].status_by_fault, n_detected: countDetected(baseline[p].status_by_fault), source: "phase2_cached" };
    for (const [name, info] of Object.entries(resolved[p])) {
        if (name === "full_five") continue;
        let sbf = info.status_by_fault;
        let source = info.source;
        if (!sbf) {
            const key = p + "|" + JSON.stringify([...info.indices].sort((a, b) => a - b));
            sbf = newReplays[key];
            source = sbf ? "new_replay" : "MISSING";
        }
        table[p][name] = { indices: info.indices, status_by_fault: sbf, n_detected: sbf ? countDetected(sbf) : null, source };
    }
}

fs.writeFileSync("data/loo_fault_table.json", JSON.stringify(table, null, 2));

// print a compact summary
const configNames = ["full_five", "minus_LOAN_BLOCKED", "minus_BOOK_LOANED_WITH_ACTIVE_HOLD", "minus_LOAN_AND_HOLD_SAME_PAIR", "minus_BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "minus_USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"];
console.log("pool".padEnd(12), configNames.map((c) => c.replace("minus_", "-").slice(0, 14).padEnd(15)).join(""));
for (const p of pools) {
    const row = configNames.map((c) => (table[p][c] ? String(table[p][c].n_detected) : "?").padEnd(15));
    console.log(p.padEnd(12), row.join(""));
}
