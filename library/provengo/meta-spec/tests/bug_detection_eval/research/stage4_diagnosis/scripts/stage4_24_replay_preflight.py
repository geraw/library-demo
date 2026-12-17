"""Stage 4.24+, Workstream D correction: a general, fault-independent preflight check that
short-circuits the real-SUT replay the official evaluators would otherwise launch (twice, healthy
+ faulty) on a trace already known to contain Root-Cause-A from Stage 4.20's UnmappedIdError
diagnosis -- a trace that references a BOOK/USER placeholder before any event in that SAME trace
creates it. Both SUT arms raise the identical UnmappedIdError on such a trace regardless of which
mutant is running (confirmed directly, Stage 4.20: pool_3/slot_0 and pool_7/trace8 fail
byte-identically in both arms), so the two launches are guaranteed waste, not a real comparison.

Design choice: rather than reimplementing evaluate_candidate_state_faults'/
evaluate_candidate_body_faults' per-trace, per-fault detection bodies (risking a subtle
behavioral divergence from the original, hand-tuned logic), this wrapper SUBSETS the ensemble --
it calls the real, UNMODIFIED official function on exactly the traces that are NOT flagged, then
splices in REPLAY_INCOMPLETE/"trace_structural_defect" records for the flagged ones at their
original indices. Every non-flagged trace's result is therefore PROVABLY identical to calling the
original function directly (same function, same inputs, same traces) -- the only behavioral
change is that flagged traces never reach _replay_with_log, i.e. never launch a SUT.

This module is ADDITIVE, exactly like every other correction in this research program
(`b2_generalized_adapter.py`, `b3_deferred_repair_adapter.py`, `b456_fault_adapters.py`):
`state_fault_adapters.py` and `fault_pipeline_adapter.py` are left byte-identical.

Root-Cause-B (C1's own cascading mutation effect, e.g. pool_08/trace9/HOLD1) is explicitly NOT
matched by this check: `trace_validity_filter.check_trace()` only flags BOOK/USER placeholders
referenced before their own creating event IN THE TRACE AS WRITTEN -- it has no knowledge of a
mutant's runtime side effects, so a trace that is well-formed as written (HOLD1 IS created before
it's referenced) but whose faulty-arm replay diverges because of the mutant's own behavior is
correctly left to go through real replay and surface its own REPLAY_INCOMPLETE, unmasked. This is
the exact boundary Stage 4.20 specified: fix Root-Cause-A generally, never disguise Root-Cause-B.

Only BOOK/USER-type violations are trusted (per Phase 4's own disposition, reaffirmed in Stage
4.12's re-audit: 9 confirmed-real instances across 4 distinct traces are all BOOK/USER; HOLD-type
flags were never trusted by the original Phase 4 researchers and are excluded here too, to avoid
a false positive that would incorrectly skip a replayable trace).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, Dict, List

EVAL_DIR = Path(r"C:\Users\layan\library-demo\library\provengo\meta-spec\tests\bug_detection_eval")
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
V2_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"
TVF_SRC = EVAL_DIR / "research_analysis" / "final_optimization" / "phase_4_final_validation" / "src"
for p in (str(V3_SRC), str(V2_SRC), str(TVF_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

from trace_validity_filter import check_trace  # noqa: E402

import state_fault_adapters as sfa  # noqa: E402
import fault_pipeline_adapter as fpa  # noqa: E402


def _rest_events(trace: List[dict]) -> List[dict]:
    return [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]


def trusted_violations(trace: List[dict]) -> List[Dict[str, Any]]:
    """Root-Cause-A only: BOOK/USER placeholder-before-creation defects. HOLD-type flags from
    check_trace() are excluded -- Phase 4/Stage 4.12 established these are not reliable."""
    result = check_trace(trace)
    return [v for v in result["violations"] if v["placeholder"].startswith(("@{BOOK", "@{USER"))]


def _flagged_record(obs_or_events, fault_ids, finder_lookup, violations) -> Dict[str, Any]:
    faults = {}
    for fid in fault_ids:
        candidates = finder_lookup(fid, obs_or_events)
        if not candidates:
            faults[fid] = {"classification": "NOT_APPLICABLE", "reason": "no precondition shape found"}
        else:
            faults[fid] = {"classification": "REPLAY_INCOMPLETE", "reason": "trace_structural_defect",
                            "violations": violations}
    return faults


def _merge(ensemble_len, clean_indices, clean_result, flagged_indices, flagged_records, flagged_infra, fault_ids, extra_keys):
    per_trace = [None] * ensemble_len
    for local_i, orig_i in enumerate(clean_indices):
        rec = dict(clean_result["per_trace"][local_i])
        rec["trace_index"] = orig_i
        per_trace[orig_i] = rec
    for orig_i, faults in zip(flagged_indices, flagged_records):
        per_trace[orig_i] = {"trace_index": orig_i, "faults": faults}

    fault_detected = dict(clean_result["fault_detected"])
    # clean_result's fault_applicable_traces holds LOCAL (clean-subset) indices; remap to original.
    fault_applicable_traces = {
        fid: [clean_indices[local_idx] for local_idx in clean_result["fault_applicable_traces"][fid]]
        for fid in fault_ids
    }

    infra_errors = list(clean_result["infra_errors"]) + flagged_infra
    out = {
        "num_traces": ensemble_len, "fault_ids": list(fault_ids), "fault_detected": fault_detected,
        "fault_applicable_traces": fault_applicable_traces, "per_trace": per_trace,
        "infra_errors": infra_errors, "elapsed_s": clean_result["elapsed_s"],
        "preflight_skipped_traces": flagged_indices,
    }
    out.update(extra_keys)
    return out


def evaluate_candidate_state_faults_preflight(
    ensemble: List[List[dict]], fault_ids=("F3", "F4", "C1", "C3", "B2")
) -> dict:
    """Same contract/return-shape as state_fault_adapters.evaluate_candidate_state_faults, plus
    "preflight_skipped_traces". Delegates every non-flagged trace to the real, unmodified
    function; flagged traces never launch a SUT."""
    t0 = time.time()
    per_trace_violations = [trusted_violations(_rest_events(trace)) for trace in ensemble]
    flagged_indices = [ti for ti, v in enumerate(per_trace_violations) if v]
    clean_indices = [ti for ti in range(len(ensemble)) if ti not in flagged_indices]
    clean_ensemble = [ensemble[ti] for ti in clean_indices]

    clean_result = sfa.evaluate_candidate_state_faults(clean_ensemble, fault_ids)

    def finder_lookup(fid, rest_events):
        return sfa.FINDERS[fid](sfa.TraceObserver(rest_events))

    flagged_records = []
    flagged_infra = []
    for ti in flagged_indices:
        v = per_trace_violations[ti]
        rec = _flagged_record(_rest_events(ensemble[ti]), fault_ids, finder_lookup, v)
        flagged_records.append(rec)
        for fid, entry in rec.items():
            if entry["classification"] == "REPLAY_INCOMPLETE":
                flagged_infra.append({"fault": fid, "trace": ti, "reason": "trace_structural_defect", "violations": v})

    merged = _merge(len(ensemble), clean_indices, clean_result, flagged_indices, flagged_records,
                     flagged_infra, fault_ids, {})
    merged["elapsed_s"] = round(time.time() - t0, 2)
    return merged


def evaluate_candidate_body_faults_preflight(
    ensemble: List[List[dict]], fault_ids=("F2", "F5")
) -> dict:
    """Same contract/return-shape as fault_pipeline_adapter.evaluate_candidate_body_faults, plus
    "preflight_skipped_traces". Delegates every non-flagged trace to the real, unmodified
    function; flagged traces never launch a SUT."""
    t0 = time.time()
    per_trace_violations = [trusted_violations(_rest_events(trace)) for trace in ensemble]
    flagged_indices = [ti for ti, v in enumerate(per_trace_violations) if v]
    clean_indices = [ti for ti in range(len(ensemble)) if ti not in flagged_indices]
    clean_ensemble = [ensemble[ti] for ti in clean_indices]

    clean_result = fpa.evaluate_candidate_body_faults(clean_ensemble, fault_ids)

    def finder_lookup(fid, rest_events):
        return fpa.find_precondition_pairs(rest_events, fpa.FAULT_SPECS[fid])

    flagged_records = []
    flagged_infra = []
    for ti in flagged_indices:
        v = per_trace_violations[ti]
        rec = _flagged_record(_rest_events(ensemble[ti]), fault_ids, finder_lookup, v)
        flagged_records.append(rec)
        for fid, entry in rec.items():
            if entry["classification"] == "REPLAY_INCOMPLETE":
                flagged_infra.append({"fault": fid, "trace": ti, "reason": "trace_structural_defect", "violations": v})

    remapped_hits = {
        fid: [clean_indices[local_idx] for local_idx in clean_result["fault_trace_hits"][fid]]
        for fid in fault_ids
    }
    merged = _merge(len(ensemble), clean_indices, clean_result, flagged_indices, flagged_records,
                     flagged_infra, fault_ids, {"fault_trace_hits": remapped_hits})
    merged["elapsed_s"] = round(time.time() - t0, 2)
    return merged
