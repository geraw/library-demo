const fs = require("fs");
const vm = require("vm");
const path = require("path");

const SRC = path.join(__dirname, "..", "..", "..", "ensemble-code.js");
const sandbox = { console };
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(SRC, "utf8"), sandbox, { filename: SRC });

const live = JSON.parse(fs.readFileSync(path.join(__dirname, "diag_slim_ws1b_final.json"), "utf8"));
const exported = JSON.parse(fs.readFileSync(path.join(__dirname, "exported_ws1b.json"), "utf8"));

console.log("live traces/events:", live.length, live.map(t => t.length));
console.log("exported traces/events:", exported.length, exported.map(t => t.length));

const liveScore = sandbox.ws1BalancedRankingFunction(live);
const exportedScore = sandbox.ws1BalancedRankingFunction(exported);
console.log("ws1BalancedRankingFunction(live, final pre-print dump) =", liveScore);
console.log("ws1BalancedRankingFunction(exported ensemble.json)     =", exportedScore);
console.log("CLI printed (from log): 1.250");
console.log("diff (exported - live):", exportedScore - liveScore);

const liveCtd = sandbox.ctdParameterCoverageDetails(live);
const expCtd = sandbox.ctdParameterCoverageDetails(exported);
console.log("\nlive CTD hit:", liveCtd.hit.size, "exported CTD hit:", expCtd.hit.size);
console.log("in exported not live:", [...expCtd.hit].filter(x => !liveCtd.hit.has(x)));
console.log("in live not exported:", [...liveCtd.hit].filter(x => !expCtd.hit.has(x)));

function slimEvent(e) {
  return { name: e.name, lib: e.data && e.data.lib, verb: e.data && e.data.verb, value: e.data && e.data.value,
    method: e.data && e.data.method, url: e.data && e.data.url, body: e.data && e.data.body, model: e.data && e.data.model };
}
// Direct per-trace, per-event textual diff (ignoring any huge fields already excluded).
let anyDiff = false;
for (let i = 0; i < Math.max(live.length, exported.length); i++) {
  const lt = (live[i] || []).map(slimEvent);
  const et = (exported[i] || []).map(slimEvent);
  for (let j = 0; j < Math.max(lt.length, et.length); j++) {
    const a = JSON.stringify(lt[j]);
    const b = JSON.stringify(et[j]);
    if (a !== b) {
      anyDiff = true;
      console.log(`\nDIFF at trace ${i} event ${j}:`);
      console.log("  live:    ", a);
      console.log("  exported:", b);
    }
  }
}
if (!anyDiff) console.log("\nNo event-level textual differences found between live and exported (after slimming).");
