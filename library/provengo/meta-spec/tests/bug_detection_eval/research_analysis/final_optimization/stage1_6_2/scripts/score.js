"use strict";
// Score-only harness. Earlier scorer declarations are loaded without their
// CLI entry points, so historical pools, outputs, and rankers remain untouched.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createRequire } = require("node:module");
const { execFileSync } = require("node:child_process");
const stage = path.resolve(__dirname, "..");
const fo = path.dirname(stage);
const fresh = path.join(fo, "stage1_5_fresh_populations/data");
const read = file => JSON.parse(fs.readFileSync(file, "utf8"));

function loadDeclarations(file, boundary, expose) {
    const content = fs.readFileSync(file, "utf8");
    const end = content.indexOf(boundary);
    if (end < 0 || content.indexOf(boundary, end + boundary.length) >= 0) {
        throw Error("Entrypoint boundary changed in " + file);
    }
    const environment = { require: createRequire(file), __dirname: path.dirname(file), module: {} };
    vm.runInNewContext(content.slice(0, end) + "\nmodule.exports = " + expose, environment, { filename: file });
    return environment.module.exports;
}

const previous = loadDeclarations(path.join(fo, "stage1_6/scripts/select.js"),
    "if (names.length!==12 || arms.length!==104",
    "{ ec, names, O, K, T, arms, combinations, score, seven, advanced }");
const { ec, names, arms, combinations, score, seven, advanced } = previous;
const complement = loadDeclarations(path.join(fo, "corrected_ranking_state_optimization/scripts/select_new_candidate_formula.js"),
    "\nmain();", "{ loadEC, newCandidateScore }");
const compEC = complement.loadEC();
const extraNative = ["rankingFunction", "ctdParameterCoverageFunction"];
const env = { bp: { EventSet: (name, contains) => ({ name, contains }) } };
const source = path.resolve(fo, "../../../../ensemble-code.js");
vm.runInNewContext(fs.readFileSync(source, "utf8") + "\n;this.api = {" + extraNative.join(",") + "};", env);
const screening = require(path.resolve(fo,"../../../ranking_function_screening/ranking_functions.js"));
const sprint = require(path.resolve(fo,"../../real_fault_detection_sprint/src/experimental_ranking_functions.js"));
const mask = JSON.parse(execFileSync("python", ["-B",path.join(__dirname,"eligibility.py")], { encoding:"utf8" }));
const frozen = read(path.join(fo,"stage1_6/data/manifest.json"));
const oldArms = arms.map(arm => ({ id:"A"+arm.id, name:arm.description, family:"Stage 1.6", spec:arm }));
const extraArms = extraNative.map(name => ({ id:name, name, family:"Native control" }));
const archiveArms = screening.RANKING_FUNCTIONS.map(({id,name,params,formula}) =>
    ({ id:"Screen/"+id, name, params, formula, family:"Archived screening" }));
const sprintArms = Object.keys(sprint.EXPERIMENTAL_FUNCTIONS).map(name => ({ id:name, name, family:"Sprint State-only" }));
const methods = [...oldArms, ...extraArms, ...archiveArms, ...sprintArms];

function pick(rows, column) {
    const max = Math.max(...rows.map(r => r.scores[column]));
    const tied = rows.filter(r => max-r.scores[column] <= 1e-12);
    const second = Math.max(...rows.filter(r => max-r.scores[column]>1e-12).map(r => r.scores[column]));
    return { indices:tied[0].indices, score:max, tie_count:tied.length,
             next_distinct_margin:Number.isFinite(second) ? max-second : null,
             tied_indices:tied.map(r => r.indices) };
}

