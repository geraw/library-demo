"""Step 2+3: build the largest defensible trace x fault evidence picture from EXISTING
cached/preflight evaluation results only. No new replays. Read-only against ReplayCache /
replay_protocol. Writes only under research/stage4_diagnosis/data/.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from collections import defaultdict
from itertools import combinations

CACHE_SCRIPTS = Path(
    r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval"
    r"\research_analysis\final_optimization\stage1_4_cache_infrastructure\scripts"
)
sys.path.insert(0, str(CACHE_SCRIPTS))
import replay_cache  # noqa: E402
import replay_protocol as rp  # noqa: E402

OUT_DIR = Path(r"C:\Users\layan\library-demo\research\stage4_diagnosis\data")
FAULTS_14 = sorted(rp.FAULT_IDS - {"C2"})  # the scored denominator


def production_pool_id(pid: str) -> bool:
    # The real production pool identity is bare "pool_N" (confirmed via
    # overnight_research_campaign/data/ctd_only_eval/pool_N.json path match for the TIER2 set).
    import re
    return bool(re.fullmatch(r"pool_(\d{1,2})", pid or ""))


def classify_evidence_from_ensemble_verdict(fault_status: str):
    """What we can infer about EACH of the 5 traces in an ensemble from a bare ensemble-level
    verdict (no trace_status_counts, no replay_diagnostics) -- derived purely from summarize_counts'
    own documented priority order (replay_protocol.py), not guessed."""
    if fault_status == "DETECTED":
        return "AT_LEAST_ONE_OF_5_DETECTED_unknown_which"
    if fault_status == "NOT_APPLICABLE":
        return "ALL_5_CONFIRMED_NOT_APPLICABLE"
    if fault_status == "NOT_DETECTED":
        return "ALL_5_IN_{NOT_DETECTED,NOT_APPLICABLE}_split_unknown"
    # ORACLE_ERROR / REPLAY_ERROR / NOT_EVALUATED: weakest -- only know no DETECTED present.
    return f"NO_DETECTED_present_but_{fault_status}_somewhere_rest_unknown"


def main():
    cache = replay_cache.ReplayCache()

    tier2_by_pool = defaultdict(list)   # pool_id -> list of entries (fault_inventory_version == "v4_14fault_plus_b3")
    tier3_by_pool = defaultdict(list)   # phase6 legacy, 10-fault, separate/unconfirmed pool lineage

    for rec in cache.entries.values():
        fiv = rec.get("fault_inventory_version")
        pid = rec.get("pool_id")
        if fiv == "v4_14fault_plus_b3":
            tier2_by_pool[pid].append(rec)
        elif fiv == "phase6_legacy_10fault_untagged":
            tier3_by_pool[pid].append(rec)

    # ---- raw preflight_records (TIER1, strict contract, true EVALUATOR_VERSION match) ----
    preflight_dir = CACHE_SCRIPTS.parent / "data" / "preflight_records"
    tier1_by_pool = defaultdict(list)
    for fp in sorted(preflight_dir.glob("*.json")):
        try:
            d = json.loads(fp.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if d.get("fault_inventory_version") == rp.EVALUATOR_VERSION:
            tier1_by_pool[d.get("pool_id")].append({**d, "_source_file": fp.name})

    # ================= TIER2: the 12 real production pools (pool_0..pool_11) =================
    report_lines = []
    report_lines.append("# Stage 4 -- Ceiling analysis from EXISTING evidence only (no new replays)\n")
    report_lines.append(
        "Every number below is derived strictly from already-computed, already-cached ensemble "
        "evaluations found on disk. **No pool below has a complete per-trace x per-fault matrix** "
        "-- the cache format (`replay_protocol.py`) stores ensemble-level verdicts, and for the real "
        "production pools (TIER2 below) it stores *only* the ensemble verdict, with no "
        "`trace_status_counts` and no `replay_diagnostics` at all (verified empirically: 0 of the "
        "131 `ReplayCache.entries` and 0 of the 12 valid TIER1 preflight records carry "
        "`replay_diagnostics`; only the 12 TIER1 preflight records carry `trace_status_counts`, and "
        "none of those 12 are production pools). Exhaustive 252-subset (`C(10,5)`) ceiling "
        "computation is therefore **not possible** for any pool with current evidence -- only "
        "lower bounds from the specific ensembles that were actually evaluated.\n"
    )

    report_lines.append("## IMPORTANT caveat on this entire TIER2 dataset\n")
    report_lines.append(
        "All 53 entries below are tagged `fault_inventory_version = \"v4_14fault_plus_b3\"` "
        "(missing the `_evidence_2` suffix). The live `EVALUATOR_VERSION` constant in "
        "`replay_protocol.py` is `\"v4_14fault_plus_b3_evidence_2\"`. Because `valid_result()` "
        "requires an **exact string match**, every one of these 53 entries **fails** "
        "`valid_result()` under the current strict contract -- despite `ReplayCache`'s own "
        "`_load_later_campaigns()` marking them `compatible_with_current_pipeline: True` "
        "(`replay_cache.py` line 151: `fiv == \"v4_14fault_plus_b3\"`, a hardcoded string that was "
        "never updated when `EVALUATOR_VERSION` gained its `_evidence_2` suffix). This is reported "
        "as a finding, not repaired (out of scope). Per the Stage 4 hard rule "
        "(\"do not combine incompatible historical results without explicitly establishing "
        "compatibility\"), this dataset is used below ONLY as **separately labeled, lower-trust "
        "evidence** -- not merged with any current-schema result, and every number is a **lower "
        "bound**, never a confirmed ceiling.\n"
    )

    pool_summaries = {}
    for pid in sorted(tier2_by_pool, key=lambda p: (len(p), p)):
        if not production_pool_id(pid):
            continue
        entries = tier2_by_pool[pid]
        union_detected = set()
        all_tested_indices = set()
        per_fault_evidence = defaultdict(list)
        for e in entries:
            idxs = tuple(e["indices"])
            all_tested_indices.update(idxs)
            sbf = e["status_by_fault"]
            for f in FAULTS_14:
                st = sbf.get(f, "NOT_EVALUATED")
                per_fault_evidence[f].append({"indices": idxs, "status": st,
                                               "per_trace_inference": classify_evidence_from_ensemble_verdict(st)})
                if st == "DETECTED":
                    union_detected.add(f)
        confirmed_not_applicable_everywhere = [
            f for f in FAULTS_14
            if all(v["status"] == "NOT_APPLICABLE" for v in per_fault_evidence[f])
        ]
        best_single_ensemble = max(
            (sum(1 for f in FAULTS_14 if e["status_by_fault"].get(f) == "DETECTED") for e in entries),
            default=0,
        )
        pool_summaries[pid] = {
            "num_ensembles_tested": len(entries),
            "num_distinct_trace_slots_touched": len(all_tested_indices),
            "trace_slots_touched": sorted(all_tested_indices),
            "union_of_confirmed_DETECTED_faults_LOWER_BOUND": sorted(union_detected),
            "union_count_out_of_14_LOWER_BOUND": len(union_detected),
            "best_single_tested_5trace_ensemble_detected_count_LOWER_BOUND": best_single_ensemble,
            "faults_NOT_APPLICABLE_in_every_tested_ensemble_for_this_pool": confirmed_not_applicable_everywhere,
            "per_fault_raw_evidence": {f: per_fault_evidence[f] for f in FAULTS_14},
        }

        report_lines.append(f"## Pool `{pid}` (TIER2, production pool, {len(entries)} ensembles tested "
                             f"of 252 possible)\n")
        report_lines.append(
            f"- Distinct trace slots touched by any tested ensemble: {sorted(all_tested_indices)} "
            f"({len(all_tested_indices)}/10)\n"
            f"- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across "
            f"all tested ensembles: {sorted(union_detected)} ({len(union_detected)}/14)\n"
            f"- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: "
            f"{best_single_ensemble}/14\n"
            f"- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of "
            f"pool-wide inapplicability, since most 5-subsets were never tested): "
            f"{confirmed_not_applicable_everywhere}\n"
            f"- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only "
            f"{len(entries)}/252 subsets have any evidence at all, and even those carry only an "
            f"ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix "
            f"needed for true exhaustive enumeration does not exist.\n"
            f"- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly "
            f"(requires per-trace attribution we do not have); the loosest valid upper bound is "
            f"`min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible "
            f"for which detections inside that set is unknown.\n"
            f"- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- "
            f"there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for "
            f"a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: "
            f"any oracle-optimal subset is a retrospective diagnostic ceiling using known fault "
            f"outcomes only, and must never be presented as a deployable ranking function.)\n\n"
        )

    # ================= TIER1: 6 non-production pools with real trace_status_counts =================
    report_lines.append("\n---\n\n# TIER1 -- strict-contract-valid preflight records "
                         "(`fault_inventory_version` EXACTLY matches current `EVALUATOR_VERSION`)\n")
    report_lines.append(
        "These 12 records are the ONLY evidence anywhere in the repo that passes `valid_result()` "
        "under the current strict contract. **None of them are the real production pools** "
        "(`pool_0`..`pool_11`) -- they cover `stage1_6_13_natural_pool_{01,07,08,11}`, "
        "`stage2_9_batch_03_d120`, and `stage3_0_batch_06_d120`: trace-generation-experiment pools "
        "from those specific stages, a different substrate entirely. They DO carry real "
        "`trace_status_counts` (how many of the 5 traces landed in each status, per fault) but "
        "still **no `replay_diagnostics`** (no fault here maps a status to a specific trace -- "
        "confirmed empirically, 0/12 have it). So even here, per-trace identity is unrecoverable; "
        "only the per-ensemble count distribution is real.\n"
    )
    tier1_summaries = {}
    for pid, entries in sorted(tier1_by_pool.items()):
        tier1_summaries[pid] = []
        report_lines.append(f"\n## Pool `{pid}` (TIER1, {len(entries)} ensemble(s) tested)\n")
        for e in entries:
            idxs = e["indices"]
            fe = e.get("fault_evidence", {})
            detected_faults = [f for f in FAULTS_14 if e["status_by_fault"].get(f) == "DETECTED"]
            row = {"indices": idxs, "source_file": e["_source_file"],
                   "detected_faults": detected_faults,
                   "detected_count_out_of_14": len(detected_faults),
                   "trace_status_counts_by_fault": {f: fe.get(f, {}).get("trace_status_counts") for f in FAULTS_14}}
            tier1_summaries[pid].append(row)
            report_lines.append(
                f"- indices={idxs}: detected {len(detected_faults)}/14 ({detected_faults}); "
                f"source={e['_source_file']}\n"
            )

    (OUT_DIR / "ceiling_analysis.md").write_text("".join(report_lines), encoding="utf-8")
    (OUT_DIR / "tier2_production_pool_summaries.json").write_text(
        json.dumps(pool_summaries, indent=2, default=str), encoding="utf-8")
    (OUT_DIR / "tier1_strict_pool_summaries.json").write_text(
        json.dumps(tier1_summaries, indent=2, default=str), encoding="utf-8")

    # ---------------- matrix coverage summary (answers "how complete is the matrix") ----------------
    coverage = {
        "production_pools_pool_0_to_11": {
            "total_possible_cells": 12 * 10 * 14,
            "cells_with_true_per_trace_identity_evidence": 0,
            "cells_with_ensemble_aggregate_only_evidence": 0,  # TIER2 has NO aggregate either, verdict-only
            "cells_with_ensemble_VERDICT_ONLY_evidence": sum(
                len(v["trace_slots_touched"]) * 14 if False else 0 for v in pool_summaries.values()
            ),
            "note": (
                "TIER2 production-pool evidence is ensemble-verdict-only (not even an aggregate "
                "trace_status_count), so no cell in the strict 12x10x14 trace-level matrix has a "
                "direct per-trace value. What exists instead is per-(pool,tested-5-subset,fault) "
                "verdicts: " + str(sum(e["num_ensembles_tested"] for e in pool_summaries.values()))
                + " ensemble-level data points across " + str(len(pool_summaries)) + " pools, "
                "each covering 14 faults = "
                + str(sum(e["num_ensembles_tested"] for e in pool_summaries.values()) * 14)
                + " (ensemble, fault) verdicts total, out of 252*12*14 = "
                + str(252 * 12 * 14) + " possible (ensemble, fault) cells."
            ),
        },
        "tier1_non_production_pools": {
            "pools": sorted(tier1_summaries.keys()),
            "ensembles_with_real_trace_status_counts": sum(len(v) for v in tier1_summaries.values()),
            "note": "Aggregate trace_status_counts exist here (real counts, not just a verdict), "
                    "but no per-trace identity (no replay_diagnostics) in any of them.",
        },
        "replay_diagnostics_found_anywhere": 0,
        "conclusion": (
            "A true trace x fault matrix (one row per trace, one column per fault, real identity-"
            "linked cells) could not be built for ANY pool from existing evidence. The schema "
            "supports it (replay_diagnostics / valid_diagnostics in replay_protocol.py) but no "
            "stored result file anywhere in the repo (131 ReplayCache entries + 49 preflight_records "
            "+ full_15_fault_reassessment/data's regression/select files) actually populates it."
        ),
    }
    (OUT_DIR / "matrix_coverage_summary.json").write_text(json.dumps(coverage, indent=2), encoding="utf-8")

    # Minimal trace_fault_matrix.json per the original spec, honestly reflecting the above.
    matrix = {
        "schema_note": "No true per-trace matrix exists in current evidence; see matrix_coverage_summary.json. "
                        "This file instead records, per pool, per fault, the inference legitimately derivable "
                        "from each tested ensemble's bare verdict (see classify_evidence_from_ensemble_verdict).",
        "tier2_production_pools": pool_summaries,
        "tier1_non_production_pools": tier1_summaries,
    }
    (OUT_DIR / "trace_fault_matrix.json").write_text(json.dumps(matrix, indent=2, default=str), encoding="utf-8")

    print("WROTE:", OUT_DIR / "ceiling_analysis.md")
    print("WROTE:", OUT_DIR / "matrix_coverage_summary.json")
    print("WROTE:", OUT_DIR / "trace_fault_matrix.json")
    print()
    print("=== quick pool summary ===")
    for pid, s in pool_summaries.items():
        print(pid, "ensembles=", s["num_ensembles_tested"], "union_lb=", s["union_count_out_of_14_LOWER_BOUND"],
              "best_single_lb=", s["best_single_tested_5trace_ensemble_detected_count_LOWER_BOUND"])


if __name__ == "__main__":
    main()
