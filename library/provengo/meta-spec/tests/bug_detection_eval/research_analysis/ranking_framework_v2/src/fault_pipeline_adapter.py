"""Research-owned extension of the generic natural-candidate detection pipeline to two
additional validated faults: F2 and F5.

Why only these two (see FAULT_PIPELINE_INTEGRATION.md for the full audit): fault_oracles.py's
check_* functions are not generic trace evaluators at all -- every one of them (including
check_B1/F1/F6) resets the SUT and executes its OWN hand-written precondition sequence via the
Client wrapper; none of them accepts an externally-generated candidate trace. The existing
generic pipeline (ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py) works around this
for B1/F1/F6 only because those three faults' observable difference is a STATUS CODE mismatch,
which replay_driver.py's replay_full_trace() already captures for every event via
ExpectationCheck.match (status-only comparison against the trace's own expectedResponseCodes).

F2 and F5 are documented in fault_oracles.py as "Assertion type: BODY (entity-identifier
field)" -- the faulty SUT still returns the expected status code; the bug is a wrong VALUE in
the response body. The status-only comparator is structurally blind to this, but
replay_full_trace() already captures each event's full actual_body in its returned `log`
(EventOutcome.detail["actual_body"]) -- it is just never read by evaluate_candidate_3fault.py.
This module adds a NEW comparison on data replay_driver.py already produces, without modifying
replay_driver.py, fault_oracles.py, or sut_launcher.py in any way (all three are imported
unmodified).

F3, F4, B2, B4, B5, B6, C1 are STATE-type (a follow-up read's content, not the write's own
response body) and C3 is BODY+STATE; none are handled here. See FAULT_PIPELINE_INTEGRATION.md
for why that is a materially bigger lift than this one, not merely unimplemented.
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

EVAL_DIR = Path(__file__).resolve().parents[3]  # .../bug_detection_eval
sys.path.insert(0, str(EVAL_DIR.parent / "mutation_pilot"))
sys.path.insert(0, str(EVAL_DIR))
import replay_driver as rd  # noqa: E402  (doctoral infra, imported unmodified)
import sut_launcher as sl  # noqa: E402  (doctoral infra, imported unmodified)

PLACEHOLDER_RE = re.compile(r"@\{([A-Z]+)(\d+)\}")
# Matches ensemble-code.js's CTD_NONEXISTENT_ID_THRESHOLD exactly: below this, a parameters.*Id
# value is a real model-local id (the entity-creation sequence number); at/above it, the value
# is a deliberately-nonexistent reference (VALID_NONEXISTENT), never a live precondition actor.
NONEXISTENT_ID_THRESHOLD = 1000000

# IMPORTANT, found by inspecting real traces (not assumed from replay_driver.py's docstring):
# data.parameters.{userId,bookId} carry PLAIN model-local integers (e.g. 2, 1000000002.0), never
# "@{TYPE<n>}" strings -- that RTV syntax is used only in data.body (the actual wire JSON,
# substituted by replay_driver.py's substitute()) and in URL paths. parameters exists purely for
# CTD classification (see ensemble-code.js's classifyCtdIdValue/CTD_ACTION_SPEC, source:
# "parameters"). An earlier version of this file read parameters expecting "@{...}" strings there
# and silently found zero precondition pairs in every pool checked -- not because the precondition
# never occurs, but because that key format never appears in that field. Fixed by reading the
# plain numeric id directly and deriving the id_map lookup key (same "TYPE"+str(int(id)) format
# replay_driver.py itself uses to populate id_map from each CREATE event's own parameters.id).


def _entity_type_for_field(field_name: str) -> str:
    return {"userId": "USER", "bookId": "BOOK", "id": "ID"}[field_name]


def _real_entity_key(raw: Any, field_name: str) -> Optional[str]:
    """A parameters.{field_name} value -> its id_map lookup key ("USER2", "BOOK4", ...), or None
    if `raw` is missing, not a plain real id (non-numeric), or at/above the nonexistent-id
    threshold (never a live entity to pair against)."""
    if raw is None or isinstance(raw, bool):
        return None
    try:
        n = float(raw)
    except (TypeError, ValueError):
        return None
    if n != int(n) or n <= 0 or n >= NONEXISTENT_ID_THRESHOLD:
        return None
    return f"{_entity_type_for_field(field_name)}{int(n)}"


# Each entry: fault_id -> which SUT family/faulty-arm to replay against, which POST action
# carries the precondition, which parameter groups the two actions (same book for F5, same user
# for F2) and which parameter distinguishes the two actors (different user for F5, different book
# for F2), and which field of the ACTION'S OWN response body the fault corrupts.
FAULT_SPECS = {
    "F5": {
        "family": "netbox_gitea", "arm": "F5", "action_path": "/holds",
        "group_key_field": "bookId", "actor_field": "userId", "body_field": "userId",
    },
    "F2": {
        "family": "netbox_gitea", "arm": "F2", "action_path": "/holds",
        "group_key_field": "userId", "actor_field": "bookId", "body_field": "bookId",
    },
}
HEALTHY_STARTERS = {"netbox_gitea": lambda: sl.start_netbox_gitea(None)}
FAULTY_STARTERS = {"netbox_gitea": lambda arm: sl.start_netbox_gitea(arm)}


def _book_loaned_by_other_before_legacy(rest_events: List[dict], book_key: str, holder_user_key: str, before_idx: int) -> bool:
    """Stage 4.14: superseded by _book_actively_loaned_before below -- see find_precondition_pairs_legacy's
    header comment for why. Kept intact, unused in the official path, as a named regression
    reference.

    F2's documented precondition (fault_oracles.py check_F2) is stricter than "two holds by
    the same user on different books": it specifically requires each book to ALREADY be on loan
    to a DIFFERENT user before the hold ("two OTHER users each loan a different book; u holds
    both"). Without this, a hold-hold pair on two never-loaned books is a necessary but not
    sufficient precondition match -- this checks the full documented precondition so F2's
    NOT_DETECTED verdicts mean the fault genuinely didn't manifest, not that the precondition was
    silently incomplete."""
    for k in range(before_idx):
        d = rest_events[k].get("data", {})
        if d.get("method") != "POST" or not (d.get("url") or "").split("?")[0].endswith("/loans"):
            continue
        params = d.get("parameters") or {}
        loan_book_key = _real_entity_key(params.get("bookId"), "bookId")
        loan_user_key = _real_entity_key(params.get("userId"), "userId")
        if loan_book_key == book_key and loan_user_key is not None and loan_user_key != holder_user_key:
            return True
    return False


def _expected_codes(d: dict) -> List[int]:
    """The trace's own recorded expectedResponseCodes for one event's `data` dict -- the same
    ground truth replay_driver.py's ExpectationCheck already treats as authoritative, used here
    (purely structurally, before any replay) to tell a successful business operation from a
    deliberately rejected negative test."""
    codes = d.get("expectedResponseCodes")
    return codes if isinstance(codes, list) else []


def _book_actively_loaned_before(rest_events: List[dict], book_key: str, holder_user_key: str, before_idx: int) -> bool:
    """Stage 4.14 correction: _book_loaned_by_other_before_legacy only checked that a
    different-user loan-create on this book occurred SOMEWHERE before before_idx -- never whether
    that loan was still active (not yet returned) at before_idx, and never whether the referenced
    loan-create/return events actually SUCCEEDED (a deliberately-rejected negative test, e.g.
    "Verify: create Loan X/Y is rejected because the reader already has a loan", references the
    same book/user keys without ever creating or ending a real loan). The real mutant branch
    (library_sut_netbox_gitea.py's add_hold_with_fault) tests `has_loan(book_id=book_id)` live, at
    request time, against the REAL loans table -- if the book was never really loaned, or was
    already returned, before this hold-create, the real SUT's precondition is false even though a
    qualifying-looking loan event happened earlier in the trace, so the branch cannot fire in
    either arm and no divergence is possible. A book can hold at most one active loan at a time
    (original.py's own "Book already has an active loan" rule), so tracking the most recent
    genuinely-successful qualifying loan-create and clearing it on any later genuinely-successful
    DELETE touching this book is sufficient to determine whether it is still active at before_idx."""
    last_qualifying_loan = None
    for k in range(before_idx):
        d = rest_events[k].get("data", {})
        method = d.get("method")
        path = (d.get("url") or "").split("?")[0]
        params = d.get("parameters") or {}
        if method == "POST" and path.rstrip("/").endswith("/loans") and 201 in _expected_codes(d):
            loan_book_key = _real_entity_key(params.get("bookId"), "bookId")
            loan_user_key = _real_entity_key(params.get("userId"), "userId")
            if loan_book_key == book_key and loan_user_key is not None and loan_user_key != holder_user_key:
                last_qualifying_loan = k
        elif method == "DELETE" and "/loans/" in path and 200 in _expected_codes(d):
            deleted_book_key = _real_entity_key(params.get("bookId"), "bookId")
            if deleted_book_key == book_key:
                last_qualifying_loan = None  # whatever loan was active on this book just ended
    return last_qualifying_loan is not None


def _hold_still_alive_before(rest_events: List[dict], holder_user_key: str, book_key: str,
                              hold_create_idx: int, before_idx: int) -> bool:
    """Stage 4.14 addition: the mutant's own `prior` search (add_hold_with_fault) only considers
    holds still present in `existing` -- the LIVE holds table -- at the moment the SECOND hold
    fires. If the first hold was itself deleted (genuinely, per its own expectedResponseCodes)
    before then, there is nothing left for `prior` to match and the branch cannot fire, regardless
    of the book's loan state."""
    for k in range(hold_create_idx + 1, before_idx):
        d = rest_events[k].get("data", {})
        method = d.get("method")
        path = (d.get("url") or "").split("?")[0]
        params = d.get("parameters") or {}
        if method == "DELETE" and "/holds/" in path and 200 in _expected_codes(d):
            deleted_user_key = _real_entity_key(params.get("userId"), "userId")
            deleted_book_key = _real_entity_key(params.get("bookId"), "bookId")
            if deleted_user_key == holder_user_key and deleted_book_key == book_key:
                return False
    return True


# ---------------------------------------------------------------------------------------------
# F2/F5 LEGACY (superseded in Stage 4.14 for F2 only -- see find_precondition_pairs below, now
# registered as the official implementation). F5's dispatch branch is untouched between the two
# versions; this is kept intact and unregistered purely as a named regression reference for F2's
# original (temporally-unchecked) precondition shape. Do not delete.
# ---------------------------------------------------------------------------------------------
def find_precondition_pairs_legacy(rest_events: List[dict], spec: dict) -> List[Tuple[int, int]]:
    """Finds (first_index, second_index) pairs among `rest_events` that satisfy F2/F5's shared
    precondition shape: two POST events at `action_path`, same `group_key_field` (same book for
    F5, same user for F2), DIFFERENT `actor_field` (different user for F5, different book for
    F2) -- both references to real, non-deliberately-nonexistent entities. For F2 specifically,
    also requires each book to already be on loan to a different user beforehand (see
    `_book_loaned_by_other_before`) -- F5 has no such extra requirement (check_F5's precondition
    is exactly "two different users hold the same book", nothing more). Returns indices into
    `rest_events` (already filtered to lib=="REST", matching how replay_driver.py enumerates
    events), in trace order, earliest-first per group.
    """
    by_group: Dict[str, List[int]] = {}
    for i, ev in enumerate(rest_events):
        d = ev.get("data", {})
        if d.get("method") != "POST" or not (d.get("url") or "").split("?")[0].endswith(spec["action_path"]):
            continue
        params = d.get("parameters") or {}
        group_key = _real_entity_key(params.get(spec["group_key_field"]), spec["group_key_field"])
        actor_key = _real_entity_key(params.get(spec["actor_field"]), spec["actor_field"])
        if group_key is None or actor_key is None:
            continue
        by_group.setdefault(group_key, []).append(i)

    pairs = []
    for group_key, indices in by_group.items():
        indices_sorted = sorted(indices)
        for a_pos in range(len(indices_sorted)):
            for b_pos in range(a_pos + 1, len(indices_sorted)):
                i, j = indices_sorted[a_pos], indices_sorted[b_pos]
                actor_i = _real_entity_key((rest_events[i]["data"].get("parameters") or {}).get(spec["actor_field"]), spec["actor_field"])
                actor_j = _real_entity_key((rest_events[j]["data"].get("parameters") or {}).get(spec["actor_field"]), spec["actor_field"])
                if actor_i is None or actor_j is None or actor_i == actor_j:
                    continue
                if spec["action_path"] == "/holds" and spec["group_key_field"] == "userId":
                    # F2 shape: group_key is the holding user, actor_i/actor_j are the two books
                    # -- enforce check_F2's full precondition, not just the hold-hold shape.
                    if not (_book_loaned_by_other_before_legacy(rest_events, actor_i, group_key, i)
                            and _book_loaned_by_other_before_legacy(rest_events, actor_j, group_key, j)):
                        continue
                pairs.append((i, j))
    return pairs


# ---------------------------------------------------------------------------------------------
# F2/F5 (official implementation, corrected in Stage 4.14 for F2, and in Stage 4.41 for F5).
# Identical to find_precondition_pairs_legacy above except BOTH branches additionally require
# the two hold-creates (i and j) to be genuinely successful (201 in their own
# expectedResponseCodes -- the legacy/initial-correction code matched deliberately-rejected
# negative-test hold-creates too, e.g. "Verify: create Hold for User 2 and Book 2 is rejected
# because the reader no longer exists") and the FIRST hold to still be alive (not already
# deleted) at the moment the second hold fires (_hold_still_alive_before) -- both mutant
# branches (library_sut_netbox_gitea.py's add_hold_with_fault, for F2 and F5 alike) read
# `existing`, the LIVE holds table, at the second hold's creation instant, so a first hold that
# was itself rejected or already deleted by then cannot be the `prior` either mutant matches.
# F2 additionally requires each book's qualifying loan to still be active (unreturned, and
# itself genuinely successful) at the hold-create that depends on it, not merely "loaned at some
# earlier point in the trace" (_book_actively_loaned_before) -- F5 has no loan precondition at
# all (check_F5's precondition is exactly "two different users hold the same book"), so only the
# shared success+liveness gate applies to it. All of this was found and confirmed by direct
# inspection of real trace data, not assumed up front: Stage 4.14's real-replay validation found
# the first two gaps for F2; Stage 4.41's structural population scan (120 overnight_research_
# campaign traces + fresh_pool.json) found F5's branch had never had either gate applied -- 180
# of 234 (77%) of its structural candidates failed the shared gate, the majority (27 of a 47-pair
# audited sample) built from deliberately-rejected negative-test hold-creates exactly like F2's
# original gap, the remainder from the first hold having already been deleted before the second
# fired.
# ---------------------------------------------------------------------------------------------
def find_precondition_pairs(rest_events: List[dict], spec: dict) -> List[Tuple[int, int]]:
    by_group: Dict[str, List[int]] = {}
    for i, ev in enumerate(rest_events):
        d = ev.get("data", {})
        if d.get("method") != "POST" or not (d.get("url") or "").split("?")[0].endswith(spec["action_path"]):
            continue
        params = d.get("parameters") or {}
        group_key = _real_entity_key(params.get(spec["group_key_field"]), spec["group_key_field"])
        actor_key = _real_entity_key(params.get(spec["actor_field"]), spec["actor_field"])
        if group_key is None or actor_key is None:
            continue
        by_group.setdefault(group_key, []).append(i)

    pairs = []
    for group_key, indices in by_group.items():
        indices_sorted = sorted(indices)
        for a_pos in range(len(indices_sorted)):
            for b_pos in range(a_pos + 1, len(indices_sorted)):
                i, j = indices_sorted[a_pos], indices_sorted[b_pos]
                actor_i = _real_entity_key((rest_events[i]["data"].get("parameters") or {}).get(spec["actor_field"]), spec["actor_field"])
                actor_j = _real_entity_key((rest_events[j]["data"].get("parameters") or {}).get(spec["actor_field"]), spec["actor_field"])
                if actor_i is None or actor_j is None or actor_i == actor_j:
                    continue
                if spec["action_path"] == "/holds":
                    # Both F2 and F5: each mutant's own `prior` search only considers holds that
                    # are (a) genuinely created (201, not a rejected negative test) and (b) still
                    # present in the LIVE holds table at the instant the second hold-create fires.
                    if 201 not in _expected_codes(rest_events[i]["data"]) or 201 not in _expected_codes(rest_events[j]["data"]):
                        continue
                    if spec["group_key_field"] == "userId":
                        # F2 shape: group_key is the holding user, actor_i/actor_j are the two
                        # books -- additionally enforce check_F2's loan precondition. actor_i's
                        # loan-active check must use before_idx=j: the real mutant's
                        # has_loan(book_id=prior["bookId"]) call evaluates the prior hold's book
                        # at the instant the SECOND hold (j) is processed, not at the first
                        # hold's own creation instant (i). Using `i` here let candidates through
                        # whose qualifying loan had already ended by j -- confirmed via real
                        # paired replay (Stage 4.38) against 3 traces where the loan ended
                        # between i and j. The first hold's book is actor_i, so its liveness
                        # check is _hold_still_alive_before(rest_events, group_key, actor_i, i, j).
                        if not (_book_actively_loaned_before(rest_events, actor_i, group_key, j)
                                and _book_actively_loaned_before(rest_events, actor_j, group_key, j)
                                and _hold_still_alive_before(rest_events, group_key, actor_i, i, j)):
                            continue
                    else:
                        # F5 shape: group_key is the book, actor_i/actor_j are the two holding
                        # users -- no loan precondition, but the first hold (held by actor_i, on
                        # the book group_key) must still be alive when the second fires.
                        if not _hold_still_alive_before(rest_events, actor_i, group_key, i, j):
                            continue
                pairs.append((i, j))
    return pairs


def _replay_with_log(starter, rest_events):
    with starter() as sut:
        rd.reset_sut(sut.base_url)
        try:
            log, id_map, checks = rd.replay_full_trace(rest_events, sut.base_url)
            return {"ok": True, "log": log, "id_map": id_map, "checks": checks, "infra_error": None}
        except rd.UnmappedIdError as e:
            return {"ok": False, "log": getattr(e, "partial_log", []), "id_map": getattr(e, "partial_id_map", {}),
                     "checks": getattr(e, "partial_checks", []), "infra_error": f"UnmappedIdError: {e}"}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "log": [], "id_map": {}, "checks": [], "infra_error": f"{type(e).__name__}: {e}"}


def evaluate_candidate_body_faults(ensemble: List[List[dict]], fault_ids=("F2", "F5")) -> dict:
    """Evaluates one ensemble (list of traces) against the requested body-type faults, mirroring
    evaluate_candidate_3fault.py's per-trace, per-fault, fresh-SUT-per-replay structure and its
    DETECTED/NOT_DETECTED/NOT_APPLICABLE/REPLAY_INCOMPLETE categories (never conflating
    NOT_APPLICABLE with NOT_DETECTED).
    """
    fault_detected = {f: False for f in fault_ids}
    fault_trace_hits = {f: [] for f in fault_ids}
    fault_applicable_traces = {f: [] for f in fault_ids}
    per_trace = []
    infra_errors = []
    t0 = time.time()

    for ti, trace in enumerate(ensemble):
        rest_events = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
        trace_record = {"trace_index": ti, "faults": {}}
        for fid in fault_ids:
            spec = FAULT_SPECS[fid]
            pairs = find_precondition_pairs(rest_events, spec)
            if not pairs:
                trace_record["faults"][fid] = {"classification": "NOT_APPLICABLE", "reason": "no precondition pair found"}
                continue

            healthy = _replay_with_log(HEALTHY_STARTERS[spec["family"]], rest_events)
            faulty = _replay_with_log(lambda a=spec["arm"]: FAULTY_STARTERS[spec["family"]](a), rest_events)
            if not healthy["ok"] or not faulty["ok"]:
                infra_errors.append({"fault": fid, "trace": ti, "healthy_err": healthy["infra_error"], "faulty_err": faulty["infra_error"]})
                trace_record["faults"][fid] = {"classification": "REPLAY_INCOMPLETE",
                                                "healthy_infra_error": healthy["infra_error"], "faulty_infra_error": faulty["infra_error"]}
                continue

            fault_applicable_traces[fid].append(ti)
            detected_here = False
            evidence = []
            for (i, j) in pairs:
                first_actor_key = _real_entity_key((rest_events[i]["data"].get("parameters") or {}).get(spec["actor_field"]), spec["actor_field"])
                second_actor_key = _real_entity_key((rest_events[j]["data"].get("parameters") or {}).get(spec["actor_field"]), spec["actor_field"])
                h_log_j = _find_log_entry(healthy["log"], rest_events, j)
                f_log_j = _find_log_entry(faulty["log"], rest_events, j)
                if h_log_j is None or f_log_j is None:
                    continue
                if h_log_j.detail.get("actual_status") != 201 or f_log_j.detail.get("actual_status") != 201:
                    continue  # precondition reached, but the write itself didn't succeed in one arm -- not this fault's signature
                h_body = h_log_j.detail.get("actual_body") or {}
                f_body = f_log_j.detail.get("actual_body") or {}
                h_val = h_body.get(spec["body_field"])
                f_val = f_body.get(spec["body_field"])
                first_real_id = healthy["id_map"].get(first_actor_key)
                second_real_id_h = healthy["id_map"].get(second_actor_key)
                first_real_id_f = faulty["id_map"].get(first_actor_key)
                second_real_id_f = faulty["id_map"].get(second_actor_key)
                healthy_correct = (second_real_id_h is not None and h_val == second_real_id_h)
                faulty_wrong = (first_real_id_f is not None and f_val == first_real_id_f and first_real_id_f != second_real_id_f)
                evidence.append({"pair": [i, j], "healthy_body_field": h_val, "faulty_body_field": f_val,
                                   "expected_second_actor_real_id": second_real_id_f, "first_actor_real_id": first_real_id_f})
                if healthy_correct and faulty_wrong:
                    detected_here = True

            if detected_here:
                fault_detected[fid] = True
                fault_trace_hits[fid].append(ti)
            trace_record["faults"][fid] = {
                "classification": "DETECTED" if detected_here else "NOT_DETECTED",
                "precondition_pairs_checked": pairs, "evidence": evidence,
            }
        per_trace.append(trace_record)

    return {
        "num_traces": len(ensemble),
        "fault_ids": list(fault_ids),
        "fault_detected": fault_detected,
        "fault_trace_hits": fault_trace_hits,
        "fault_applicable_traces": fault_applicable_traces,
        "per_trace": per_trace,
        "infra_errors": infra_errors,
        "elapsed_s": round(time.time() - t0, 2),
    }


def _find_log_entry(log, rest_events, pos):
    for entry in log:
        if entry.index == pos and entry.classification == "replayed":
            return entry
    return None
