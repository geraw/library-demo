"""
Phase 22 -- final pre-registered confirmatory experiment.

Reuses, UNMODIFIED, by import (never copied/reimplemented):
  - ../mutation_pilot/replay_driver.py (reset_sut, replay_full_trace, load_trace)
  - ../phase14b_features/phase14b_verifier.py (SUSPICIOUS_FEATURES, BASIC_FEATURES, replay_trace)
  - ../phase14b_features/common_selection.py (select_by_feature_set, generic_L_vector,
    count_ties_at_top, all_ensembles)

Same run_one()/classify() scheme as ../phase15_evaluation/run_phase15_evaluation.py
(itself reused from ../mutation_pilot/run_phase10b_batch.py), for consistency.

PRIMARY metric: C3 only (single independent, non-saturated defect family per Phase
18/19/20/21's feasibility-gate findings). SECONDARY: cardinality-matched Suspicious-5
(the 5 "retained_unchanged" suspicious features) vs Basic-5 (same as primary basic set).

Pools are the unit of replication. One batch, no retries, per Phase 21's pre-registered
stopping rule.
"""
import itertools
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))
sys.path.insert(0, os.path.join(HERE, "..", "phase14b_features"))

from replay_driver import load_trace, reset_sut, replay_full_trace, ResetFailedError, UnmappedIdError, UnsupportedEventError  # noqa: E402
import phase14b_verifier as pv  # noqa: E402
import common_selection as cs  # noqa: E402

REFERENCE_URL = "http://127.0.0.1:23250"
C3_MUTANT_URL = "http://127.0.0.1:23260"

# Secondary cardinality-matched comparison: the 5 suspicious features tagged
# "status": "retained_unchanged" in canonical_feature_specs.json (deterministic,
# mutation-blind, pre-existing categorical property -- not chosen now).
SUSPICIOUS_5 = [
    "LOAN_BLOCKED_VIA_USER_ONLY",
    "LOAN_BLOCKED_VIA_BOOK_ONLY",
    "LOAN_BLOCKED_VIA_BOTH",
    "BOOK_LOANED_WITH_ACTIVE_HOLD",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
]

POOLS_DIR = os.path.join(HERE, "fresh_pools")
TRACES_PER_POOL = 10
ENSEMBLE_SIZE = 5
NUM_POOLS = 10


def run_one(base_url, events):
    try:
        reset_status = reset_sut(base_url)
    except ResetFailedError as e:
        return {"ok": False, "stage": "reset", "error": str(e)}

    aborted_unmapped_id = None
    try:
        log, id_map, checks = replay_full_trace(events, base_url)
    except (UnmappedIdError, UnsupportedEventError) as e:
        log = getattr(e, "partial_log", None)
        checks = getattr(e, "partial_checks", None)
        if log is None or checks is None:
            return {"ok": False, "stage": "replay", "error": str(e)}
        aborted_unmapped_id = str(e)

    mismatches = [
        {"index": c.index, "method": c.method, "url": c.url, "expected": c.expected_codes, "actual": c.actual_status}
        for c in checks if c.match is False
    ]
    infra_failures = [
        {"index": c.index, "method": c.method, "url": c.url}
        for c in checks if c.match is None
    ]
    return {
        "ok": True,
        "reset_status": reset_status,
        "total_events": len(events),
        "mismatches": mismatches,
        "infra_failures": infra_failures,
        "aborted_unmapped_id": aborted_unmapped_id,
    }


def classify(reference_result, mutant_result):
    ref_valid = reference_result["ok"] and not reference_result["mismatches"] and not reference_result["infra_failures"]
    if not ref_valid:
        return "INVALID_BASELINE"
    if not mutant_result["ok"]:
        return "INCONCLUSIVE"
    if mutant_result["mismatches"]:
        return "DETECTED"
    if mutant_result.get("aborted_unmapped_id"):
        return "INCONCLUSIVE"
    if mutant_result["infra_failures"]:
        return "INCONCLUSIVE"
    return "NOT_DETECTED"


