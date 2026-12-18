"""Evaluates one candidate ensemble against the 3 generically-evaluable validated faults
(B1, F1, F6), using the FULL, untruncated trace length (no 25-event cap -- SUT_RELIABILITY_REPORT.md
confirmed full 80-event replay is now reliable with the repaired sut_launcher.py) and a fresh,
isolated SUT subprocess per trace per fault per arm.

Detection method (unchanged from the prior pilot, reused because it is still the only generic,
precondition-agnostic detector available): replay the same full trace against the healthy and
faulty arm of the fault's SUT family; a fault is DETECTED if the faulty arm produces a status
mismatch against the trace's OWN recorded expectedResponseCodes that the healthy arm, on the
identical trace, does not.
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

FAULTS = {
    "B1": ("literature_v003", "B1"),
    "F1": ("netbox_gitea", "F1"),
    "F6": ("netbox_gitea", "F6"),
}
HEALTHY_STARTERS = {
    "literature_v003": lambda: sl.start_literature_v003("baseline"),
    "netbox_gitea": lambda: sl.start_netbox_gitea(None),
}
FAULTY_STARTERS = {
    "literature_v003": lambda arm: sl.start_literature_v003(arm),
    "netbox_gitea": lambda arm: sl.start_netbox_gitea(arm),
}


def replay_full(starter, trace, *, observe=None) -> dict:
    t0 = time.time()
    with starter() as sut:
        rd.reset_sut(sut.base_url)
        rest = [e for e in trace if e.get("data", {}).get("lib") == "REST"]
        try:
            _, _, checks = (observe(rd, rest, sut.base_url) if observe
                            else rd.replay_full_trace(rest, sut.base_url))
            return {
                "ok": True, "pid": sut.pid, "startup_s": round(sut.startup_seconds, 2),
                "requested": len(rest), "completed": len(checks),
                "elapsed_s": round(time.time() - t0, 2),
                "mismatch_indices": sorted(c.index for c in checks if c.match is False),
                "lines_drained": sut.lines_drained, "infra_error": None,
            }
        except rd.UnmappedIdError as e:
            partial = getattr(e, "partial_checks", [])
            return {
                "ok": False, "pid": sut.pid, "startup_s": round(sut.startup_seconds, 2),
                "requested": len(rest), "completed": len(partial),
                "elapsed_s": round(time.time() - t0, 2),
                "mismatch_indices": sorted(c.index for c in partial if c.match is False),
                "lines_drained": sut.lines_drained, "infra_error": f"UnmappedIdError: {e}",
            }
        except Exception as e:  # noqa: BLE001
            return {
                "ok": False, "pid": sut.pid, "startup_s": round(sut.startup_seconds, 2),
                "requested": len(rest), "completed": 0,
                "elapsed_s": round(time.time() - t0, 2),
                "mismatch_indices": [], "lines_drained": sut.lines_drained,
                "infra_error": f"{type(e).__name__}: {e}",
            }


def evaluate_candidate(ensemble_path: str, out_path: str) -> dict:
    ensemble_raw = json.loads(Path(ensemble_path).read_text(encoding="utf-8"))
    ensemble = ensemble_raw if isinstance(ensemble_raw, list) else ensemble_raw.get("ensemble")

    per_trace = []
    fault_detected = {f: False for f in FAULTS}
    fault_trace_hits = {f: [] for f in FAULTS}
    infra_errors = []
    total_duration = 0.0

    for ti, trace in enumerate(ensemble):
        trace_record = {"trace_index": ti, "faults": {}}
        for fault_id, (family, arm) in FAULTS.items():
            healthy = replay_full(HEALTHY_STARTERS[family], trace)
            faulty = replay_full(lambda a=arm: FAULTY_STARTERS[family](a), trace)
            total_duration += healthy["elapsed_s"] + faulty["elapsed_s"]

            if not healthy["ok"] or not faulty["ok"]:
                infra_errors.append({"fault": fault_id, "trace": ti, "healthy": healthy, "faulty": faulty})
                trace_record["faults"][fault_id] = {
                    "classification": "REPLAY_INCOMPLETE",
                    "healthy_infra_error": healthy["infra_error"], "faulty_infra_error": faulty["infra_error"],
                }
                continue

            new_mismatches = set(faulty["mismatch_indices"]) - set(healthy["mismatch_indices"])
            detected_here = len(new_mismatches) > 0
            if detected_here:
                fault_detected[fault_id] = True
                fault_trace_hits[fault_id].append(ti)
            trace_record["faults"][fault_id] = {
                "classification": "DETECTED" if detected_here else "NOT_DETECTED",
                "new_mismatch_indices": sorted(new_mismatches),
                "healthy": healthy, "faulty": faulty,
            }
        per_trace.append(trace_record)

    result = {
        "ensemble_path": ensemble_path,
        "num_traces": len(ensemble),
        "fault_detected": fault_detected,
        "fault_trace_hits": fault_trace_hits,
        "num_detected_of_3": sum(1 for f in FAULTS if fault_detected[f]),
        "per_trace": per_trace,
        "infra_errors": infra_errors,
        "total_replay_duration_s": round(total_duration, 2),
    }
    Path(out_path).write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    return result


if __name__ == "__main__":
    ensemble_path, out_path = sys.argv[1], sys.argv[2]
    r = evaluate_candidate(ensemble_path, out_path)
    print(f"{ensemble_path}: detected {r['num_detected_of_3']}/3 "
          f"({[f for f in FAULTS if r['fault_detected'][f]]}), "
          f"infra_errors={len(r['infra_errors'])}, duration={r['total_replay_duration_s']}s")
