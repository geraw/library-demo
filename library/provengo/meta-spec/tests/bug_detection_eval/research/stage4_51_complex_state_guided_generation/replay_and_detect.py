"""Stage 4.51 section 8: real SUT detection harness.

For a given fault id and a given trace (events list), starts the real healthy ("baseline") and
real faulty (<fault_id>) library/mutants-v003/mutants.py SUT (via the existing, unmodified
sut_launcher.start_literature_v003 -- the SAME launcher fault_oracles.py-based prior stages use),
replays the trace against each with replay_driver.replay_full_trace (full, no hand-curated
subset, every REST event sent for real), and applies the matching detect_<fault_id> from
milestones/detectors.py to BOTH arms independently.

A confirmed detection requires:
  - reachable:  the detector found its expected terminal event(s) in the replay log.
  - healthy arm activated == False (no false positive on the reference implementation).
  - faulty arm activated == True  (the real divergence actually fires).
Only when both hold is this reported as a genuine new real-SUT-confirmed detection -- matching
fault_oracles.FaultCheckResult's own reachable/activated/detected vocabulary, never collapsed.

All replay evidence (full per-event log, id_map, detector evidence) is written under
data/replay_evidence/<fault_id>/<run_label>.json -- nothing here overwrites an existing file;
each call takes an explicit run_label.
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[1]  # .../bug_detection_eval
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(EVAL_DIR.parent / "mutation_pilot"))
sys.path.insert(0, str(HERE / "milestones"))

import sut_launcher as sl  # noqa: E402
import replay_driver  # noqa: E402
from detectors import DETECTORS  # noqa: E402

EVIDENCE_DIR = HERE / "data" / "replay_evidence"


def _event_log_to_jsonable(log: list) -> list[dict]:
    out = []
    for entry in log:
        out.append({"index": entry.index, "classification": entry.classification, "detail": entry.detail})
    return out


def run_one_arm(fault_id: str, mode: str, events: list[dict]) -> dict:
    sut = sl.start_literature_v003(mode)
    try:
        log, id_map, checks = replay_driver.replay_full_trace(events, sut.base_url)
    finally:
        sut.stop()
    detector = DETECTORS[fault_id]
    result = detector(events, log, id_map)
    return {
        "mode": mode, "id_map": id_map,
        "log": _event_log_to_jsonable(log),
        "detection": asdict(result),
    }


def confirm_fault(fault_id: str, events: list[dict], run_label: str) -> dict:
    t0 = time.time()
    healthy = run_one_arm(fault_id, "baseline", events)
    faulty = run_one_arm(fault_id, fault_id, events)
    elapsed = time.time() - t0

    healthy_act = healthy["detection"]["activated"]
    faulty_act = faulty["detection"]["activated"]
    reachable = healthy["detection"]["reachable"] and faulty["detection"]["reachable"]
    confirmed = bool(reachable and healthy_act is False and faulty_act is True)

    out = {
        "fault_id": fault_id, "run_label": run_label, "n_events": len(events),
        "elapsed_seconds": round(elapsed, 2),
        "reachable": reachable,
        "healthy_activated": healthy_act, "faulty_activated": faulty_act,
        "confirmed_new_real_sut_detection": confirmed,
        "healthy_evidence": healthy["detection"]["evidence"],
        "faulty_evidence": faulty["detection"]["evidence"],
        "healthy_full": healthy, "faulty_full": faulty,
    }
    out_dir = EVIDENCE_DIR / fault_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{run_label}.json"
    out_path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"[{fault_id}] {run_label}: reachable={reachable} healthy_activated={healthy_act} "
          f"faulty_activated={faulty_act} CONFIRMED={confirmed} ({elapsed:.1f}s) -> {out_path}")
    return out


def main():
    seed_dir = HERE / "generation" / "seeded_traces"
    results = {}
    for fault_id in ("B1", "B2", "B3", "B4", "B5", "B6"):
        pool_path = seed_dir / f"{fault_id.lower()}_canonical_pool.json"
        trace = json.loads(pool_path.read_text(encoding="utf-8"))[0]
        results[fault_id] = confirm_fault(fault_id, trace, "canonical_seed")
    summary = {fid: {"confirmed": r["confirmed_new_real_sut_detection"],
                       "reachable": r["reachable"],
                       "healthy_activated": r["healthy_activated"],
                       "faulty_activated": r["faulty_activated"]}
               for fid, r in results.items()}
    print("\n=== SUMMARY (canonical seeds) ===")
    print(json.dumps(summary, indent=2))
    (HERE / "data" / "replay_evidence" / "canonical_seed_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