def sha256_of_trace(events):
    import hashlib
    return hashlib.sha256(json.dumps(events, sort_keys=True).encode("utf-8")).hexdigest()


class TraceRec:
    __slots__ = ("trace_index", "features_gt", "c3_detected", "sha256")

    def __init__(self, trace_index, features_gt, c3_detected, sha256):
        self.trace_index = trace_index
        self.features_gt = features_gt
        self.c3_detected = c3_detected
        self.sha256 = sha256


def process_pool(pool_id, path):
    events_list = [load_trace(path, i) for i in range(TRACES_PER_POOL)]
    hashes = [sha256_of_trace(e) for e in events_list]
    dup_within = len(hashes) != len(set(hashes))

    trace_recs = []
    per_trace_rows = []

    for ti, events in enumerate(events_list):
        gt_observed, gt_marker_fired = pv.replay_trace(events)
        features_gt = {k for k, v in gt_observed.items() if v}

        reference_result = run_one(REFERENCE_URL, events)
        c3_result = run_one(C3_MUTANT_URL, events)
        c3_class = classify(reference_result, c3_result)

        trace_recs.append(TraceRec(
            trace_index=ti,
            features_gt=features_gt,
            c3_detected=(c3_class == "DETECTED"),
            sha256=hashes[ti],
        ))

        per_trace_rows.append({
            "trace_index": ti,
            "sha256": hashes[ti],
            "reference_valid": reference_result["ok"] and not reference_result["mismatches"] and not reference_result["infra_failures"],
            "C3_classification": c3_class,
            "features_gt": sorted(features_gt),
        })

    return trace_recs, per_trace_rows, dup_within


def ensemble_detects_c3(ensemble_traces):
    return any(t.c3_detected for t in ensemble_traces)


def tier_stats(all_combos, features):
    best_score = None
    tied = []
    for combo in all_combos:
        score = cs.generic_L_vector(combo, features)
        if best_score is None or score > best_score:
            best_score = score
            tied = [combo]
        elif score == best_score:
            tied.append(combo)
    hits = sum(1 for combo in tied if ensemble_detects_c3(combo))
    return {"tier_size": len(tied), "tier_c3_ceiling_reach_rate": hits / len(tied) if tied else None}


def analyze_pool(pool_id, trace_recs):
    suspicious_feats = pv.SUSPICIOUS_FEATURES
    basic_feats = pv.BASIC_FEATURES

    s_ensemble, s_score = cs.select_by_feature_set(trace_recs, suspicious_feats, ENSEMBLE_SIZE)
    b_ensemble, b_score = cs.select_by_feature_set(trace_recs, basic_feats, ENSEMBLE_SIZE)
    s5_ensemble, s5_score = cs.select_by_feature_set(trace_recs, SUSPICIOUS_5, ENSEMBLE_SIZE)
    # Basic-5 side of the secondary comparison is literally the same selection as
    # the primary Method B (same feature set), so b5_ensemble == b_ensemble.
    b5_ensemble, b5_score = b_ensemble, b_score

    s_detect = ensemble_detects_c3(s_ensemble)
    b_detect = ensemble_detects_c3(b_ensemble)
    s5_detect = ensemble_detects_c3(s5_ensemble)
    b5_detect = ensemble_detects_c3(b5_ensemble)

    delta_primary = int(s_detect) - int(b_detect)
    delta_secondary = int(s5_detect) - int(b5_detect)

    all_combos = list(cs.all_ensembles(trace_recs, ENSEMBLE_SIZE))
    detecting_traces = sum(1 for t in trace_recs if t.c3_detected)
    detecting_ensembles = sum(1 for combo in all_combos if ensemble_detects_c3(combo))
    ceiling_achievable = detecting_traces > 0

    s_tier = tier_stats(all_combos, suspicious_feats)
    b_tier = tier_stats(all_combos, basic_feats)
    s5_tier = tier_stats(all_combos, SUSPICIOUS_5)

    overlap_primary = len(set(t.trace_index for t in s_ensemble) & set(t.trace_index for t in b_ensemble))
    overlap_secondary = len(set(t.trace_index for t in s5_ensemble) & set(t.trace_index for t in b5_ensemble))

    return {
        "pool_id": pool_id,
        "C3_detecting_trace_count": detecting_traces,
        "C3_detecting_ensemble_count_of_252": detecting_ensembles,
        "C3_ensemble_detection_fraction": detecting_ensembles / len(all_combos),
        "C3_detection_ceiling_achievable": ceiling_achievable,
        "primary": {
            "S_selected_trace_indices": sorted(t.trace_index for t in s_ensemble),
            "B_selected_trace_indices": sorted(t.trace_index for t in b_ensemble),
            "S_score_vector": list(s_score),
            "B_score_vector": list(b_score),
            "S_detects_C3": s_detect,
            "B_detects_C3": b_detect,
            "Delta": delta_primary,
            "ensemble_overlap_count": overlap_primary,
            "S_tier_size": s_tier["tier_size"],
            "S_tier_C3_ceiling_reach_rate": s_tier["tier_c3_ceiling_reach_rate"],
            "B_tier_size": b_tier["tier_size"],
            "B_tier_C3_ceiling_reach_rate": b_tier["tier_c3_ceiling_reach_rate"],
        },
        "secondary_cardinality_matched": {
            "S5_selected_trace_indices": sorted(t.trace_index for t in s5_ensemble),
            "B5_selected_trace_indices": sorted(t.trace_index for t in b5_ensemble),
            "S5_score_vector": list(s5_score),
            "B5_score_vector": list(b5_score),
            "S5_detects_C3": s5_detect,
            "B5_detects_C3": b5_detect,
            "Delta": delta_secondary,
            "ensemble_overlap_count": overlap_secondary,
            "S5_tier_size": s5_tier["tier_size"],
            "S5_tier_C3_ceiling_reach_rate": s5_tier["tier_c3_ceiling_reach_rate"],
        },
    }


