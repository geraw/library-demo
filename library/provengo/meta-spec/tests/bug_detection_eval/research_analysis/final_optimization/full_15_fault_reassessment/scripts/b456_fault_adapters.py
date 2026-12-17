"""Stage 3, Task 1: generic-pipeline adapters for B4, B5, B6 -- the three faults Stage 2 found
fully oracle-validated, activated, and model-reachable (`ORACLE_VALIDATION_REPORT.md` Sec6/
`05_FAULT_ACTIVATION_ANALYSIS.md` Sec3), but never wired into `evaluate_selected_ensemble.py`'s
`FROZEN_FAULT_INVENTORY`.

This PORTS the exact, already-validated precondition sequences from `fault_oracles.py`'s own
`check_B4`/`check_B5`/`check_B6` docstrings into the generic FINDER/DETECTOR shape established by
`state_fault_adapters.py` (entity bindings generalized via `TraceObserver`, instead of the fixed
literal sequence `fault_oracles.py`'s scripted Client calls use) -- no new fault-detection logic is
invented here; every assertion mirrors the corresponding `check_B*` function's own comparison.

Reuses `replay_driver.py`/`sut_launcher.py` unmodified (via `state_fault_adapters.py`'s own
imports) and that module's generic `_replay_with_log`/`_log_body_at` helpers directly, exactly as
`state_fault_adapters.py` itself reuses Phase 2's body-fault helpers -- no HTTP logic reimplemented.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

SRC_DIR = Path(__file__).resolve().parent
RFV3_SRC = SRC_DIR.parents[2] / "ranking_framework_v3" / "src"
sys.path.insert(0, str(RFV3_SRC))
from state_fault_adapters import (  # noqa: E402  (reused unmodified)
    HEALTHY_STARTERS, FAULTY_STARTERS, _replay_with_log, _log_body_at,
)
from trace_observer import TraceObserver, entity_key_from_placeholder  # noqa: E402

FAULT_FAMILY = {"B4": "literature_v003", "B5": "literature_v003", "B6": "literature_v003"}


# ---------------------------------------------------------------------------------------------
# B4: u1 loans b1, u2 loans b2, cross-holds (u1 on b2, u2 on b1), a filtered read populates a
# cache entry, delete+recreate the SAME (u1,b1) pair while the lease is still held (so the
# second read sees a non-empty `refresh`), then release BOTH holds (merge fires) -- a later
# filtered read must show the RECREATED loan's id, not the original's. Mirrors check_B4 exactly
# (fault_oracles.py:502-551).
# ---------------------------------------------------------------------------------------------
def find_b4_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    loans = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/loans")]
    loans = [(i, u, b) for i, u, b in loans if u and b]
    holds = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"),
               obs.write_param_key(i, "id", "HOLD")) for i in obs.find("POST", "/holds")]
    holds = [(i, u, b, hk) for i, u, b, hk in holds if u and b and hk]
    for li1, u1, b1 in loans:
        for li2, u2, b2 in loans:
            if li2 == li1 or u1 == u2 or b1 == b2:
                continue
            h1s = [(hi, hk) for hi, hu, hb, hk in holds if hu == u1 and hb == b2]
            h2s = [(hi, hk) for hi, hu, hb, hk in holds if hu == u2 and hb == b1]
            for hi1, hk1 in h1s:
                for hi2, hk2 in h2s:
                    cross_done = max(li1, li2, hi1, hi2)
                    reads1 = [r for r in obs.find("GET", "/loans") if r > cross_done
                              and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                    for r1 in reads1:
                        dels1 = [d for d in obs.find("DELETE", "") if d > r1 and set(obs.path_keys(d)) == {u1, b1}]
                        for d1 in dels1:
                            recreates = [i for i in obs.find("POST", "/loans") if i > d1
                                         and obs.write_param_key(i, "userId", "USER") == u1
                                         and obs.write_param_key(i, "bookId", "BOOK") == b1]
                            for rc in recreates:
                                reads2 = [r for r in obs.find("GET", "/loans") if r > rc
                                          and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                                for r2 in reads2:
                                    dh1s = [d for d in obs.find("DELETE", "") if d > r2 and obs.path_keys(d) == [hk1]]
                                    dh2s = [d for d in obs.find("DELETE", "") if d > r2 and obs.path_keys(d) == [hk2]]
                                    for dh1 in dh1s:
                                        for dh2 in dh2s:
                                            if dh1 == dh2:
                                                continue
                                            last_del = max(dh1, dh2)
                                            finals = [r for r in obs.find("GET", "/loans") if r > last_del
                                                      and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                                            for fr in finals:
                                                out.append({"u1": u1, "b1": b1, "loan1_idx": li1,
                                                            "recreate_idx": rc, "final_read_idx": fr})
    return out


def _b4_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    h_l1, h_l2 = _log_body_at(healthy["log"], cand["loan1_idx"]), _log_body_at(healthy["log"], cand["recreate_idx"])
    f_l1, f_l2 = _log_body_at(faulty["log"], cand["loan1_idx"]), _log_body_at(faulty["log"], cand["recreate_idx"])
    h_final, f_final = _log_body_at(healthy["log"], cand["final_read_idx"]), _log_body_at(faulty["log"], cand["final_read_idx"])
    if any(x is None for x in (h_l1, h_l2, f_l1, f_l2, h_final, f_final)):
        return None
    def _single(body, target_id):
        rows = body if isinstance(body, list) else [body] if isinstance(body, dict) else []
        return len(rows) == 1 and rows[0].get("id") == target_id
    h_id1, h_id2 = h_l1.get("id"), h_l2.get("id")
    f_id1, f_id2 = f_l1.get("id"), f_l2.get("id")
    healthy_correct = h_id1 != h_id2 and _single(h_final, h_id2)
    faulty_wrong = f_id1 != f_id2 and _single(f_final, f_id1)
    return bool(healthy_correct and faulty_wrong)


# ---------------------------------------------------------------------------------------------
# B5: a cross shape establishes pair_leases/pair_forward for (u1,b1), a third user's loan+return
# on b1 sets 'book_side', u1's own loan+return on a different book sets 'user_side' (rebound),
# then u1 re-loans b1 (the stale-snapshot write is skipped under `rebound`) and the FINAL
# deleteLoan(u1,b1) must leave GET /loans?u1&b1 == [] -- faulty arm restores the just-deleted
# loan. Mirrors check_B5 exactly (fault_oracles.py:554-589).
# ---------------------------------------------------------------------------------------------
def find_b5_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    loans = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/loans")]
    loans = [(i, u, b) for i, u, b in loans if u and b]
    holds = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/holds")]
    holds = [(i, u, b) for i, u, b in holds if u and b]
    for li1, u1, b1 in loans:
        for li2, u2, b2 in loans:
            if li2 == li1 or u1 == u2 or b1 == b2:
                continue
            h1s = [hi for hi, hu, hb in holds if hu == u1 and hb == b2]
            h2s = [hi for hi, hu, hb in holds if hu == u2 and hb == b1]
            if not h1s or not h2s:
                continue
            cross_done = max(li1, li2, h1s[0], h2s[0])
            first_dels = [d for d in obs.find("DELETE", "") if d > cross_done and set(obs.path_keys(d)) == {u1, b1}]
            for d_first in first_dels:
                # branch A: a third user u3 loans then returns b1 (sets book_side), after d_first
                u3_loans = [(i, u3) for i, u3, b in loans if b == b1 and u3 not in (u1, u2) and i > d_first]
                for li3, u3 in u3_loans:
                    d3s = [d for d in obs.find("DELETE", "") if d > li3 and set(obs.path_keys(d)) == {u3, b1}]
                    for d3 in d3s:
                        # branch B: u1 loans then returns a THIRD book b3, independent ordering vs branch A,
                        # but both branches' deletes must precede the second (u1,b1) loan.
                        u1_other = [(i, b3) for i, u, b3 in loans if u == u1 and b3 not in (b1, b2) and i > d_first]
                        for li4, b3 in u1_other:
                            d4s = [d for d in obs.find("DELETE", "") if d > li4 and set(obs.path_keys(d)) == {u1, b3}]
                            for d4 in d4s:
                                both_done = max(d3, d4)
                                recreates = [i for i in obs.find("POST", "/loans") if i > both_done
                                             and obs.write_param_key(i, "userId", "USER") == u1
                                             and obs.write_param_key(i, "bookId", "BOOK") == b1]
                                for rc in recreates:
                                    final_dels = [d for d in obs.find("DELETE", "") if d > rc and set(obs.path_keys(d)) == {u1, b1}]
                                    for fd in final_dels:
                                        reads = [r for r in obs.find("GET", "/loans") if r > fd
                                                 and obs.read_param_key(r, "userId") == u1 and obs.read_param_key(r, "bookId") == b1]
                                        for ridx in reads:
                                            out.append({"u1": u1, "b1": b1, "recreate_idx": rc, "final_read_idx": ridx})
    return out


def _b5_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    h_body, f_body = _log_body_at(healthy["log"], cand["final_read_idx"]), _log_body_at(faulty["log"], cand["final_read_idx"])
    if h_body is None or f_body is None:
        return None
    healthy_correct = isinstance(h_body, list) and len(h_body) == 0
    faulty_wrong = isinstance(f_body, list) and len(f_body) > 0
    return bool(healthy_correct and faulty_wrong)


# ---------------------------------------------------------------------------------------------
# B6: one holder U leases two books (b1 via holder's hold, b2 likewise) each loaned to a
# DIFFERENT borrower; a deferred-catalog read snapshots b1 while leased; releasing BOTH leases
# (across both borrowers' returns and both of U's hold deletions) restores the snapshot even
# though b1 was deleted in between. Mirrors check_B6 exactly (fault_oracles.py:333-374).
# ---------------------------------------------------------------------------------------------
def find_b6_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    loans = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/loans")]
    loans = [(i, u, b) for i, u, b in loans if u and b]
    holds = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"),
               obs.write_param_key(i, "id", "HOLD")) for i in obs.find("POST", "/holds")]
    holds = [(i, u, b, hk) for i, u, b, hk in holds if u and b and hk]
    for lia, ua, b1 in loans:
        for lib, ub, b2 in loans:
            if ua == ub or b1 == b2:
                continue
            h1s = [(hi, hu, hk) for hi, hu, hb, hk in holds if hb == b1]
            h2s = [(hi, hu, hk) for hi, hu, hb, hk in holds if hb == b2]
            for hi1, uu1, hk1 in h1s:
                for hi2, uu2, hk2 in h2s:
                    if uu1 != uu2:
                        continue
                    both_holds_done = max(lia, lib, hi1, hi2)
                    snap_reads = [r for r in obs.find("GET", "/books") if r > both_holds_done
                                  and (obs.read_param_key(r, "q") == b1 or obs.write_param_key(r, "q", "BOOK") == b1)]
                    for sidx in snap_reads:
                        dlA = [d for d in obs.find("DELETE", "") if d > sidx and set(obs.path_keys(d)) == {ua, b1}]
                        for dlaidx in dlA:
                            dh1 = [d for d in obs.find("DELETE", "") if d > dlaidx and obs.path_keys(d) == [hk1]]
                            for dh1idx in dh1:
                                delb1 = [d for d in obs.find("DELETE", "") if d > dh1idx and obs.path_keys(d) == [b1]]
                                for delb1idx in delb1:
                                    dlB = [d for d in obs.find("DELETE", "") if d > delb1idx and set(obs.path_keys(d)) == {ub, b2}]
                                    for dlbidx in dlB:
                                        dh2 = [d for d in obs.find("DELETE", "") if d > dlbidx and obs.path_keys(d) == [hk2]]
                                        for dh2idx in dh2:
                                            finals = [r for r in obs.find("GET", "/books") if r > dh2idx
                                                      and (obs.read_param_key(r, "q") == b1 or obs.write_param_key(r, "q", "BOOK") == b1)]
                                            for fidx in finals:
                                                out.append({"b1": b1, "final_read_idx": fidx})
    return out


def _b6_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    h_body, f_body = _log_body_at(healthy["log"], cand["final_read_idx"]), _log_body_at(faulty["log"], cand["final_read_idx"])
    if h_body is None or f_body is None:
        return None
    key = cand["b1"]
    def _resurrected(body):
        # the deleted book's numeric real-id isn't available generically (no id_map access
        # here), so match structurally: any row at all in a q-filtered read for a book that
        # should be deleted is itself the fault signature (healthy: empty; faulty: non-empty).
        return isinstance(body, list) and len(body) > 0
    healthy_correct = not _resurrected(h_body)
    faulty_wrong = _resurrected(f_body)
    return bool(healthy_correct and faulty_wrong)


FINDERS = {"B4": find_b4_candidates, "B5": find_b5_candidates, "B6": find_b6_candidates}
DETECTORS = {"B4": _b4_detected, "B5": _b5_detected, "B6": _b6_detected}


def evaluate_candidate_b456_faults(ensemble: List[List[dict]], fault_ids=("B4", "B5", "B6")) -> dict:
    """Identical structure and status vocabulary to state_fault_adapters.evaluate_candidate_state_faults."""
    fault_detected = {f: False for f in fault_ids}
    fault_applicable_traces = {f: [] for f in fault_ids}
    per_trace = []
    infra_errors = []
    t0 = time.time()

    for ti, trace in enumerate(ensemble):
        rest_events = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
        obs = TraceObserver(rest_events)
        trace_record = {"trace_index": ti, "faults": {}}
        for fid in fault_ids:
            candidates = FINDERS[fid](obs)
            if not candidates:
                trace_record["faults"][fid] = {"classification": "NOT_APPLICABLE", "reason": "no precondition shape found"}
                continue
            family = FAULT_FAMILY[fid]
            healthy = _replay_with_log(HEALTHY_STARTERS[family], rest_events)
            faulty = _replay_with_log(lambda f=fid: FAULTY_STARTERS[family](f), rest_events)
            if not healthy["ok"] or not faulty["ok"]:
                infra_errors.append({"fault": fid, "trace": ti, "healthy_err": healthy["infra_error"], "faulty_err": faulty["infra_error"]})
                trace_record["faults"][fid] = {"classification": "REPLAY_INCOMPLETE",
                                                "healthy_infra_error": healthy["infra_error"], "faulty_infra_error": faulty["infra_error"]}
                continue
            fault_applicable_traces[fid].append(ti)
            detected_here = False
            results = []
            for cand in candidates:
                verdict = DETECTORS[fid](rest_events, healthy, faulty, cand)
                results.append({"candidate": cand, "verdict": verdict})
                if verdict:
                    detected_here = True
            if detected_here:
                fault_detected[fid] = True
            trace_record["faults"][fid] = {"classification": "DETECTED" if detected_here else "NOT_DETECTED",
                                            "candidates_checked": len(candidates), "results": results}
        per_trace.append(trace_record)

    return {
        "num_traces": len(ensemble), "fault_ids": list(fault_ids), "fault_detected": fault_detected,
        "fault_applicable_traces": fault_applicable_traces, "per_trace": per_trace,
        "infra_errors": infra_errors, "elapsed_s": round(time.time() - t0, 2),
    }
