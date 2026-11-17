const fs = require("fs");
const vm = require("vm");
const path = require("path");

const SRC = path.join(__dirname, "..", "..", "..", "ensemble-code.js");
const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });
vm.runInContext("var STATE_FEATURES_EXPORTED = STATE_FEATURES;", sandbox);

// --- The LIVE in-memory ensemble, exactly as dumped from inside the Rhino ranking function call ---
const liveEnsemble = JSON.parse(fs.readFileSync(path.join(__dirname, "diag_slim_ws1.json"), "utf8"));
console.log("=== LIVE (in-memory, dumped from inside the ranking function call) ===");
console.log("traces:", liveEnsemble.length, "events/trace:", liveEnsemble.map(t => t.length));
const liveScore = sandbox.ws1BalancedRankingFunction(liveEnsemble);
console.log("ws1BalancedRankingFunction(live) =", liveScore);
const liveCtd = sandbox.ctdParameterCoverageDetails(liveEnsemble);
console.log("live CTD hit:", liveCtd.hit.size, "outsideUniverse:", Array.from(liveCtd.outsideUniverse));
const liveState = new Set();
for (const t of liveEnsemble) for (const e of t) if (e.lib === "Ctrl" && e.verb === "marker") liveState.add(e.value);
console.log("live state markers found (Ctrl/marker events):", liveState.size, Array.from(liveState));

// --- The EXPORTED ensemble.json, same run, same ensemble ---
const exported = JSON.parse(fs.readFileSync(path.join(__dirname, "exported_ws1.json"), "utf8"));
console.log("\n=== EXPORTED (ensemble.json written to disk) ===");
console.log("traces:", exported.length, "events/trace:", exported.map(t => t.length));
const exportedScore = sandbox.ws1BalancedRankingFunction(exported);
console.log("ws1BalancedRankingFunction(exported) =", exportedScore);
const exportedCtd = sandbox.ctdParameterCoverageDetails(exported);
console.log("exported CTD hit:", exportedCtd.hit.size, "outsideUniverse:", Array.from(exportedCtd.outsideUniverse));

console.log("\n=== DIFF ===");
console.log("score diff (exported - live):", exportedScore - liveScore);
console.log("CTD hit set diff (in exported, not in live):", [...exportedCtd.hit].filter(x => !liveCtd.hit.has(x)));
console.log("CTD hit set diff (in live, not in exported):", [...liveCtd.hit].filter(x => !exportedCtd.hit.has(x)));

// --- Direct event-by-event structural comparison (slim fields only) ---
function slim(e) {
  return { name: e.name, lib: e.data && e.data.lib, verb: e.data && e.data.verb, value: e.data && e.data.value,
    method: e.data && e.data.method, url: e.data && e.data.url, body: e.data && e.data.body, model: e.data && e.data.model };
}
console.log("\n=== EXPORTED, slimmed (for direct textual diff against diag_slim_ws1.json) ===");
const exportedSlim = exported.map(t => t.map(slim));
fs.writeFileSync(path.join(__dirname, "exported_slim_ws1.json"), JSON.stringify(exportedSlim));
console.log("wrote exported_slim_ws1.json - diff it against diag_slim_ws1.json directly.");
