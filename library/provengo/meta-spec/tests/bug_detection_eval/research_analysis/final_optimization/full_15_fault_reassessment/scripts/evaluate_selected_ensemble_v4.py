"""Stage 3.6: extends v3 (13 faults) with B3's generalized adapter
(`b3_deferred_repair_adapter.py` -- the `delete_loan`/`pending_repairs` trigger path, empirically
confirmed against the real healthy/B3 `mutants.py` servers; see
STAGE_3_6_B3_LEGITIMATE_TRACE_INVESTIGATION.md). v3's own module is imported, never edited.

14 of 15 faults now wired: v3's 13 + B3 = 14. C2 remains deliberately excluded -- confirmed in
Stage 3.5 and re-confirmed in Stage 3.6 to require a change to the protected Provengo model (its
`createHold` bthread is spawned once per `UserBook.CanCreateHold` incarnation and cannot be
re-triggered for an already-held pair without altering that model), which the user has explicitly
forbidden. See STAGE_3_6_C2_LEGITIMATE_TRACE_INVESTIGATION.md.

B3 will correctly report NOT_APPLICABLE on every pool generated so far (confirmed: 0/1573 existing
traces across the whole corpus naturally contain this choreography) until a pool is built that
includes the validated candidate trace at
`research_analysis/final_optimization/full_15_fault_reassessment/data/b3_deferred_repair_candidate_trace.json`
-- that pool-generation step is explicitly left to whichever stage formally sets up the 15-fault
experimental pools (Stage 4's protocol freeze), not performed here: the real pool files in this
campaign (e.g. `ranking_framework_v4/data/pools_v4/pool_1.json`, 366MB) use a raw-recording +
separate extraction-index format this investigation did not have scope to safely reverse-engineer
and hand-edit without risking silent corruption of production pool data.
"""
from __future__ import annotations
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
V4_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V4_SRC))
sys.path.insert(0, str(V3_SRC))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "stage1_4_cache_infrastructure" / "scripts"))

import state_fault_adapters as sfa  # noqa: E402  (original, unmodified)
import b456_fault_adapters as b456  # noqa: E402
from evaluate_selected_ensemble import (  # noqa: E402
    evaluate_3fault_ensemble, _safe,
    FAULTS, BODY_FAULTS, evaluate_candidate_body_faults,
)
from evaluate_selected_ensemble_v3 import FINDERS_V3, DETECTORS_V3, B456_FAULTS  # noqa: E402 (B2-corrected)
from b3_deferred_repair_adapter import (  # noqa: E402
    find_b3_deferred_repair_candidates, _b3_deferred_repair_detected,
)
from replay_protocol import EVALUATOR_VERSION, EVIDENCE_SCHEMA_VERSION, SIX_STATUSES, summarize_counts
from replay_diagnostics import ReplayObservation, c3_candidate_evidence, trace_identity

# Extend v3's (already B2-corrected) dicts with B3 -- a fresh copy, v3's own dicts untouched.
FINDERS_V4 = dict(FINDERS_V3)
DETECTORS_V4 = dict(DETECTORS_V3)
FINDERS_V4["B3"] = find_b3_deferred_repair_candidates
DETECTORS_V4["B3"] = _b3_deferred_repair_detected

FAULT_FAMILY_V4 = dict(sfa.FAULT_FAMILY)
FAULT_FAMILY_V4["B3"] = "literature_v003"

STATE_FAULTS_V4 = ("F3", "F4", "C1", "C3", "B2", "B3")


