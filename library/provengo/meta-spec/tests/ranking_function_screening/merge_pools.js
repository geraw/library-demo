// Merges per-pool extraction outputs (pool/poolN_pertrace.json) into one dataset with global
// trace ids (poolId + localIndex -> globalIndex), so downstream scripts work off one flat array.
const fs = require("fs");
const path = require("path");

const poolIds = [1, 2, 3, 4];
const merged = [];
for (const p of poolIds) {
  const file = path.join(__dirname, "pool", "pool" + p + "_pertrace.json");
  const data = JSON.parse(fs.readFileSync(file, "utf8"));
  for (const t of data) {
    merged.push({
      globalIndex: merged.length,
      poolId: p,
      poolLocalIndex: t.index,
      numEvents: t.numEvents,
      stateFeatures: t.stateFeatures,
      ctdUnits: t.ctdUnits
    });
  }
}

fs.writeFileSync(path.join(__dirname, "dataset_pertrace.json"), JSON.stringify(merged, null, 2));
console.log("merged traces:", merged.length);
console.log("state-feature-count range:", Math.min(...merged.map(t => t.stateFeatures.length)), "-", Math.max(...merged.map(t => t.stateFeatures.length)));
console.log("ctd-unit-count range:", Math.min(...merged.map(t => t.ctdUnits.length)), "-", Math.max(...merged.map(t => t.ctdUnits.length)));

// Union coverage across the WHOLE pool - sanity bound on what any ensemble subset can reach.
const stateUnion = new Set();
const ctdUnion = new Set();
for (const t of merged) {
  t.stateFeatures.forEach(f => stateUnion.add(f));
  t.ctdUnits.forEach(u => ctdUnion.add(u));
}
console.log("union across all 40 traces - state features:", stateUnion.size, "/ 5 ->", Array.from(stateUnion).sort());
console.log("union across all 40 traces - CTD units:", ctdUnion.size, "/ 72");
