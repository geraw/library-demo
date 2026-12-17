"""Read-only survey of the real ReplayCache + raw preflight_records + the 4 LATER_CAMPAIGN_DIRS.
Does NOT import anything that launches replays. Does NOT modify any file it reads.
Writes only under research/stage4_diagnosis/data/.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from collections import defaultdict, Counter

CACHE_SCRIPTS = Path(
    r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval"
    r"\research_analysis\final_optimization\stage1_4_cache_infrastructure\scripts"
)
sys.path.insert(0, str(CACHE_SCRIPTS))
import replay_cache  # noqa: E402  (read-only import, not edited)
import replay_protocol as rp  # noqa: E402

OUT_DIR = Path(r"C:\Users\layan\library-demo\research\stage4_diagnosis\data")

FO = CACHE_SCRIPTS.parents[1]  # final_optimization


def tag_tier(fiv: str) -> str:
    if fiv == rp.EVALUATOR_VERSION:
        return "TIER1_current_evaluator_version_exact_match"
    if fiv == "v4_14fault_plus_b3":
        return "TIER2_legacy_v4_tag_pre_evidence2"
    if fiv == "phase6_legacy_10fault_untagged":
        return "TIER3_phase6_10fault_legacy"
    return f"TIER_UNKNOWN:{fiv}"


def main():
    cache = replay_cache.ReplayCache()
    summary = {
        "total_entries": len(cache.entries),
        "total_invalid": len(cache.invalid),
        "by_tier": Counter(),
        "by_tier_and_evidence_shape": Counter(),
    }
    per_entry = []
    pool_ids_seen_by_tier = defaultdict(set)

    for ck, rec in cache.entries.items():
        fiv = rec.get("fault_inventory_version")
        tier = tag_tier(fiv)
        has_fault_evidence = isinstance(rec.get("fault_evidence"), dict) and len(rec.get("fault_evidence", {})) > 0
        has_trace_counts = False
        has_diag = False
        if has_fault_evidence:
            for fv in rec["fault_evidence"].values():
                if isinstance(fv, dict) and "trace_status_counts" in fv:
                    has_trace_counts = True
                    break
        if "replay_diagnostics" in rec:
            has_diag = True
        shape = f"fault_evidence={has_fault_evidence};trace_counts={has_trace_counts};diag={has_diag}"
        summary["by_tier"][tier] += 1
        summary["by_tier_and_evidence_shape"][f"{tier}|{shape}"] += 1
        pool_ids_seen_by_tier[tier].add(rec.get("pool_id"))
        per_entry.append({
            "canonical_key": ck,
            "tier": tier,
            "fault_inventory_version": fiv,
            "pool_id": rec.get("pool_id"),
            "indices": rec.get("indices"),
            "status_by_fault": rec.get("status_by_fault"),
            "fault_evidence": rec.get("fault_evidence"),
            "replay_diagnostics": rec.get("replay_diagnostics"),
            "source": rec.get("source"),
            "compatible_with_current_pipeline_FLAG": rec.get("compatible_with_current_pipeline"),
        })

    # Also raw-scan preflight_records directly (NOT all are reachable via cache.entries,
    # since __init__ never globs preflight_records/ -- only .get() does, by exact key).
    preflight_dir = CACHE_SCRIPTS.parent / "data" / "preflight_records"
    raw_preflight = []
    if preflight_dir.exists():
        for fp in sorted(preflight_dir.glob("*.json")):
            try:
                d = json.loads(fp.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            fiv = d.get("fault_inventory_version")
            raw_preflight.append({
                "file": fp.name,
                "fault_inventory_version": fiv,
                "tier": tag_tier(fiv),
                "pool_id": d.get("pool_id"),
                "indices": d.get("indices"),
                "has_fault_evidence": isinstance(d.get("fault_evidence"), dict),
                "has_replay_diagnostics": "replay_diagnostics" in d,
                "passes_valid_result": rp.valid_result(d, d.get("indices") or [], reusable=False) if d.get("indices") else False,
            })

    out = {
        "cache_stats_self_reported": cache.stats(),
        "summary_by_tier": dict(summary["by_tier"]),
        "summary_by_tier_and_shape": dict(summary["by_tier_and_evidence_shape"]),
        "pool_ids_seen_by_tier": {k: sorted(v) for k, v in pool_ids_seen_by_tier.items()},
        "raw_preflight_records": raw_preflight,
        "EVALUATOR_VERSION_constant": rp.EVALUATOR_VERSION,
    }
    (OUT_DIR / "evidence_survey.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    (OUT_DIR / "all_cache_entries_raw.json").write_text(json.dumps(per_entry, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=2, default=str)[:4000])


if __name__ == "__main__":
    main()
