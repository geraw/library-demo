"""Evaluates one candidate ensemble against the 12 validated doctoral faults.

Replay validity (established empirically before this pilot ran -- see RANKING_PILOT_REPORT.md
Section D): max-length-80 traces replay reliably against the reference SUT (confirmed: 80/80
status checks matched) but a freshly-spawned subprocess SUT reused across multiple resets shows
reproducible transport-level flakiness beyond ~25-30 sequential REST calls. The fixes adopted
here, confined entirely to this evaluation-side script (replay_driver.py and the doctoral SUTs
are never modified):
  1. Each trace in a candidate is replayed against its OWN fresh SUT subprocess (never reused
     across traces, let alone across candidates).
  2. Each trace is truncated to its first TRUNC=25 REST events for the live-replay/fault-check
     step (full, untruncated traces are still used for ranking-function SCORING, which is a pure
     Node computation with no live SUT involved at all).

Detection method, and its honest limits:
  - For the 3 STATUS-level faults (B1, F1, F6), detection is GENERIC and valid for any candidate:
    replay the same truncated trace against both the healthy and the faulty arm of that fault's
    SUT family, and compare each event's actual HTTP status to its own recorded
    `expectedResponseCodes`. A fault is DETECTED by a given trace if the faulty arm produces a
    status-expectation mismatch that the healthy arm, on the identical trace, does not.
  - For the 9 BODY/STATE-level faults (B4, B5, B6, F2, F3, F4, F5, C1, C3), the EXISTING validated
    oracle (`fault_oracles.py`) is keyed to a specific, deliberately-constructed precondition
    sequence per fault (see ORACLE_VALIDATION_REPORT.md) -- it is not a generic trace analyzer,
    and building one was out of scope for this pilot (see RANKING_PILOT_REPORT.md Section F).
    These 9 faults are marked NOT_EVALUATED for every candidate in this pilot, never "0 detected"
    -- "not detected" and "not measurable with current tooling" are different claims, and
    conflating them would be exactly the kind of invalid approximation Section 8 warns against.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[1]  # bug_detection_eval/
sys.path.insert(0, str(EVAL_DIR.parent / "mutation_pilot"))
sys.path.insert(0, str(EVAL_DIR))
import replay_driver as rd  # noqa: E402
import sut_launcher as sl  # noqa: E402

TRUNC = 25

STATUS_FAULTS = {
    "B1": ("literature_v003", "B1"),
    "F1": ("netbox_gitea", "F1"),
    "F6": ("netbox_gitea", "F6"),
}
NOT_EVALUATED_FAULTS = ["B4", "B5", "B6", "F2", "F3", "F4", "F5", "C1", "C3"]
ALL_12 = list(STATUS_FAULTS.keys()) + NOT_EVALUATED_FAULTS

HEALTHY_STARTERS = {
    "literature_v003": lambda: sl.start_literature_v003("baseline"),
    "netbox_gitea": lambda: sl.start_netbox_gitea(None),
}
FAULTY_STARTERS = {
    "literature_v003": lambda arm: sl.start_literature_v003(arm),
    "netbox_gitea": lambda arm: sl.start_netbox_gitea(arm),
}


def replay_truncated(starter, trace) -> list:
    with starter() as sut:
        rd.reset_sut(sut.base_url)
        rest = [e for e in trace if e.get("data", {}).get("lib") == "REST"][:TRUNC]
        try:
            _, _, checks = rd.replay_full_trace(rest, sut.base_url)
            return [{"index": c.index, "method": c.method, "expected": c.expected_codes,
                      "actual": c.actual_status, "match": c.match} for c in checks]
        except rd.UnmappedIdError as e:
            partial = getattr(e, "partial_checks", [])
            return [{"index": c.index, "method": c.method, "expected": c.expected_codes,
                      "actual": c.actual_status, "match": c.match} for c in partial] + [
                {"index": None, "method": None, "expected": None, "actual": None, "match": None,
                 "infra_note": f"UnmappedIdError: {e}"}
            ]


def evaluate_candidate(ensemble_path: str, out_path: str) -> dict:
    ensemble_raw = json.load(open(ensemble_path, encoding="utf-8"))
    ensemble = ensemble_raw if isinstance(ensemble_raw, list) else ensemble_raw.get("ensemble")

    per_trace = []
    fault_detected = {f: False for f in ALL_12}
    fault_trace_hits = {f: [] for f in ALL_12}
    infra_errors = []

    for ti, trace in enumerate(ensemble):
        trace_record = {"trace_index": ti, "faults": {}}
        for fault_id, (family, arm) in STATUS_FAULTS.items():
            t0 = time.time()
            healthy_checks = replay_truncated(HEALTHY_STARTERS[family], trace)
            faulty_checks = replay_truncated(lambda a=arm: FAULTY_STARTERS[family](a), trace)
            elapsed = round(time.time() - t0, 2)

            h_infra = [c for c in healthy_checks if c.get("infra_note")]
            f_infra = [c for c in faulty_checks if c.get("infra_note")]
            if h_infra or f_infra:
                infra_errors.append({"fault": fault_id, "trace": ti,
                                      "healthy_infra": h_infra, "faulty_infra": f_infra})
                trace_record["faults"][fault_id] = {"classification": "INFRA_ERROR", "elapsed": elapsed}
                continue

            h_mismatches = {c["index"] for c in healthy_checks if c["match"] is False}
            f_mismatches = {c["index"] for c in faulty_checks if c["match"] is False}
            new_mismatches = f_mismatches - h_mismatches
            detected_here = len(new_mismatches) > 0
            if detected_here:
                fault_detected[fault_id] = True
                fault_trace_hits[fault_id].append(ti)
            trace_record["faults"][fault_id] = {
                "classification": "DETECTED" if detected_here else "NOT_DETECTED",
                "new_mismatch_indices": sorted(new_mismatches),
                "healthy_mismatches": sorted(h_mismatches),
                "faulty_mismatches": sorted(f_mismatches),
                "elapsed": elapsed,
            }
        for fault_id in NOT_EVALUATED_FAULTS:
            trace_record["faults"][fault_id] = {"classification": "NOT_EVALUATED"}
        per_trace.append(trace_record)

    result = {
        "ensemble_path": ensemble_path,
        "num_traces": len(ensemble),
        "fault_detected": fault_detected,
        "fault_trace_hits": fault_trace_hits,
        "num_detected_of_3_evaluable": sum(1 for f in STATUS_FAULTS if fault_detected[f]),
        "per_trace": per_trace,
        "infra_errors": infra_errors,
    }
    Path(out_path).write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    return result


if __name__ == "__main__":
    ensemble_path, out_path = sys.argv[1], sys.argv[2]
    r = evaluate_candidate(ensemble_path, out_path)
    print(f"{ensemble_path}: detected {r['num_detected_of_3_evaluable']}/3 evaluable faults "
          f"({list(f for f in STATUS_FAULTS if r['fault_detected'][f])}), "
          f"infra_errors={len(r['infra_errors'])}")
