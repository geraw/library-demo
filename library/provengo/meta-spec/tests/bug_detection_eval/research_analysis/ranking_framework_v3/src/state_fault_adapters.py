"""Section 2.2: generic-pipeline adapters for F3, F4, C1, C3 -- all four "STATE" or "BODY+STATE"
faults (per fault_oracles.py's own docstrings) whose precondition shapes are simple enough to
plausibly occur in a naturally-sampled Provengo trace (unlike B2/B3/B4/B5/B6, deferred -- see
FAULT_PIPELINE_INTEGRATION.md in this directory for why).

Built on trace_observer.py's TraceObserver for entity-key extraction and lifecycle tracking;
reuses replay_driver.py and sut_launcher.py completely unmodified, exactly as Phase 2's
fault_pipeline_adapter.py does for F2/F5. Each fault gets its OWN finder (the precondition SHAPE
genuinely differs -- loan+2holds+return+delete vs 2-loan-reassignment vs 2-loan+filtered-read vs
2-book+delete+create) but they all end in the same shared step: replay the full trace healthy and
faulty, then compare ONE specific later read's response body between the two arms.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

SRC_DIR = Path(__file__).resolve().parent
EVAL_DIR = SRC_DIR.parents[2]  # .../bug_detection_eval
sys.path.insert(0, str(EVAL_DIR.parent / "mutation_pilot"))
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(SRC_DIR))
import replay_driver as rd  # noqa: E402  (doctoral infra, imported unmodified)
import sut_launcher as sl  # noqa: E402  (doctoral infra, imported unmodified)
from trace_observer import TraceObserver, entity_key_from_placeholder  # noqa: E402

HEALTHY_STARTERS = {
    "netbox_gitea": lambda: sl.start_netbox_gitea(None),
    "featurefuzz": lambda: sl.start_featurefuzz(None),
    "literature_v003": lambda: sl.start_literature_v003("baseline"),
}
FAULTY_STARTERS = {
    "netbox_gitea": lambda arm: sl.start_netbox_gitea(arm),
    "featurefuzz": lambda arm: sl.start_featurefuzz(arm),
    "literature_v003": lambda arm: sl.start_literature_v003(arm),
}
FAULT_FAMILY = {"F3": "netbox_gitea", "F4": "netbox_gitea", "C1": "featurefuzz", "C3": "featurefuzz",
                "B2": "literature_v003"}


def _replay_with_log(starter, rest_events, *, observe=None):
    with starter() as sut:
        rd.reset_sut(sut.base_url)
        try:
            log, id_map, checks = (observe(rd, rest_events, sut.base_url) if observe
                                  else rd.replay_full_trace(rest_events, sut.base_url))
            return {"ok": True, "log": log, "id_map": id_map, "infra_error": None}
        except rd.UnmappedIdError as e:
            return {"ok": False, "log": getattr(e, "partial_log", []), "id_map": getattr(e, "partial_id_map", {}), "infra_error": f"UnmappedIdError: {e}"}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "log": [], "id_map": {}, "infra_error": f"{type(e).__name__}: {e}"}


def _log_body_at(log, idx: int) -> Optional[dict]:
    for entry in log:
        if entry.index == idx and entry.classification == "replayed":
            return entry.detail.get("actual_body")
    return None


def _log_status_at(log, idx: int) -> Optional[int]:
    for entry in log:
        if entry.index == idx and entry.classification == "replayed":
            return entry.detail.get("actual_status")
    return None


# ---------------------------------------------------------------------------------------------
# F3 LEGACY (superseded in Stage 4.28 -- see research/stage4_diagnosis for the diagnosis. Kept
# here, fully intact and unregistered in FINDERS, purely as a named regression reference: this
# shape required BOTH holds to be CREATED strictly after the loan-create, a restriction with no
# basis in the actual mutant guard (doctoral_sut_copies/library_sut_netbox_gitea.py:102-115's
# delete_hold_with_fault only checks, AT HOLD-DELETE TIME, that the book has ever had a successful
# return, has no active loan right now, and >=1 OTHER hold on the book is still alive -- nothing
# about hold-creation order relative to the loan). It also never success-gated any write on its
# own expectedResponseCodes. Stage 4.28's offline diagnosis confirmed both defects are real on the
# 91-trace TIER2 corpus: this finder's own 4 candidates (pool_0/slot_3, pool_3/slot_4 x2,
# pool_6/slot_0) are ALL guard-violated on inspection (a false structural match, not a missed
# detection), while 3 genuinely guard-satisfied traces (pool_0/slot_2, pool_5/slot_2,
# pool_7/slot_3) produce zero candidates here, purely because of the creation-order restriction.
# Do not delete: historical evidence for Stage 4.28's diagnosis.
# ---------------------------------------------------------------------------------------------
def find_f3_candidates_legacy(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    book_creates = obs.find("POST", "/books")
    for bidx in book_creates:
        bkey = obs.write_param_key(bidx, "id", "BOOK")
        if bkey is None:
            continue
        loan_creates = [i for i in obs.find("POST", "/loans") if obs.write_param_key(i, "bookId", "BOOK") == bkey]
        hold_creates = [i for i in obs.find("POST", "/holds") if obs.write_param_key(i, "bookId", "BOOK") == bkey]
        if len(hold_creates) < 2:
            continue
        for lidx in loan_creates:
            later_holds = [h for h in hold_creates if h > lidx]
            if len(later_holds) < 2:
                continue
            uidx_key = obs.write_param_key(lidx, "userId", "USER")
            # delete_loan for this (user,book) pair, after both holds exist. NOTE: a DELETE
            # /loans/{user}/{book} path has two segments after the collection name, so it never
            # matches an endswith("/loans") suffix check -- path_suffix="" (which endswith()
            # trivially satisfies for any string) is used here to enumerate every DELETE and then
            # filter by the entity keys actually embedded in its path, not by path shape.
            dl_candidates = [i for i in obs.find("DELETE", "") if i > later_holds[1]
                              and set(obs.path_keys(i)) >= {uidx_key, bkey}]
            for dlidx in dl_candidates:
                for target_hold_idx in later_holds[:2]:
                    hold_id_key = obs.write_param_key(target_hold_idx, "id", "HOLD")
                    if hold_id_key is None:
                        continue
                    dh_candidates = [i for i in obs.find("DELETE", "") if i > dlidx and hold_id_key in obs.path_keys(i)]
                    for dhidx in dh_candidates:
                        reads = [r for r in obs.find("GET", "/holds") if r > dhidx]
                        for ridx in reads:
                            params = (obs.events[ridx].get("data") or {}).get("parameters") or {}
                            q_key = entity_key_from_placeholder(params.get("q"))
                            if q_key is not None and q_key != hold_id_key:
                                continue  # a filtered read for a DIFFERENT hold tells us nothing here
                            out.append({"book": bkey, "deleted_hold": hold_id_key, "read_idx": ridx, "filtered": q_key is not None})
    return out


# ---------------------------------------------------------------------------------------------
# F3 (official implementation, corrected in Stage 4.28 -- see the LEGACY function above for the
# exact defects this replaces). Anchors the candidate at the hold-DELETE event instead of at hold
# CREATION order, matching the mutant's actual guard precisely: at hold-delete time, (a) the book
# has had >=1 successful prior return, (b) no active loan exists on the book right now (no
# success-gated loan-create after the latest such return, up to and including this delete), and
# (c) at least one OTHER hold on the same book is still alive. Every write (book/hold/loan create,
# loan return) is success-gated via _expected_codes, so a deliberately-rejected negative-test
# operation can never manufacture a candidate, matching the fix already made for C1/F2/F4 in
# Stages 4.13/4.14.
# ---------------------------------------------------------------------------------------------
def find_f3_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    for bidx in obs.find("POST", "/books"):
        if 201 not in _expected_codes(obs, bidx):
            continue
        bkey = obs.write_param_key(bidx, "id", "BOOK")
        if bkey is None:
            continue
        hold_creates = [i for i in obs.find("POST", "/holds")
                         if obs.write_param_key(i, "bookId", "BOOK") == bkey and 201 in _expected_codes(obs, i)]
        if len(hold_creates) < 2:
            continue
        loan_creates = [i for i in obs.find("POST", "/loans")
                         if obs.write_param_key(i, "bookId", "BOOK") == bkey and 201 in _expected_codes(obs, i)]
        # NOTE: a DELETE /loans/{user}/{book} path has two segments after the collection name, so
        # it never matches an endswith("/loans") suffix check -- path_suffix="" (which endswith()
        # trivially satisfies for any string) is used to enumerate every DELETE and filter by the
        # entity keys actually embedded in its path, exactly as the legacy finder above does.
        returns = [i for i in obs.find("DELETE", "") if bkey in obs.path_keys(i)
                   and any(k.startswith("USER") for k in obs.path_keys(i)) and 200 in _expected_codes(obs, i)]
        if not returns:
            continue
        hold_keys = [obs.write_param_key(h, "id", "HOLD") for h in hold_creates]
        hold_deletes = [(k, d) for k in hold_keys if k for d in obs.find("DELETE", "") if obs.path_keys(d) == [k]]
        for hold_id_key, dhidx in hold_deletes:
            if not obs.alive_at(hold_id_key, dhidx - 1):
                continue  # not actually alive just before this delete -- not a real cancellation
            returns_before = [r for r in returns if r < dhidx]
            if not returns_before:
                continue  # book never had a successful return yet
            last_return = max(returns_before)
            if any(lc for lc in loan_creates if last_return < lc < dhidx):
                continue  # book has been reloaned since that return -- no longer "no active loan"
            siblings = [k for k in hold_keys if k and k != hold_id_key and obs.alive_at(k, dhidx - 1)]
            if not siblings:
                continue  # no surviving sibling hold -- the mutant's guard requires one
            for ridx in [r for r in obs.find("GET", "/holds") if r > dhidx]:
                params = (obs.events[ridx].get("data") or {}).get("parameters") or {}
                q_key = entity_key_from_placeholder(params.get("q"))
                if q_key is not None and q_key != hold_id_key:
                    continue  # a filtered read for a DIFFERENT hold tells us nothing here
                out.append({"book": bkey, "deleted_hold": hold_id_key, "read_idx": ridx, "filtered": q_key is not None})
    return out


def _f3_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    h_body, f_body = _log_body_at(healthy["log"], cand["read_idx"]), _log_body_at(faulty["log"], cand["read_idx"])
    if h_body is None or f_body is None:
        return None
    deleted_hold_real_id_h = healthy["id_map"].get(cand["deleted_hold"])
    deleted_hold_real_id_f = faulty["id_map"].get(cand["deleted_hold"])
    def _present(body, real_id):
        rows = body if isinstance(body, list) else [body] if isinstance(body, dict) else []
        return any(isinstance(r, dict) and r.get("id") == real_id for r in rows)
    healthy_correct = deleted_hold_real_id_h is not None and not _present(h_body, deleted_hold_real_id_h)
    faulty_wrong = deleted_hold_real_id_f is not None and _present(f_body, deleted_hold_real_id_f)
    return bool(healthy_correct and faulty_wrong)


# ---------------------------------------------------------------------------------------------
# F4 LEGACY (superseded in Stage 4.13 -- see the corrected implementation below, now registered
# as the official find_f4_candidates). Kept here, fully intact and unregistered in FINDERS, purely
# as a named regression reference: the original shape required only a loan-return-reloan-by-a-
# different-user sequence followed by a matching filtered read, with no check for whether an
# intervening return of the SAME book before the read resets the mutant's own history and makes
# manifestation impossible (Stage 4.12's "activation-only" finding: 16/25 structurally-matching
# traces in the 120-trace production pools never manifest for exactly this reason). Do not delete:
# historical evidence for Stage 4.12/4.13's diagnosis and validation.
# ---------------------------------------------------------------------------------------------
def find_f4_candidates_legacy(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    for bidx in obs.find("POST", "/books"):
        bkey = obs.write_param_key(bidx, "id", "BOOK")
        if bkey is None:
            continue
        loans_on_b = [i for i in obs.find("POST", "/loans") if obs.write_param_key(i, "bookId", "BOOK") == bkey]
        for i1, idx1 in enumerate(loans_on_b):
            u1 = obs.write_param_key(idx1, "userId", "USER")
            if u1 is None:
                continue
            d1_candidates = [d for d in obs.find("DELETE", "") if d > idx1 and set(obs.path_keys(d)) >= {u1, bkey}]
            for d1 in d1_candidates:
                for idx2 in loans_on_b:
                    if idx2 <= d1:
                        continue
                    u2 = obs.write_param_key(idx2, "userId", "USER")
                    if u2 is None or u2 == u1:
                        continue
                    reads = [r for r in obs.find("GET", "/loans") if r > idx2]
                    for ridx in reads:
                        params = (obs.events[ridx].get("data") or {}).get("parameters") or {}
                        if entity_key_from_placeholder(params.get("userId")) == u1 and entity_key_from_placeholder(params.get("bookId")) == bkey:
                            out.append({"book": bkey, "old_user": u1, "new_user": u2, "read_idx": ridx})
    return out


def _expected_codes(obs: TraceObserver, idx: int) -> List[int]:
    """The trace's own recorded expectedResponseCodes for event idx -- the same ground truth
    replay_driver.py's ExpectationCheck already treats as authoritative, used here (purely
    structurally, before any replay) to tell a successful business operation from a deliberately
    rejected one, per Stage 4.13's "ignore failed DELETE attempts" requirement."""
    d = obs.events[idx].get("data") or {}
    codes = d.get("expectedResponseCodes")
    return codes if isinstance(codes, list) else []


