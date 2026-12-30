"use strict";
// Only load the frozen scorer declarations. Its CLI entry point is excluded.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createHash } = require("node:crypto");
const { createRequire } = require("node:module");
const { execFileSync } = require("node:child_process");

const stage = path.resolve(__dirname, "..");
const fo = path.dirname(stage);
const data = path.join(stage, "data");
const read = file => JSON.parse(fs.readFileSync(file, "utf8"));
const source = path.join(fo, "stage1_6/scripts/select.js");
const code = fs.readFileSync(source, "utf8");
const boundary = "if (names.length!==12 || arms.length!==104";
const end = code.indexOf(boundary);
if (end < 0 || code.indexOf(boundary, end + 1) >= 0) throw Error("Frozen source boundary changed");
const environment = { require: createRequire(source), __dirname: path.dirname(source), module: {} };
vm.runInNewContext(code.slice(0, end) +
    "\nmodule.exports = { ec, names, arms, combinations, score, seven, advanced };",
    environment, { filename: source });
const { ec, names, arms, combinations, score, seven, advanced } = environment.module.exports;
const ids = [15, 10, 41, 42, 44, 43, 45];
const sets = [[4, 5], [1, 2, 3, 4, 5], [4, 5, 7], [4, 5, 8], [4, 5, 10], [4, 5, 9], [4, 5, 11]];
const selectedArms = ids.map((id, i) => {
    const arm = arms[id - 1];
    if (arm.id !== id || JSON.stringify(arm.set) !== JSON.stringify(sets[i]) ||
        arm.architecture !== "log" || arm.stateShare !== 0.5 || arm.weights) {
        throw Error("Frozen arm changed: A" + id);
    }
    return arm;
});
const extractor = path.join(fo, "stage1_5_fresh_populations/scripts/extract_original5_batch.py");
const population = read(path.join(data, "population_manifest.json"));
const pools = population.pools.map(pool => {
    const file = path.join(data, "pools", pool.file);
    if (createHash("sha256").update(fs.readFileSync(file)).digest("hex") !== pool.pool_sha256) {
        throw Error("Frozen pool hash mismatch");
    }
    const traces = read(file);
    if (traces.length !== 10) throw Error("Wrong pool size");
    const original = JSON.parse(execFileSync("python", ["-B", extractor, file], { encoding: "utf8" }));
    const features = traces.map((trace, i) => {
        const values = { ...seven.evaluateTrace(trace), ...original.per_trace[i].original5,
            ...advanced.evaluateTrace(trace) };
        if (names.some(name => typeof values[name] !== "boolean")) throw Error("Missing State value");
        return names.map(name => values[name]);
    });
    const ctd = traces.map(trace => ec.ctdParameterCoverageDetails([trace]).hit);
    const candidates = combinations(10, 5).map(indices => {
        const counts = names.map((_, i) => indices.filter(j => features[j][i]).length);
        const units = [...new Set(indices.flatMap(i => [...ctd[i]]))].sort();
        const direct = ec.ctdParameterCoverageDetails(indices.map(i => traces[i])).hit;
        if (units.length !== direct.size || units.some(unit => !direct.has(unit))) {
            throw Error("CTD mismatch");
        }
        const row = { counts, ctd: units.length / 26 };
        const scores = selectedArms.map(arm => score(arm, row));
        if (scores.some(value => !Number.isFinite(value))) throw Error("Non-finite score");
        return { indices, state_counts: counts, ctd_units: units, scores };
    });
    if (candidates.length !== 252) throw Error("Wrong candidate count");
    const winners = {};
    for (let i = 0; i < ids.length; i++) {
        const score = Math.max(...candidates.map(row => row.scores[i]));
        const maxima = candidates.filter(row => score - row.scores[i] <= 1e-12);
        winners["A" + ids[i]] = { indices: maxima[0].indices, score, selected_score: maxima[0].scores[i],
            tie_count: maxima.length, tied_indices: maxima.map(row => row.indices) };
    }
    const pairs = {};
    for (let i = 0; i < ids.length; i++) {
        const a = "A" + ids[i];
        for (let j = i + 1; j < ids.length; j++) {
            const b = "A" + ids[j];
            pairs[a + "/" + b] = winners[a].indices.filter(slot => winners[b].indices.includes(slot)).length;
        }
    }
    return { pool_id: pool.pool_id, pool_sha256: pool.pool_sha256, winners, selected_slot_overlap: pairs,
        candidates };
});
fs.writeFileSync(path.join(data, "scores.json"), JSON.stringify({ ids, names, pools }), { flag: "wx" });
