"use strict";
// Stage 1.6 approved score matrix. Selection reads trace content and saved
// observations only. Replay records are never loaded here.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const fo = path.resolve(__dirname, "../..");
const data = path.join(fo, "stage1_5_fresh_populations/data");
const read = file => JSON.parse(fs.readFileSync(file, "utf8"));
const source = path.resolve(fo, "../../../../ensemble-code.js");
const nativeNames = [
    "combinedCoverageFunctionV3", "ws1BalancedRankingFunction", "mink2RankingFunction",
    "mink3RankingFunction", "mink5RankingFunction", "iw2ProfileBRankingFunction",
    "hy2ProfileBLinearRankingFunction", "hy3ProfileALogRankingFunction"
];
const env = { bp: { EventSet: (name, contains) => ({ name, contains }) } };
vm.runInNewContext(fs.readFileSync(source, "utf8") + "\n;this.ranking = {" +
    [...nativeNames, "STATE_FEATURES", "CTD_UNIVERSE", "ctdParameterCoverageDetails",
        "pilotStateFeaturesHitByTrace", "PILOT_PROFILE_A", "PILOT_PROFILE_B"].join(",") + "};", env);
const ec = env.ranking;
const seven = require(path.resolve(fo, "../../real_fault_detection_sprint/src/seven_feature_evaluator.js"));
const advanced = require(path.join(fo, "phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js"));
const names = [...ec.STATE_FEATURES, ...seven.NEW_FEATURES, ...advanced.ADVANCED_FEATURES];
const O = [1,2,3,4,5], K = [4,5], T = names.map((_, i) => i + 1);
const additions = T.filter(i => !K.includes(i));
const advancedIds = T.slice(7);
const primary = new Set([1,2,3,4,5,6,7,8,10,15,20,24,70]);
const matched = new Set(Array.from({length:15}, (_, i) => i + 9));
const arms = [];
function add(id, description, options = {}) {
    if (id !== arms.length + 1) throw Error("Arm order");
    const tier = primary.has(id) ? 1 : matched.has(id) ? 2 : id >= 25 && id <= 69 ? 3 : 4;
    arms.push({ id, description, tier, ...options });
}
function rest(id, set, label, options = {}) {
    add(id, label, { set: [...set].sort((a,b) => a-b), architecture: "log",
        stateShare: .5, ...options });
}
nativeNames.forEach((name, i) => add(i + 1, name, { native: name, reference: 8 }));
const architectures = ["presence", "log", "min2", "min3", "min5"];
[O,K,T].forEach((set, s) => architectures.forEach((architecture, a) =>
    rest(9+s*5+a, set, ["O","K","T"][s] + " " + architecture, {
        architecture, reference: s ? 9+a : undefined, architectureReference: 10+s*5
    })));
add(24, "CTD only");
T.forEach(f => rest(24+f, [f], "singleton " + f, { reference:24 }));
additions.forEach((f,i) => rest(37+i, [...K,f], "core add " + f, { reference:15 }));
function leaveOut(set, start, reference) {
    set.forEach((f,i) => rest(start+i, set.filter(x => x !== f),
        "remove " + f + " from " + reference, { reference, fixedDenominator:set.length }));
}
leaveOut(O,47,10);
leaveOut(K,52,15);
leaveOut(T,54,20);
[[1,2],[6,7],[10,11],advancedIds].forEach((group,i) =>
    rest(66+i,[...K,...group],"core plus "+group.join(","), {
        reference:15, singles:group.map(f => 37 + additions.indexOf(f))
    }));
const profile = (set, letter) => set.map(f => f <= 5 ? ec["PILOT_PROFILE_" + letter][names[f-1]] : 1);
[[O,"A",10],[K,"A",15],[T,"A",20],[O,"B",10],[T,"B",20]].forEach(([set,letter,reference],i) =>
    rest(70+i,set,"Profile "+letter+" on "+reference,{ reference, weights:profile(set,letter) }));
T.forEach((f,i) => [.5,2].forEach((weight,j) =>
    rest(75+2*i+j,T,"weight "+f+" x "+weight,{ reference:20, weights:T.map(x => x===f ? weight : 1) })));
[K,T].forEach((set,i) => [.25,.75].forEach((share,j) =>
    rest(99+2*i+j,set,"State share "+share,{ reference:i ? 20 : 15, stateShare:share })));
add(103,"complementary",{ complementary:true,reference:104 });
add(104,"complementary control",{ complementary:false,reference:8 });