const pools = [];
for (let p=0;p<8;p++) {
    const poolPath=path.join(fresh,`pools_fresh/pool_${p}.json`);
    const pool=read(poolPath);
    const orig=read(path.join(fresh,`extraction/orig5_pool_${p}.json`)).per_trace;
    const rest=read(path.join(fresh,`extraction/other7ctd_pool_${p}.json`)).per_trace;
    const recreated=JSON.parse(execFileSync("python",["-B",
        path.join(fo,"stage1_5_fresh_populations/scripts/extract_original5_batch.py"),poolPath],{encoding:"utf8"}));
    const sevenRows=pool.map(trace => seven.evaluateTrace(trace));
    const markerRows=pool.map(trace=>[...ec.pilotStateFeaturesHitByTrace(trace)]);
    const values=pool.map((trace,i)=>{
        const earlier=orig[i].original5;
        const advancedNow=advanced.evaluateTrace(trace);
        const merged={...earlier,...rest[i].two_additional_features,...rest[i].advanced_features};
        if (names.slice(0,5).some(f=>earlier[f]!==recreated.per_trace[i].original5[f]) ||
            names.slice(5,7).some(f=>merged[f]!==sevenRows[i][f]) ||
            names.slice(7).some(f=>merged[f]!==advancedNow[f]) ||
            names.some(f=>typeof merged[f]!=="boolean")) throw Error("State extraction mismatch "+p+" "+i);
        const units=rest[i].ctd_units_hit;
        const actual=ec.ctdParameterCoverageDetails([trace]).hit;
        if (rest[i].ctd_universe_size!==26 || units.length!==actual.size ||
            new Set(units).size!==actual.size || units.some(u=>!actual.has(u))) throw Error("CTD extraction mismatch");
        return names.map(f=>merged[f]);
    });
    const all=combinations(pool.length,5).map(indices=>{
        const ensemble=indices.map(i=>pool[i]);
        const ctdUnits=[...new Set(indices.flatMap(i=>rest[i].ctd_units_hit))].sort();
        if (ec.ctdParameterCoverageDetails(ensemble).hit.size!==ctdUnits.length) throw Error("CTD union mismatch");
        const ctd=ctdUnits.length/26;
        const counts=names.map((_,j)=>indices.filter(i=>values[i][j]).length);
        const markers=names.slice(0,5).map(f=>indices.filter(i=>markerRows[i].includes(f)).length);
        const s=markers.filter(n=>n>0).length/5;
        const native=arms.slice(0,8).map(arm=>ec[arm.native](ensemble));
        const row={ctd,counts,markers,native};
        const core=arms.map(arm=>score(arm,row));
        const direct=complement.newCandidateScore(compEC,pool,indices);
        if (Math.abs(direct-core[102])>1e-10) throw Error("Complementary implementation mismatch");
        core[102]=direct;
        const observation={stateCoveragePct:100*s,ctdCoveragePct:100*ctd,
            perFeatureTraceCount:Object.fromEntries(names.slice(0,5).map((f,i)=>[f,markers[i]]))};
        const scores=[...core,...extraNative.map(f=>env.api[f](ensemble)),
            ...screening.RANKING_FUNCTIONS.map(f=>f.fn(observation)),
            ...Object.values(sprint.EXPERIMENTAL_FUNCTIONS).map(fn=>fn(ensemble))];
        if (scores.some(x=>!Number.isFinite(x))) throw Error("Non-finite rank");
        return { indices, state_counts:counts, native_counts:markers, ctd_units:ctdUnits,
            state_coverage:s, research_state_coverage:counts.filter(n=>n>0).length/12,
            ctd_coverage:ctd, scores };
    });
    const eligible=new Set(mask.pools[p].included);
    const candidates=all.filter(row=>row.indices.every(i=>eligible.has(i)));
    const winners=methods.map((_,i)=>pick(candidates,i));
    const unmasked=methods.map((_,i)=>pick(all,i));
    arms.forEach((arm,i)=>{
        const saved=frozen.matrix.pools[p].selections[i];
        const now=unmasked[i];
        if (JSON.stringify(now.indices)!==JSON.stringify(saved.indices) || now.tie_count!==saved.ties ||
            Math.abs(now.score-saved.score)>1e-10) throw Error("Frozen unmasked score/selection differs: "+p+"/"+arm.id);
    });
    pools.push({ index:p, mask:mask.pools[p], values, markerRows, sevenRows,
        per_trace_ctd:rest.map(row=>row.ctd_units_hit), winners, unmasked, candidates });
}
const result={ mask_version:mask.version, census:mask.census, features:names, seven_features:seven.SEVEN_FEATURES,
    methods, pools };
fs.mkdirSync(path.join(stage,"data"),{recursive:true});
fs.writeFileSync(path.join(stage,"data/ensemble_scores.json"),JSON.stringify(result),{flag:"wx"});
console.log(JSON.stringify({methods:methods.length,candidates:pools.map(p=>p.candidates.length),
    frozen_baseline_matches:8*104}));
