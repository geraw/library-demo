"""Phase 4 section 8: replays one selected ensemble (pool + trace indices) against the FROZEN
9-fault inventory (B1, F1, F6 via the 3-fault generic detector; F2, F5 via Phase 2's BODY
adapter; F3, F4, C1, C3, B2 via Phase 3's STATE adapter) and returns an ENSEMBLE-LEVEL status for
every fault using the full 6-value vocabulary (DETECTED/NOT_DETECTED/NOT_APPLICABLE/
NOT_EVALUATED/REPLAY_ERROR/ORACLE_ERROR), never collapsing NOT_APPLICABLE into NOT_DETECTED the
way the raw `fault_detected` convenience dict the underlying functions return would (that dict
only tells you "no trace detected it", which is also true when every trace was NOT_APPLICABLE).

Reuses Phase 2/3's adapters UNMODIFIED (imported, not reimplemented):
  - ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py: replay_full, FAULTS, starters
  - ranking_framework_v2/src/fault_pipeline_adapter.py: evaluate_candidate_body_faults
  - ranking_framework_v3/src/state_fault_adapters.py: evaluate_candidate_state_faults
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[2]  # .../bug_detection_eval
V2_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"

sys.path.insert(0, str(V2_SRC))
sys.path.insert(0, str(V3_SRC))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR.parent / "mutation_pilot"))
sys.path.insert(0, str(EVAL_DIR))

from evaluate_candidate_3fault import replay_full, FAULTS, HEALTHY_STARTERS as H3, FAULTY_STARTERS as F3S  # noqa: E402
from fault_pipeline_adapter import evaluate_candidate_body_faults  # noqa: E402
from state_fault_adapters import evaluate_candidate_state_faults  # noqa: E402

BODY_FAULTS = ("F2", "F5")
STATE_FAULTS = ("F3", "F4", "C1", "C3", "B2")
FROZEN_FAULT_INVENTORY = list(FAULTS.keys()) + list(BODY_FAULTS) + list(STATE_FAULTS)  # B1,F1,F6,F2,F5,F3,F4,C1,C3,B2


def _safe(fn, *a, **kw):
    try:
        return fn(*a, **kw), None
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}"


def evaluate_3fault_ensemble(ensemble, *, observe_f1=None):
    """Per-trace, per-fault classification for B1/F1/F6, mirroring the body/state adapters'
    richer vocabulary instead of tie_breaking_fault_experiment.py's lossy boolean collapse."""
    per_fault = {fid: {"per_trace": []} for fid in FAULTS}
    for fid, (family, arm) in FAULTS.items():
        any_detected = False
        any_applicable_ok = False
        any_replay_error = False
        for ti, trace in enumerate(ensemble):
            healthy = H3[family]
            faulty = lambda a=arm, fam=family: F3S[fam](a)
            if fid == "F1" and observe_f1 is not None:
                h, herr, f, ferr = observe_f1(ti, trace, healthy, faulty, replay_full)
            else:
                h, herr = _safe(replay_full, healthy, trace)
                f, ferr = _safe(replay_full, faulty, trace)
            if herr or ferr or not h or not f or not h.get("ok", True) or not f.get("ok", True):
                per_fault[fid]["per_trace"].append({"trace": ti, "classification": "REPLAY_ERROR"})
                any_replay_error = True
                continue
            any_applicable_ok = True
            new_mismatches = set(f["mismatch_indices"]) - set(h["mismatch_indices"])
            detected_here = bool(new_mismatches)
            if detected_here:
                any_detected = True
            per_fault[fid]["per_trace"].append({"trace": ti, "classification": "DETECTED" if detected_here else "NOT_DETECTED"})
        if any_detected:
            ensemble_status = "DETECTED"
        elif any_applicable_ok:
            ensemble_status = "NOT_DETECTED"
        elif any_replay_error:
            ensemble_status = "REPLAY_ERROR"
        else:
            ensemble_status = "NOT_EVALUATED"
        per_fault[fid]["ensemble_status"] = ensemble_status
    return per_fault


def _ensemble_status_from_adapter_result(result, fault_ids):
    """Derives the correct ensemble-level 6-value status from an adapter's richer `per_trace`
    records (never from its lossy top-level `fault_detected` dict)."""
    out = {}
    for fid in fault_ids:
        classifications = [t["faults"][fid]["classification"] for t in result["per_trace"] if fid in t["faults"]]
        if "DETECTED" in classifications:
            out[fid] = "DETECTED"
        elif "NOT_DETECTED" in classifications:
            out[fid] = "NOT_DETECTED"
        elif "REPLAY_INCOMPLETE" in classifications and all(c in ("REPLAY_INCOMPLETE", "NOT_APPLICABLE") for c in classifications):
            out[fid] = "REPLAY_ERROR" if "REPLAY_INCOMPLETE" in classifications else "NOT_APPLICABLE"
        elif classifications and all(c == "NOT_APPLICABLE" for c in classifications):
            out[fid] = "NOT_APPLICABLE"
        elif not classifications:
            out[fid] = "NOT_EVALUATED"
        else:
            out[fid] = "NOT_APPLICABLE"  # mixed NOT_APPLICABLE/REPLAY_INCOMPLETE, no DETECTED/NOT_DETECTED signal at all
    return out


def evaluate_ensemble_full(pool, indices, label=""):
    ensemble = [pool[i] for i in indices]
    t0 = time.time()
    out_status = {}
    notes = []

    threefault, err = _safe(evaluate_3fault_ensemble, ensemble)
    if err:
        notes.append(f"3fault infra error: {err}")
        for fid in FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        for fid in FAULTS:
            out_status[fid] = threefault[fid]["ensemble_status"]

    body, err = _safe(evaluate_candidate_body_faults, ensemble, fault_ids=BODY_FAULTS)
    if err:
        notes.append(f"body adapter error: {err}")
        for fid in BODY_FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        out_status.update(_ensemble_status_from_adapter_result(body, BODY_FAULTS))

    state, err = _safe(evaluate_candidate_state_faults, ensemble, fault_ids=STATE_FAULTS)
    if err:
        notes.append(f"state adapter error: {err}")
        for fid in STATE_FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        out_status.update(_ensemble_status_from_adapter_result(state, STATE_FAULTS))

    detected = sorted(f for f, v in out_status.items() if v == "DETECTED")
    applicable_evaluated = sorted(f for f, v in out_status.items() if v in ("DETECTED", "NOT_DETECTED"))
    elapsed = round(time.time() - t0, 1)
    print(f"[{label}] indices={indices} detected={detected} applicable_evaluated={applicable_evaluated} "
          f"notes={notes} ({elapsed}s)", flush=True)
    return {
        "label": label, "indices": list(indices), "status_by_fault": out_status,
        "detected": detected, "applicable_evaluated": applicable_evaluated,
        "notes": notes, "elapsed_s": elapsed,
    }


def main():
    pool_path, select_path, label, out_path = sys.argv[1:5]
    pool = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    sel = json.loads(Path(select_path).read_text(encoding="utf-8"))
    result = evaluate_ensemble_full(pool, sel["selected_indices"], label=label)
    result["approach"] = sel.get("approach")
    result["rank_score"] = sel.get("score")
    result["num_exact_ties"] = sel.get("num_exact_ties")
    Path(out_path).write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