# ---------------------------------------------------------------------------------------------
# F4 (official implementation, corrected in Stage 4.13 -- see research/stage4_diagnosis/
# stage4_12_f4_* and stage4_13_f4_* for the diagnosis and validation history). The legacy
# implementation above recognizes the reassignment SHAPE but not whether it can actually MANIFEST:
# it never checks whether book X gets returned again (by anyone) between the reassignment loan and
# the discriminating read, which silently resets the mutant's `returned_by_book` history and makes
# the branch produce the SAME (correct) answer as healthy -- a structural "candidate" that can
# never diverge. This corrected finder requires the full genuinely-observable sequence: user A
# successfully returns book X; user B (!= A) successfully loans book X; user A issues a filtered
# GET for (A, X); and no SUCCESSFUL delete touches book X anywhere between B's loan-create and
# that read.
# ---------------------------------------------------------------------------------------------
def find_f4_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    for bidx in obs.find("POST", "/books"):
        bkey = obs.write_param_key(bidx, "id", "BOOK")
        if bkey is None:
            continue
        loans_on_b = [i for i in obs.find("POST", "/loans") if obs.write_param_key(i, "bookId", "BOOK") == bkey]
        deletes_on_b = [d for d in obs.find("DELETE", "") if bkey in obs.path_keys(d)]
        for idx1 in loans_on_b:
            if 201 not in _expected_codes(obs, idx1):
                continue
            u1 = obs.write_param_key(idx1, "userId", "USER")
            if u1 is None:
                continue
            d1_candidates = [d for d in deletes_on_b if d > idx1 and set(obs.path_keys(d)) >= {u1, bkey}
                              and 200 in _expected_codes(obs, d)]
            for d1 in d1_candidates:
                for idx2 in loans_on_b:
                    if idx2 <= d1 or 201 not in _expected_codes(obs, idx2):
                        continue
                    u2 = obs.write_param_key(idx2, "userId", "USER")
                    if u2 is None or u2 == u1:
                        continue
                    blocking_deletes = [d for d in deletes_on_b if d > idx2 and 200 in _expected_codes(obs, d)]
                    reads = [r for r in obs.find("GET", "/loans") if r > idx2]
                    for ridx in reads:
                        if any(d < ridx for d in blocking_deletes):
                            continue
                        params = (obs.events[ridx].get("data") or {}).get("parameters") or {}
                        if (entity_key_from_placeholder(params.get("userId")) == u1
                                and entity_key_from_placeholder(params.get("bookId")) == bkey):
                            out.append({"book": bkey, "old_user": u1, "new_user": u2, "read_idx": ridx})
    return out