def main():
    t_start = time.time()
    all_pool_analyses = []
    all_per_trace_rows = {}
    dup_flags = {}

    for i in range(1, NUM_POOLS + 1):
        pool_id = f"pool{i:02d}"
        path = os.path.join(POOLS_DIR, f"{pool_id}.json")
        print(f"=== processing {pool_id} ===", flush=True)
        trace_recs, per_trace_rows, dup_within = process_pool(pool_id, path)
        all_per_trace_rows[pool_id] = per_trace_rows
        dup_flags[pool_id] = dup_within

        analysis = analyze_pool(pool_id, trace_recs)
        all_pool_analyses.append(analysis)
        elapsed = time.time() - t_start
        print(
            f"[{pool_id}] detecting_traces={analysis['C3_detecting_trace_count']}/10 "
            f"Delta_primary={analysis['primary']['Delta']} Delta_secondary={analysis['secondary_cardinality_matched']['Delta']} "
            f"elapsed={elapsed:.1f}s",
            flush=True,
        )

    all_hashes = {}
    cross_pool_dupes = []
    for pool_id, rows in all_per_trace_rows.items():
        for r in rows:
            h = r["sha256"]
            if h in all_hashes:
                cross_pool_dupes.append((all_hashes[h], f"{pool_id}#{r['trace_index']}"))
            else:
                all_hashes[h] = f"{pool_id}#{r['trace_index']}"

    out = {
        "generated_by": "run_phase22_evaluation.py",
        "protocol_reference": "phase22_protocol_freeze.md",
        "num_pools": NUM_POOLS,
        "traces_per_pool": TRACES_PER_POOL,
        "ensemble_size": ENSEMBLE_SIZE,
        "reference_url": REFERENCE_URL,
        "c3_mutant_url": C3_MUTANT_URL,
        "within_pool_duplicate_traces": dup_flags,
        "cross_pool_duplicate_pairs": cross_pool_dupes,
        "total_elapsed_seconds": time.time() - t_start,
        "pool_analyses": all_pool_analyses,
        "per_trace_rows": all_per_trace_rows,
    }

    out_path = os.path.join(HERE, "reports_phase22_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nWrote results to {out_path}")
    print(f"Total elapsed: {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