def evaluate_candidate_state_faults_v4(ensemble, fault_ids=STATE_FAULTS_V4, *, c3_evidence=None):
    """Same control flow as v3's evaluate_candidate_state_faults_v3, reading from the V4 dicts
    (adds B3) instead. Reuses the original trace observer, replay routine and SUT starters."""
    fault_detected = {f: False for f in fault_ids}
    per_trace = []
    infra_errors = []
    t0 = time.time()
    for ti, trace in enumerate(ensemble):
        rest_events = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
        obs = sfa.TraceObserver(rest_events)
        trace_record = {"trace_index": ti, "faults": {}}
        for fid in fault_ids:
            candidates = FINDERS_V4[fid](obs)
            diagnostic = None
            if fid == "C3" and c3_evidence is not None:
                diagnostic = c3_evidence[ti]
            if not candidates:
                trace_record["faults"][fid] = {"classification": "NOT_APPLICABLE", "reason": "no precondition shape found"}
                continue
            if fid == "B3" and not any(cand["read_idx"] is not None for cand in candidates):
                trace_record["faults"][fid] = {"classification": "NOT_EVALUATED",
                                                "reason": "B3 candidate lacks an isolated unfiltered read-back"}
                continue
            family = FAULT_FAMILY_V4[fid]
            healthy_start = sfa.HEALTHY_STARTERS[family]
            faulty_start = lambda f=fid: sfa.FAULTY_STARTERS[family](f)
            if diagnostic is None:
                healthy = sfa._replay_with_log(healthy_start, rest_events)
                faulty = sfa._replay_with_log(faulty_start, rest_events)
            else:
                diagnostic["candidates"] = candidates
                try:
                    healthy = _observe_state_arm(healthy_start, rest_events, diagnostic, "healthy")
                    faulty = _observe_state_arm(faulty_start, rest_events, diagnostic, "mutant")
                finally:
                    diagnostic["candidates"] = c3_candidate_evidence(
                        candidates, obs, diagnostic["healthy"], diagnostic["mutant"]
                    )
            if not healthy["ok"] or not faulty["ok"]:
                infra_errors.append({"fault": fid, "trace": ti, "healthy_err": healthy["infra_error"], "faulty_err": faulty["infra_error"]})
                trace_record["faults"][fid] = {"classification": "REPLAY_INCOMPLETE",
                                                "healthy_infra_error": healthy["infra_error"], "faulty_infra_error": faulty["infra_error"]}
                continue
            detected_here = False
            results = []
            for cand in candidates:
                verdict = DETECTORS_V4[fid](rest_events, healthy, faulty, cand)
                results.append({"candidate": cand, "verdict": verdict})
                if verdict:
                    detected_here = True
            if detected_here:
                fault_detected[fid] = True
            classification = "DETECTED" if detected_here else "NOT_DETECTED"
            if fid == "B3" and not detected_here:
                if any(row["verdict"] is None and row["candidate"]["read_idx"] is not None for row in results):
                    classification = "ORACLE_ERROR"
                elif any(row["candidate"]["read_idx"] is None for row in results):
                    classification = "NOT_EVALUATED"
            trace_record["faults"][fid] = {"classification": classification,
                                            "candidates_checked": len(candidates), "results": results}
            if diagnostic is not None:
                diagnostic["detector_results"] = results
        per_trace.append(trace_record)
    elapsed = round(time.time() - t0, 1)
    return {"fault_detected": fault_detected, "per_trace": per_trace, "infra_errors": infra_errors, "elapsed_s": elapsed}


def _observe_state_arm(starter, rest_events, diagnostic, arm):
    observation = ReplayObservation()
    diagnostic[arm] = observation.data
    try:
        result = sfa._replay_with_log(starter, rest_events, observe=observation.capture)
    except Exception as error:
        observation.finish(None, f"{type(error).__name__}: {error}")
        raise
    observation.finish(result)
    return result