def _f4_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    h_body, f_body = _log_body_at(healthy["log"], cand["read_idx"]), _log_body_at(faulty["log"], cand["read_idx"])
    if h_body is None or f_body is None:
        return None
    healthy_correct = isinstance(h_body, list) and len(h_body) == 0
    faulty_wrong = isinstance(f_body, list) and len(f_body) > 0
    return bool(healthy_correct and faulty_wrong)


# ---------------------------------------------------------------------------------------------
# C1 LEGACY (superseded as the production "C1" entry in Stage 4.11 -- see the generalized
# implementation below, now registered as the official find_c1_candidates/_c1_detected). Kept
# here, fully intact and unregistered in FINDERS/DETECTORS, purely as a named regression
# reference so the original narrow behavior (filtered GET /loans, then an unfiltered GET /loans,
# must still list both) can still be run and compared on demand. Do not delete: this is the
# historical evidence Stage 4.7/4.8/4.10 were validated against.
# ---------------------------------------------------------------------------------------------
def find_c1_candidates_legacy(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    loan_creates = obs.find("POST", "/loans")
    pairs = []
    for i in loan_creates:
        u = obs.write_param_key(i, "userId", "USER")
        b = obs.write_param_key(i, "bookId", "BOOK")
        if u and b:
            pairs.append((i, u, b))
    for a in range(len(pairs)):
        for bpos in range(len(pairs)):
            if a == bpos:
                continue
            i1, u1, b1 = pairs[a]
            i2, u2, b2 = pairs[bpos]
            if (u1, b1) == (u2, b2):
                continue
            after_both = max(i1, i2)
            filtered_reads = []
            for r in obs.find("GET", "/loans"):
                if r <= after_both:
                    continue
                params = (obs.events[r].get("data") or {}).get("parameters") or {}
                has_filter = any(k in params for k in ("userId", "bookId"))
                if has_filter:
                    filtered_reads.append(r)
                else:
                    if filtered_reads:
                        out.append({"loan1": (u1, b1), "loan2": (u2, b2), "filtered_read": filtered_reads[0], "unfiltered_read": r})
                    break
    # de-duplicate by unfiltered_read index (same observation point regardless of which loan pair triggered it)
    seen = set()
    dedup = []
    for c in out:
        if c["unfiltered_read"] not in seen:
            seen.add(c["unfiltered_read"])
            dedup.append(c)
    return dedup


def _c1_detected_legacy(trace, healthy, faulty, cand) -> Optional[bool]:
    h_body, f_body = _log_body_at(healthy["log"], cand["unfiltered_read"]), _log_body_at(faulty["log"], cand["unfiltered_read"])
    if h_body is None or f_body is None:
        return None
    healthy_correct = isinstance(h_body, list) and len(h_body) >= 2
    faulty_wrong = isinstance(f_body, list) and len(f_body) < 2
    return bool(healthy_correct and faulty_wrong)


# ---------------------------------------------------------------------------------------------
# C1 (official implementation, promoted in Stage 4.11 from the Stage 4.10 generalized checker --
# see research/stage4_diagnosis/stage4_7 through stage4_10 for the validation history). The
# legacy implementation directly above only recognized ONE fixed shape: a filtered GET /loans
# followed by an UNFILTERED GET /loans. Real paired SUT replay (Stage 4.7) and a static checker
# independently validated against it (Stage 4.8), then promoted into this production adapter and
# confirmed again through the real evaluator pipeline (Stage 4.10), established that C1 actually
# manifests through several further observable shapes the legacy shape alone can never see, none
# of which require an unfiltered read at all:
#   A. a second FILTERED read exposing the same loss;
#   B. an unfiltered read exposing it (the legacy shape, folded in here as its own category so
#      every manifestation path is covered uniformly by one detector);
#   C. a later DELETE on a still-genuinely-active relationship wrongly 404s, because the mutant's
#      own compaction already silently dropped it from the shared backing list;
#   D. a later POST that an existing business constraint (duplicate loan) should reject instead
#      wrongly succeeds, because the precondition check now reads the corrupted list.
# Like every other adapter in this file, the finder only identifies structural candidate shapes
# from the trace's own write events (no replay, no simulated state); correctness is decided
# entirely by the detector from the ACTUAL healthy/faulty replay logs produced by the same
# _replay_with_log/sut_launcher/replay_driver infrastructure every other adapter here already
# uses -- never from mutant internals, and never from an HTTP error alone (both categories C and
# D require a specific healthy-status/faulty-status CONTRAST, not a bare error on either side).
# ---------------------------------------------------------------------------------------------
def find_c1_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    loan_creates = obs.find("POST", "/loans")
    pairs_seen = []
    for i in loan_creates:
        u = obs.write_param_key(i, "userId", "USER")
        b = obs.write_param_key(i, "bookId", "BOOK")
        if u and b:
            pairs_seen.append((i, u, b))

    candidates: Dict[tuple, Dict[str, Any]] = {}
    for ridx in obs.find("GET", "/loans"):
        params = (obs.events[ridx].get("data") or {}).get("parameters") or {}
        has_filter = any(k in params for k in ("userId", "bookId"))
        if not has_filter:
            continue  # the trigger candidate must itself be a filtered read
        distinct_pairs_before = {(u, b) for (i, u, b) in pairs_seen if i < ridx}
        if len(distinct_pairs_before) < 2:
            continue  # need >=2 independent relationships for a filtered read to plausibly lose one

        for oidx in range(ridx + 1, len(obs.events)):
            d = obs.events[oidx].get("data") or {}
            method = d.get("method")
            # NOTE: `url` is the full "http://host:port/path" string, with no query string
            # embedded (query params live in `parameters`) -- every other finder in this file
            # matches it with .endswith(path_suffix) / substring checks for exactly this reason,
            # never by splitting into path segments on a bare split("/"), which would include the
            # scheme and host as spurious leading segments. Followed here for the same reason.
            path = (d.get("url") or "").split("?")[0].rstrip("/")
            if method == "GET" and path.endswith("/loans"):
                oparams = d.get("parameters") or {}
                cat = "A" if any(k in oparams for k in ("userId", "bookId")) else "B"
            elif method == "DELETE" and "/loans/" in path:
                cat = "C"
            elif method == "POST" and path.endswith("/loans"):
                cat = "D"
            else:
                continue
            key = (oidx, cat)
            if key not in candidates or ridx < candidates[key]["trigger_idx"]:
                candidates[key] = {"trigger_idx": ridx, "obs_idx": oidx, "category": cat}
    return list(candidates.values())


def _invert_id_map(id_map: Dict[str, int]) -> Dict[int, str]:
    return {v: k for k, v in id_map.items()}


def _loan_set_as_logical(body, inv_id_map: Dict[int, str]):
    """Translate a /loans response body's real, process-local numeric ids back to logical
    USER<n>/BOOK<n> keys, so healthy and faulty bodies (two different processes, two different
    random id spaces) can be compared by actual relationship identity instead of raw numbers.
    Returns None if the body isn't a list of loan dicts or any id can't be translated."""
    if not isinstance(body, list):
        return None
    out = set()
    for row in body:
        if not isinstance(row, dict):
            return None
        u, b = inv_id_map.get(row.get("userId")), inv_id_map.get(row.get("bookId"))
        if u is None or b is None:
            return None
        out.add((u, b))
    return out


def _c1_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    cat = cand["category"]
    oidx = cand["obs_idx"]
    if cat in ("A", "B"):
        h_body, f_body = _log_body_at(healthy["log"], oidx), _log_body_at(faulty["log"], oidx)
        if h_body is None or f_body is None:
            return None
        h_set = _loan_set_as_logical(h_body, _invert_id_map(healthy["id_map"]))
        f_set = _loan_set_as_logical(f_body, _invert_id_map(faulty["id_map"]))
        if h_set is None or f_set is None:
            return None
        return bool(h_set - f_set)  # healthy sees a relationship faulty has lost -- genuine, not an id artifact
    if cat == "C":
        h_status, f_status = _log_status_at(healthy["log"], oidx), _log_status_at(faulty["log"], oidx)
        if h_status is None or f_status is None:
            return None
        return bool(h_status == 200 and f_status == 404)
    if cat == "D":
        h_status, f_status = _log_status_at(healthy["log"], oidx), _log_status_at(faulty["log"], oidx)
        if h_status is None or f_status is None:
            return None
        return bool(h_status == 400 and f_status == 201)
    return None


# ---------------------------------------------------------------------------------------------
# C3: 2 books, delete first, create a third, read the third by id -- must be fresh, not the
# surviving second book's id with stale title.
# ---------------------------------------------------------------------------------------------
def find_c3_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    book_creates = obs.find("POST", "/books")
    for a in range(len(book_creates)):
        first_idx = book_creates[a]
        first_key = obs.write_param_key(first_idx, "id", "BOOK")
        if first_key is None:
            continue
        del_candidates = [d for d in obs.find("DELETE", "") if d > first_idx and first_key in obs.path_keys(d)]
        for didx in del_candidates:
            for c3 in book_creates:
                if c3 <= didx:
                    continue
                third_key = obs.write_param_key(c3, "id", "BOOK")
                if third_key is None:
                    continue
                # a GET /books/{id} path has an extra segment after the collection name (like the
                # DELETE paths above), so this also needs the path_suffix="" + path_keys() filter
                # rather than an endswith("/books") check.
                reads = [r for r in obs.find("GET", "") if r > c3 and third_key in obs.path_keys(r)]
                for ridx in reads:
                    out.append({"deleted_book": first_key, "third_book": third_key, "create_idx": c3, "read_idx": ridx})
    return out


def _c3_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    h_status = _log_status_at(healthy["log"], cand["read_idx"])
    f_status = _log_status_at(faulty["log"], cand["read_idx"])
    h_body = _log_body_at(healthy["log"], cand["read_idx"])
    f_body = _log_body_at(faulty["log"], cand["read_idx"])
    if h_status is None or f_status is None:
        return None
    third_create_h = _log_body_at(healthy["log"], cand["create_idx"]) or {}
    healthy_fresh = h_status == 200 and isinstance(h_body, dict)
    # faulty signature: the read for the "third" book's intended id instead surfaces the SECOND
    # (surviving) book's stale data -- observable as the title not matching what was just created.
    created_title_h = third_create_h.get("title") if isinstance(third_create_h, dict) else None
    faulty_stale = (f_status == 200 and isinstance(f_body, dict) and created_title_h is not None
                    and f_body.get("title") != created_title_h)
    return bool(healthy_fresh and not (isinstance(h_body, dict) and created_title_h is not None and h_body.get("title") != created_title_h)
                and faulty_stale)


# ---------------------------------------------------------------------------------------------
# B2: a "crossed" shape -- u1 loans b1, u2 loans b2, u1 holds b2, u2 holds b1 -- turned out NOT
# rare (confirmed 69/220 real traces have this base shape before this adapter was written, by a
# direct scan -- not assumed), so unlike B3/B4/B5/B6 (whose fault_oracles.py precondition
# docstrings specify much longer, precisely-ordered multi-step dances with no such base-shape
# evidence checked), this one was judged worth wiring in. Finder requires the crossed shape, a
# delete of book b2 afterward, and a later GET /loans filtered to the UNTOUCHED (u1, b1) pair.
# ---------------------------------------------------------------------------------------------
def find_b2_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    out = []
    loans = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/loans")]
    holds = [(i, obs.write_param_key(i, "userId", "USER"), obs.write_param_key(i, "bookId", "BOOK"))
             for i in obs.find("POST", "/holds")]
    loans = [(i, u, b) for i, u, b in loans if u and b]
    holds = [(i, u, b) for i, u, b in holds if u and b]
    for li1, u1, b1 in loans:
        for li2, u2, b2 in loans:
            if u1 == u2 or b1 == b2:
                continue
            h1 = [hi for hi, hu, hb in holds if hu == u1 and hb == b2]
            h2 = [hi for hi, hu, hb in holds if hu == u2 and hb == b1]
            if not h1 or not h2:
                continue
            cross_done = max(li1, li2, h1[0], h2[0])
            del_b2 = [d for d in obs.find("DELETE", "") if d > cross_done and b2 in obs.path_keys(d)]
            for didx in del_b2:
                reads = [r for r in obs.find("GET", "/loans") if r > didx]
                for ridx in reads:
                    params = (obs.events[ridx].get("data") or {}).get("parameters") or {}
                    if entity_key_from_placeholder(params.get("userId")) == u1 and entity_key_from_placeholder(params.get("bookId")) == b1:
                        out.append({"u1": u1, "b1": b1, "u2": u2, "b2": b2, "read_idx": ridx})
    return out


def _b2_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    h_body, f_body = _log_body_at(healthy["log"], cand["read_idx"]), _log_body_at(faulty["log"], cand["read_idx"])
    if h_body is None or f_body is None:
        return None
    healthy_correct = isinstance(h_body, list) and len(h_body) == 1
    faulty_wrong = isinstance(f_body, list) and len(f_body) == 0
    return bool(healthy_correct and faulty_wrong)


FINDERS = {"F3": find_f3_candidates, "F4": find_f4_candidates, "C1": find_c1_candidates, "C3": find_c3_candidates,
           "B2": find_b2_candidates}
DETECTORS = {"F3": _f3_detected, "F4": _f4_detected, "C1": _c1_detected, "C3": _c3_detected, "B2": _b2_detected}
# Stage 4.11: "C1" above is now the promoted, generalized implementation (4 manifestation
# categories; see its docstring/comment block). "C1_GENERALIZED" is no longer a separate
# registration -- there is exactly one "C1" entry, exactly one fault ID, counted exactly once by
# every caller of FINDERS/DETECTORS/FAULT_FAMILY. The pre-promotion behavior is preserved,
# unregistered, as find_c1_candidates_legacy/_c1_detected_legacy above, for regression comparison
# only -- it is never looked up through these dicts.


def evaluate_candidate_state_faults(ensemble: List[List[dict]], fault_ids=("F3", "F4", "C1", "C3", "B2")) -> dict:
    """Same per-trace, per-fault, fresh-SUT-per-replay structure and status vocabulary as Phase
    2's evaluate_candidate_body_faults -- DETECTED/NOT_DETECTED/NOT_APPLICABLE/REPLAY_INCOMPLETE,
    never conflating NOT_APPLICABLE with NOT_DETECTED."""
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