function combinations(size, count, start=0, prefix=[]) {
    if (prefix.length === count) return [prefix];
    const choices = [];
    for (let i=start; i<=size-(count-prefix.length); i++) {
        choices.push(...combinations(size,count,i+1,[...prefix,i]));
    }
    return choices;
}
const tuples = combinations(10,5);
const scoreParts = {
    presence: count => Number(count > 0),
    log: count => Math.log1p(count)/Math.log(6),
    min2: count => Math.min(count,2)/2,
    min3: count => Math.min(count,3)/3,
    min5: count => count/5
};
function term(counts, set, g, weights, denominator) {
    let weighted = 0, sum = 0;
    set.forEach((feature,i) => {
        const weight = weights ? weights[i] : 1;
        weighted += weight * g(counts[feature-1]);
        sum += weight;
    });
    return weighted/(denominator ?? sum);
}
function selection(scores) {
    const max = Math.max(...scores);
    const top = scores.map((s,i) => max-s<=1e-12 ? i : -1).filter(i => i>=0);
    const next = Math.max(...scores.filter(s => max-s>1e-12));
    return { indices:tuples[top[0]], score:max, ties:top.length,
        margin:Number.isFinite(next) ? max-next : null, tuple:top[0] };
}
function score(arm, row, diagnostic=false) {
    if (arm.native) return row.native[arm.id-1];
    if (arm.id===24) return 100*row.ctd;
    if (arm.id>=103) {
        const orig = term(row.markers,O,scoreParts.log,profile(O,"A"));
        return 100*(.3*row.ctd+(arm.complementary ?
            .5*orig+.2*term(row.counts,advancedIds,scoreParts.log) : .7*orig));
    }
    return 100*(arm.stateShare*term(row.counts,arm.set,scoreParts[arm.architecture],
        arm.weights,diagnostic ? arm.fixedDenominator : undefined)+(1-arm.stateShare)*row.ctd);
}
if (names.length!==12 || arms.length!==104 || tuples.length!==252) throw Error("Matrix size");
const pools = [];
for (let p=0; p<8; p++) {
    const traces = read(path.join(data,`pools_fresh/pool_${p}.json`));
    const first = read(path.join(data,`extraction/orig5_pool_${p}.json`)).per_trace;
    const other = read(path.join(data,`extraction/other7ctd_pool_${p}.json`)).per_trace;
    if ([traces,first,other].some(rows => rows.length!==10)) throw Error("Pool row count");
    const values = first.map((row,i) => {
        const f = {...row.original5,...other[i].two_additional_features,...other[i].advanced_features};
        const observed = names.map(name => f[name]);
        if (observed.some(v => typeof v!=="boolean")) throw Error("Missing feature");
        const liveExtra = seven.evaluateTrace(traces[i]);
        const liveAdvanced = advanced.evaluateTrace(traces[i]);
        if (names.slice(5,7).some(name => f[name]!==liveExtra[name]) ||
            names.slice(7).some(name => f[name]!==liveAdvanced[name])) throw Error("REST extraction mismatch");
        const units = other[i].ctd_units_hit;
        const live = ec.ctdParameterCoverageDetails([traces[i]]).hit;
        if (other[i].ctd_universe_size!==26 || units.length!==other[i].ctd_units_hit_count ||
            new Set(units).size!==live.size || units.some(unit => !ec.CTD_UNIVERSE.includes(unit) || !live.has(unit))) {
            throw Error("CTD extraction mismatch");
        }
        return observed;
    });
    const markers = traces.map(trace => ec.pilotStateFeaturesHitByTrace(trace));
    const records = tuples.map(indices => {
        const ensemble = indices.map(i => traces[i]);
        const ctd = new Set(indices.flatMap(i => other[i].ctd_units_hit)).size/26;
        const counts = names.map((_,f) => indices.filter(i => values[i][f]).length);
        const native = nativeNames.map(name => ec[name](ensemble));
        if (Math.abs(native[0]-native[1])>1e-12) throw Error("Native balanced alias mismatch");
        return { ctd, counts, native, markers:O.map(f => indices.filter(i => markers[i].has(names[f-1])).length) };
    });
    const selections = arms.map(arm => {
        const scores = records.map(row => score(arm,row));
        if (scores.some(s => !Number.isFinite(s))) throw Error("Nonfinite score");
        return { id:arm.id, ...selection(scores), scores,
            ...(arm.fixedDenominator ? { fixed:selection(records.map(row => score(arm,row,true))) } : {}) };
    });
    for (const s of selections) {
        const arm = arms[s.id-1];
        s.referenceScores = Object.fromEntries(
            [...new Set([arm.reference,arm.architectureReference,arm.id<=8 ? 1 : undefined,
                arm.id===70 ? 8 : undefined,...(arm.singles ?? [])].filter(Boolean))]
                .map(ref => [ref,s.scores[selections[ref-1].tuple]])
        );
        s.scoreAtOwnSelection = s.scores[s.tuple];
    }
    if (p===0) {
        const previous = read(path.join(data,"selections/pool_0/summary.json"));
        for (let i=0;i<8;i++) {
            if (JSON.stringify(previous[i].indices)!==JSON.stringify(selections[i].indices) ||
                Math.abs(previous[i].score-selections[i].score)>1e-10 ||
                previous[i].ties!==selections[i].ties) throw Error("Saved native baseline mismatch");
        }
    }
    for (const s of selections) delete s.scores;
    pools.push({ index:p, values, selections });
}
process.stdout.write(JSON.stringify({ names, arms, pools }));
