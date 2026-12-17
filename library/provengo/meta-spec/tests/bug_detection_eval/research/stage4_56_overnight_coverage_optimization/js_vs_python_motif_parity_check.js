// Stage 4.56: confirms the JS port (motifAPresent/motifBPresent/motifCPresent in
// motifs_extension.js) produces IDENTICAL verdicts to the Python originals
// (motif_a/b/c_*.py) on the full 58-trace Stage 4.55 candidate population.
"use strict";
const fs = require("fs");
const path = require("path");

const motifs = require("./motifs_extension_wrapper.js");

function main() {
    const pop = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "stage4_55_coverage_guided_ensemble_selection", "data", "candidate_population_mixed_58.json"), "utf8"));
    const groundTruth = JSON.parse(fs.readFileSync(path.join(__dirname, "data_python_motif_ground_truth.json"), "utf8"));
    let mismatches = [];
    pop.forEach((trace, i) => {
        const a = motifs.motifAPresent(trace);
        const b = motifs.motifBPresent(trace);
        const c = motifs.motifCPresent(trace);
        const gt = groundTruth[i];
        if (a !== gt.A) mismatches.push({ index: i, motif: "A", js: a, py: gt.A });
        if (b !== gt.B) mismatches.push({ index: i, motif: "B", js: b, py: gt.B });
        if (c !== gt.C) mismatches.push({ index: i, motif: "C", js: c, py: gt.C });
    });
    console.log("n_traces=" + pop.length, "mismatches=" + mismatches.length);
    if (mismatches.length) console.log(JSON.stringify(mismatches, null, 2));
    else console.log("JS motif ports match Python EXACTLY on all 58 traces x 3 motifs = 174 checks.");
}

main();
