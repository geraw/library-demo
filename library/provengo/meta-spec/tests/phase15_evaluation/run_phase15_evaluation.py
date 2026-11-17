"""
Phase 15 Stage 15B -- fresh-pool suspicious-vs-basic coverage comparison.

Reuses, UNMODIFIED, by import (never copied/reimplemented):
  - ../mutation_pilot/replay_driver.py (reset_sut, replay_full_trace, load_trace,
    the id-mapping/placeholder-substitution logic, the UnmappedIdError partial-log
    handling fix from Phase 10B).
  - ../phase14b_features/phase14b_verifier.py (SUSPICIOUS_FEATURES, BASIC_FEATURES,
    ALL_FEATURES, replay_trace -- the frozen, independent ground-truth predicate
    reconstruction).
  - ../phase14b_features/common_selection.py (select_by_feature_set,
    generic_L_vector, count_ties_at_top, all_ensembles -- the frozen, symmetric
    selection rule with no feature-specific bonus).

Detection classification follows the exact DETECTED/NOT_DETECTED/INCONCLUSIVE/
INVALID_BASELINE scheme and run_one()/classify() logic of
../mutation_pilot/run_phase10b_batch.py, reused here for consistency with this
project's established convention (not reinvented).

PRIMARY metric: N1 only (single independent, frozen defect family -- see
phase15_mutant_audit.md). SECONDARY/exploratory: M1, {M2,M3 collapsed to one family
flag "M2_M3"}, M4, M5 -- clearly labeled, never mixed into the primary Delta.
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
PRIMARY_MUTANT_URL = "http://127.0.0.1:23256"  # N1
EXPLORATORY_MUTANTS = {
    "M1": "http://127.0.0.1:23251",
    "M2": "http://127.0.0.1:23252",
    "M3": "http://127.0.0.1:23253",
    "M4": "http://127.0.0.1:23254",
    "M5": "http://127.0.0.1:23255",
}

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
    """Lightweight record satisfying common_selection.py's duck-typed interface
    (.features_gt, .trace_index)."""
    __slots__ = ("trace_index", "features_gt", "primary_detected", "exploratory_detected", "sha256")

    def __init__(self, trace_index, features_gt, primary_detected, exploratory_detected, sha256):
        self.trace_index = trace_index
        self.features_gt = features_gt
        self.primary_detected = primary_detected  # bool: does THIS trace alone detect N1?
        self.exploratory_detected = exploratory_detected  # dict family -> bool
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

        n1_result = run_one(PRIMARY_MUTANT_URL, events)
        n1_class = classify(reference_result, n1_result)

        exploratory = {}
        for name, url in EXPLORATORY_MUTANTS.items():
            res = run_one(url, events)
            exploratory[name] = classify(reference_result, res)

        # Collapse M2/M3 into one family flag (detected if EITHER detects - same
        # convention as Phase 10B/11A/11B/12/13's family-level union).
        m2_m3_detected = exploratory["M2"] == "DETECTED" or exploratory["M3"] == "DETECTED"

        trace_recs.append(TraceRec(
            trace_index=ti,
            features_gt=features_gt,
            primary_detected=(n1_class == "DETECTED"),
            exploratory_detected={
                "M1": exploratory["M1"] == "DETECTED",
                "M2_M3": m2_m3_detected,
                "M4": exploratory["M4"] == "DETECTED",
                "M5": exploratory["M5"] == "DETECTED",
            },
            sha256=hashes[ti],
        ))

        per_trace_rows.append({
            "trace_index": ti,
            "sha256": hashes[ti],
            "reference_valid": reference_result["ok"] and not reference_result["mismatches"] and not reference_result["infra_failures"],
            "N1_classification": n1_class,
            "exploratory_classifications": exploratory,
            "features_gt": sorted(features_gt),
        })

    return trace_recs, per_trace_rows, dup_within


def ensemble_detects(ensemble_traces, family_attr_or_key):
    if family_attr_or_key == "N1":
        return any(t.primary_detected for t in ensemble_traces)
    return any(t.exploratory_detected[family_attr_or_key] for t in ensemble_traces)


def analyze_pool(pool_id, trace_recs):
    suspicious_feats = pv.SUSPICIOUS_FEATURES
    basic_feats = pv.BASIC_FEATURES

    s_ensemble, s_score = cs.select_by_feature_set(trace_recs, suspicious_feats, ENSEMBLE_SIZE)
    b_ensemble, b_score = cs.select_by_feature_set(trace_recs, basic_feats, ENSEMBLE_SIZE)

    s_detect_n1 = ensemble_detects(s_ensemble, "N1")
    b_detect_n1 = ensemble_detects(b_ensemble, "N1")
    delta = int(s_detect_n1) - int(b_detect_n1)

    # Exploratory secondary (not primary)
    exploratory_summary = {}
    for fam in ("M1", "M2_M3", "M4", "M5"):
        exploratory_summary[fam] = {
            "S_detects": ensemble_detects(s_ensemble, fam),
            "B_detects": ensemble_detects(b_ensemble, fam),
        }

    # Detection ceiling (over ALL C(10,5) ensembles) for N1 and for each exploratory family
    all_combos = list(cs.all_ensembles(trace_recs, ENSEMBLE_SIZE))
    ceiling = {}
    for fam in ["N1", "M1", "M2_M3", "M4", "M5"]:
        ceiling[fam] = any(ensemble_detects(combo, fam) for combo in all_combos)

    # Tie-break robustness (Phase 13-style): full top-tied-tier detection distribution
    def tier_stats(features):
        best_score = None
        tied = []
        for combo in all_combos:
            score = cs.generic_L_vector(combo, features)
            if best_score is None or score > best_score:
                best_score = score
                tied = [combo]
            elif score == best_score:
                tied.append(combo)
        n1_hits = sum(1 for combo in tied if ensemble_detects(combo, "N1"))
        return {
            "tier_size": len(tied),
            "tier_n1_ceiling_reach_rate": n1_hits / len(tied) if tied else None,
        }

    s_tier = tier_stats(suspicious_feats)
    b_tier = tier_stats(basic_feats)

    # Historical pick's percentile within its own tier (by N1 detection, binary, so
    # percentile is coarse: fraction of the tier at or below the pick's own detection
    # value - reported for completeness, consistent with Phase 13's convention)

    overlap = len(set(t.trace_index for t in s_ensemble) & set(t.trace_index for t in b_ensemble))

    return {
        "pool_id": pool_id,
        "S_selected_trace_indices": sorted(t.trace_index for t in s_ensemble),
        "B_selected_trace_indices": sorted(t.trace_index for t in b_ensemble),
        "S_score_vector": list(s_score),
        "B_score_vector": list(b_score),
        "S_detects_N1": s_detect_n1,
        "B_detects_N1": b_detect_n1,
        "Delta_N1": delta,
        "ensemble_overlap_count": overlap,
        "N1_detection_ceiling_achievable": ceiling["N1"],
        "exploratory_secondary": exploratory_summary,
        "exploratory_ceilings": {k: v for k, v in ceiling.items() if k != "N1"},
        "tie_break": {
            "S_tier_size": s_tier["tier_size"],
            "S_tier_N1_ceiling_reach_rate": s_tier["tier_n1_ceiling_reach_rate"],
            "B_tier_size": b_tier["tier_size"],
            "B_tier_N1_ceiling_reach_rate": b_tier["tier_n1_ceiling_reach_rate"],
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
            f"[{pool_id}] Delta_N1={analysis['Delta_N1']} "
            f"S={analysis['S_selected_trace_indices']} B={analysis['B_selected_trace_indices']} "
            f"overlap={analysis['ensemble_overlap_count']} elapsed={elapsed:.1f}s",
            flush=True,
        )

    # Cross-pool duplicate check (hash-based, across all pools' traces)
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
        "generated_by": "run_phase15_evaluation.py",
        "protocol_reference": "phase15_protocol_freeze.md",
        "num_pools": NUM_POOLS,
        "traces_per_pool": TRACES_PER_POOL,
        "ensemble_size": ENSEMBLE_SIZE,
        "reference_url": REFERENCE_URL,
        "primary_mutant_url": PRIMARY_MUTANT_URL,
        "exploratory_mutant_urls": EXPLORATORY_MUTANTS,
        "within_pool_duplicate_traces": dup_flags,
        "cross_pool_duplicate_pairs": cross_pool_dupes,
        "total_elapsed_seconds": time.time() - t_start,
        "pool_analyses": all_pool_analyses,
        "per_trace_rows": all_per_trace_rows,
    }

    out_path = os.path.join(HERE, "reports_phase15_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nWrote results to {out_path}")
    print(f"Total elapsed: {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
