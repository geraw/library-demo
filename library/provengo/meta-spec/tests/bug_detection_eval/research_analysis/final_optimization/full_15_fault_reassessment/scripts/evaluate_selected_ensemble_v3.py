"""Stage 3.5, Task 4: the unified evaluation pipeline, extending v2 (10 original + B4/B5/B6) with
the CORRECTED B2 adapter (`b2_generalized_adapter.py`'s real 3-book-chain finder/detector,
replacing state_fault_adapters.py's wrong-shape find_b2_candidates/_b2_detected -- that module
itself stays byte-identical; this file only overrides B2's entry in a COPY of its FINDERS/
DETECTORS dicts, never mutating the original module's dicts in place).

13 of 15 faults are wired into this generic per-trace pipeline: B1,F1,F2,F3,F4,F5,F6,C1,C3 (original
10 minus the now-corrected B2) + B2(corrected) + B4,B5,B6 = 13. B3 and C2 are deliberately NOT
wired in here -- see STAGE_3_5_B3_ACTIVATION.md and STAGE_3_5_C2_REACHABILITY.md for the
reproducible, evidence-backed reasons (B3: proven structurally unreachable by direct code trace;
C2: oracle-validated and activation-proven via a scripted direct-API trigger, but proven
unreachable by the Provengo model's own trace-generation mechanism, confirmed empirically against
620 real traces -- including it here would just report NOT_APPLICABLE on literally everything,
which is accurate but adds nothing a documented exclusion doesn't already say).
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
V4_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V4_SRC))
sys.path.insert(0, str(V3_SRC))
sys.path.insert(0, str(HERE))

from evaluate_selected_ensemble import (  # noqa: E402
    evaluate_3fault_ensemble, _ensemble_status_from_adapter_result, _safe,
    FAULTS, BODY_FAULTS, FROZEN_FAULT_INVENTORY,
    evaluate_candidate_body_faults,
)
# IMPORTANT: this module's own ensemble-level status rollup for state faults must go through
# _ensemble_status_from_adapter_result (imported above), exactly as v2 does -- an earlier draft of
# this file reimplemented its own rollup inline and had a real bug (silently downgraded a genuine
# REPLAY_ERROR to NOT_APPLICABLE whenever it coexisted with NOT_APPLICABLE traces in the same
# ensemble), caught by a direct regression comparison against v2's own saved results on
# v5_pool_6 (F3 should be REPLAY_ERROR, not NOT_APPLICABLE) -- see STAGE_3_5_REGRESSION_RESULTS.md.
import state_fault_adapters as sfa  # noqa: E402  (original, unmodified)
import b456_fault_adapters as b456  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates, _b2_chain_detected  # noqa: E402

# Override ONLY B2's entry, in a fresh dict -- sfa.FINDERS/DETECTORS themselves are never mutated.
FINDERS_V3 = dict(sfa.FINDERS)
DETECTORS_V3 = dict(sfa.DETECTORS)
FINDERS_V3["B2"] = find_b2_chain_candidates
DETECTORS_V3["B2"] = _b2_chain_detected

STATE_FAULTS = ("F3", "F4", "C1", "C3", "B2")  # same set as the original, B2's finder swapped
B456_FAULTS = ("B4", "B5", "B6")
FULL_FAULT_INVENTORY_V3 = FROZEN_FAULT_INVENTORY + list(B456_FAULTS)  # still 13 names; B2 corrected


def evaluate_candidate_state_faults_v3(ensemble, fault_ids=STATE_FAULTS):
    """Exact reimplementation of state_fault_adapters.evaluate_candidate_state_faults's control
    flow (including its exact per-trace classification labels, "REPLAY_INCOMPLETE" included, so
    the shared `_ensemble_status_from_adapter_result` rollup -- imported, never reimplemented --
    behaves identically), but reading from FINDERS_V3/DETECTORS_V3 (corrected B2) instead of the
    module-level dicts."""
    fault_detected = {f: False for f in fault_ids}
    per_trace = []
    infra_errors = []
    t0 = time.time()
    for ti, trace in enumerate(ensemble):
        rest_events = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
        obs = sfa.TraceObserver(rest_events)
        trace_record = {"trace_index": ti, "faults": {}}
        for fid in fault_ids:
            candidates = FINDERS_V3[fid](obs)
            if not candidates:
                trace_record["faults"][fid] = {"classification": "NOT_APPLICABLE", "reason": "no precondition shape found"}
                continue
            family = sfa.FAULT_FAMILY[fid]
            healthy = sfa._replay_with_log(sfa.HEALTHY_STARTERS[family], rest_events)
            faulty = sfa._replay_with_log(lambda f=fid: sfa.FAULTY_STARTERS[family](f), rest_events)
            if not healthy["ok"] or not faulty["ok"]:
                infra_errors.append({"fault": fid, "trace": ti, "healthy_err": healthy["infra_error"], "faulty_err": faulty["infra_error"]})
                trace_record["faults"][fid] = {"classification": "REPLAY_INCOMPLETE",
                                                "healthy_infra_error": healthy["infra_error"], "faulty_infra_error": faulty["infra_error"]}
                continue
            detected_here = False
            results = []
            for cand in candidates:
                verdict = DETECTORS_V3[fid](rest_events, healthy, faulty, cand)
                results.append({"candidate": cand, "verdict": verdict})
                if verdict:
                    detected_here = True
            if detected_here:
                fault_detected[fid] = True
            trace_record["faults"][fid] = {"classification": "DETECTED" if detected_here else "NOT_DETECTED",
                                            "candidates_checked": len(candidates), "results": results}
        per_trace.append(trace_record)
    elapsed = round(time.time() - t0, 1)
    return {"fault_detected": fault_detected, "per_trace": per_trace, "infra_errors": infra_errors, "elapsed_s": elapsed}


def evaluate_ensemble_full_v3(pool, indices, label=""):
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

    state_v3, err = _safe(evaluate_candidate_state_faults_v3, ensemble, fault_ids=STATE_FAULTS)
    if err:
        notes.append(f"state_v3 adapter error: {err}")
        for fid in STATE_FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        out_status.update(_ensemble_status_from_adapter_result(state_v3, STATE_FAULTS))

    b456_result, err = _safe(b456.evaluate_candidate_b456_faults, ensemble, fault_ids=B456_FAULTS)
    if err:
        notes.append(f"b456 adapter error: {err}")
        for fid in B456_FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        out_status.update(_ensemble_status_from_adapter_result(b456_result, B456_FAULTS))

    detected = sorted(f for f, v in out_status.items() if v == "DETECTED")
    applicable_evaluated = sorted(f for f, v in out_status.items() if v in ("DETECTED", "NOT_DETECTED"))
    elapsed = round(time.time() - t0, 1)
    print(f"[{label}] indices={indices} detected={detected} applicable_evaluated={applicable_evaluated} "
          f"notes={notes} ({elapsed}s)", flush=True)
    return {
        "label": label, "indices": list(indices), "status_by_fault": out_status,
        "detected": detected, "applicable_evaluated": applicable_evaluated,
        "notes": notes, "elapsed_s": elapsed, "fault_inventory_version": "v3_13fault_corrected_b2",
    }


def main():
    pool_path, select_path, label, out_path = sys.argv[1:5]
    pool = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    sel = json.loads(Path(select_path).read_text(encoding="utf-8"))
    result = evaluate_ensemble_full_v3(pool, sel["selected_indices"], label=label)
    result["approach"] = sel.get("approach")
    result["rank_score"] = sel.get("score")
    result["num_exact_ties"] = sel.get("num_exact_ties")
    Path(out_path).write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