def evaluate_ensemble_full_v4(pool, indices, label="", *, pool_id=None):
    ensemble = [pool[i] for i in indices]
    t0 = time.time()
    out_status = {}
    notes = []

    evidence = {}
    diagnostics = {
        fault: [{
            "fault_id": fault, "pool_slot": slot, "ensemble_position": pos,
            "trace_hash": trace_identity(trace),
            "healthy": {"outcome": "NOT_EVALUATED"},
            "mutant": {"outcome": "NOT_EVALUATED"},
        } for pos, (slot, trace) in enumerate(zip(indices, ensemble, strict=True))]
        for fault in ("F1", "C3")
    }

    def observe_f1(position, trace, healthy_start, faulty_start, replay):
        diagnostic = diagnostics["F1"][position]
        healthy, mutant = ReplayObservation(), ReplayObservation()
        h, herr = _safe(replay, healthy_start, trace, observe=healthy.capture)
        f, ferr = _safe(replay, faulty_start, trace, observe=mutant.capture)
        diagnostic.update(healthy=healthy.finish(h, herr), mutant=mutant.finish(f, ferr))
        # These are the inputs to the existing predicate on completed arms.
        # Partial-arm mismatches stay visible in the arm ledgers.
        if h and f and h.get("ok") and f.get("ok") and not (herr or ferr):
            diagnostic["confirmed_mismatch_indices"] = sorted(
                set(f["mismatch_indices"]) - set(h["mismatch_indices"])
            )
        return h, herr, f, ferr

    groups = (
        ("status", lambda traces: evaluate_3fault_ensemble(traces, observe_f1=observe_f1), FAULTS, True),
        ("body", evaluate_candidate_body_faults, BODY_FAULTS, False),
        ("state", lambda traces: evaluate_candidate_state_faults_v4(
            traces, c3_evidence=diagnostics["C3"]), STATE_FAULTS_V4, False),
        ("B4-B6", b456.evaluate_candidate_b456_faults, B456_FAULTS, False),
    )
    for name, adapter, faults, by_fault in groups:
        result, error = _safe(adapter, ensemble)
        if error:
            notes.append(f"{name} adapter: {error}")
        for fault in faults:
            if error:
                counts = {"ORACLE_ERROR": len(ensemble)}
                if fault in diagnostics:
                    for row in diagnostics[fault]:
                        row.update(status="ORACLE_ERROR", independently_detected=False, group_error=error)
            else:
                if by_fault:
                    rows = {row["trace"]: row for row in result.get(fault, {}).get("per_trace", [])}
                else:
                    rows = {
                        row["trace_index"]: row["faults"].get(fault, {})
                        for row in result["per_trace"]
                    }
                counts = Counter()
                for trace_index in range(len(ensemble)):
                    status = rows.get(trace_index, {}).get("classification", "NOT_EVALUATED")
                    if status == "REPLAY_INCOMPLETE":
                        status = "REPLAY_ERROR"
                    status = status if status in SIX_STATUSES else "ORACLE_ERROR"
                    counts[status] += 1
                    if fault in diagnostics:
                        diagnostics[fault][trace_index].update(
                            status=status, independently_detected=status == "DETECTED"
                        )
            out_status[fault], evidence[fault] = summarize_counts(dict(counts))
            if fault in diagnostics:
                for row in diagnostics[fault]:
                    row["ensemble_has_confirmed_detection"] = out_status[fault] == "DETECTED"

    out_status["C2"], evidence["C2"] = summarize_counts({"NOT_APPLICABLE": len(ensemble)})

    detected = sorted(f for f, v in out_status.items() if v == "DETECTED")
    applicable_evaluated = sorted(f for f, v in out_status.items() if v in ("DETECTED", "NOT_DETECTED"))
    elapsed = round(time.time() - t0, 1)
    print(f"[{label}] indices={indices} detected={detected} applicable_evaluated={applicable_evaluated} "
          f"notes={notes} ({elapsed}s)", flush=True)
    return {
        "label": label, "indices": list(indices), "status_by_fault": out_status,
        "detected": detected, "applicable_evaluated": applicable_evaluated,
        "notes": notes, "elapsed_s": elapsed, "fault_inventory_version": EVALUATOR_VERSION,
        "fault_evidence": evidence,
        "evidence_schema_version": EVIDENCE_SCHEMA_VERSION,
        "replay_diagnostics": {"pool_id": pool_id, "ensemble_indices": list(indices), "faults": diagnostics},
    }


def main():
    pool_path, select_path, label, out_path = sys.argv[1:5]
    pool = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    sel = json.loads(Path(select_path).read_text(encoding="utf-8"))
    result = evaluate_ensemble_full_v4(pool, sel["selected_indices"], label=label, pool_id=sel.get("pool_id"))
    result["approach"] = sel.get("approach")
    result["rank_score"] = sel.get("score")
    result["num_exact_ties"] = sel.get("num_exact_ties")
    Path(out_path).write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
