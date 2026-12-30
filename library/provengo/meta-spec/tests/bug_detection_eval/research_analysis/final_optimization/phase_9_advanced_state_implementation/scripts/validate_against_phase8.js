// Phase 9 section 5: runs the new JS advanced_feature_evaluator on the IDENTICAL 162-pool-file /
// 955-trace corpus Phase 8's Python reachability_scan.py already scanned (file list taken
// verbatim from phase_8's own data/scan_full.json, so this is an apples-to-apples
// cross-implementation / cross-language consistency check, not a fresh independent scan).
//
// KNOWN PLATFORM LIMITATION (disclosed, not silently worked around): 6 of the 162 files, all
// under ranking_pilot_3fault/pools/track2_fault_relevant_raw/, are ~520-525MB each -- just over
// V8's maximum string length (~536,870,888 chars), so Node's fs.readFileSync(...,'utf8') cannot
// materialize them (Python has no such limit and parsed them fine in Phase 8). This is a Node-vs-
// Python tooling difference, not a feature-logic discrepancy. To still get a true apples-to-apples
// comparison, this script ALSO cross-checks against Phase 8's own data/per_trace_matrix.json
// (per-trace hit booleans for all 955 traces, produced by the SAME already-validated Python scan),
// restricted to exactly the 156 files Node can read -- so every comparison below is over an
// IDENTICAL trace set on both sides, with the exclusion explicit rather than hidden in a totals
// mismatch.
"use strict";
const fs = require("fs");
const path = require("path");

const EVAL_DIR = path.resolve(__dirname, "../../../../"); // .../bug_detection_eval
const PHASE8_DIR = path.resolve(EVAL_DIR, "research_analysis/final_optimization/phase_8_reachability_triage");
const { evaluateTrace, ADVANCED_FEATURES, LOOSE_FOR_REFERENCE_ONLY } = require("../src/advanced_feature_evaluator");

function normalize(rel) {
    return rel.split("/").join(path.sep).split("\\").join(path.sep);
}

function main() {
    const phase8Scan = JSON.parse(fs.readFileSync(path.join(PHASE8_DIR, "data/scan_full.json"), "utf8"));
    const phase8Matrix = JSON.parse(fs.readFileSync(path.join(PHASE8_DIR, "data/per_trace_matrix.json"), "utf8"));
    const fileList = phase8Scan.per_file_trace_counts.map((r) => r.file);

    const trackedFeatures = ADVANCED_FEATURES.concat([LOOSE_FOR_REFERENCE_ONLY]);

    const jsCounts = {}, jsPools = {};
    for (const f of trackedFeatures) { jsCounts[f] = 0; jsPools[f] = new Set(); }

    let filesScanned = 0;
    const filesFailed = [];
    let totalTraces = 0;
    const successfullyReadFiles = new Set();

    for (const rel of fileList) {
        const fp = path.join(EVAL_DIR, normalize(rel));
        let obj;
        try {
            obj = JSON.parse(fs.readFileSync(fp, "utf8"));
        } catch (e) {
            filesFailed.push({ file: rel, error: e.message });
            continue;
        }
        filesScanned++;
        successfullyReadFiles.add(rel);
        for (let i = 0; i < obj.length; i++) {
            totalTraces++;
            const hit = evaluateTrace(obj[i]);
            for (const f of trackedFeatures) {
                if (hit[f]) { jsCounts[f]++; jsPools[f].add(rel); }
            }
        }
    }

    // Restrict Phase 8's per-trace matrix to the identical set of files Node could read, so the
    // comparison below is over a truly identical trace set on both sides.
    const restrictedMatrix = phase8Matrix.filter((row) => successfullyReadFiles.has(row.file));
    const p8RestrictedCounts = {}, p8RestrictedPools = {};
    for (const f of trackedFeatures) { p8RestrictedCounts[f] = 0; p8RestrictedPools[f] = new Set(); }
    for (const row of restrictedMatrix) {
        for (const f of trackedFeatures) {
            if (row[f]) { p8RestrictedCounts[f]++; p8RestrictedPools[f].add(row.file); }
        }
    }

    const comparisonOnIdenticalCorpus = trackedFeatures.map((f) => {
        const mine = { trace_hits: jsCounts[f], distinct_pool_files: jsPools[f].size };
        const theirsRestricted = { trace_hits: p8RestrictedCounts[f], distinct_pool_files: p8RestrictedPools[f].size };
        const match = mine.trace_hits === theirsRestricted.trace_hits && mine.distinct_pool_files === theirsRestricted.distinct_pool_files;
        return { feature: f, js_result: mine, phase8_python_result_on_identical_corpus: theirsRestricted, match };
    });

    const comparisonOnFullPhase8Corpus = trackedFeatures.map((f) => ({
        feature: f,
        js_result_on_156_readable_files: { trace_hits: jsCounts[f], distinct_pool_files: jsPools[f].size },
        phase8_python_result_on_all_162_files: phase8Scan.results[f],
    }));

    const out = {
        files_in_phase8_corpus: fileList.length,
        files_js_could_read: filesScanned,
        files_js_could_not_read: filesFailed,
        traces_js_scanned: totalTraces,
        traces_in_full_phase8_corpus: phase8Scan.total_traces,
        known_platform_limitation: filesFailed.length > 0
            ? "Node fs.readFileSync utf8 string-length limit (~512MB) exceeded by the listed files; Python has no such limit. Not a feature-logic issue -- see comparison on the restricted identical corpus below for the real cross-implementation check."
            : null,
        comparison_on_IDENTICAL_corpus_both_tools_actually_processed: comparisonOnIdenticalCorpus,
        all_match_on_identical_corpus: comparisonOnIdenticalCorpus.every((c) => c.match),
        comparison_js_156_files_vs_phase8_full_162_files_for_reference_only: comparisonOnFullPhase8Corpus,
    };
    fs.writeFileSync(path.resolve(__dirname, "../data/validate_against_phase8_result.json"), JSON.stringify(out, null, 2));
    console.log(`files read by JS: ${filesScanned}/${fileList.length}; traces: ${totalTraces}`);
    console.log(`files JS could not read (platform limit): ${filesFailed.map((f) => f.file).join(", ") || "none"}`);
    console.log(`all_match_on_identical_corpus: ${out.all_match_on_identical_corpus}`);
    for (const c of comparisonOnIdenticalCorpus) {
        console.log(`  ${c.feature}: match=${c.match} js=${JSON.stringify(c.js_result)} py=${JSON.stringify(c.phase8_python_result_on_identical_corpus)}`);
    }
}
main();
