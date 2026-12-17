"""
Phase 8 reachability triage: scans existing Trace pools already on disk for the 7 (+2 sibling)
candidate State Features Phase 7 prioritized. READ-ONLY: loads JSON trace files and evaluates
predicates in-process; writes no protected file, generates no new traces, runs no replay.

Predicate logic follows the same approach as the existing, unmodified
real_fault_detection_sprint/src/seven_feature_evaluator.js (replay each trace's own recorded REST
events through a minimal in-memory relationship model, gate every state transition on the event's
own expectedResponseCodes via expectsSuccess(), identity by the model-local id fields already in
the trace's `parameters` field -- this is why the RTV-placeholder issue that caused the Phase 3
UnmappedIdError does not affect this script: parameters.{id,userId,bookId} are always the already-
resolved model-local integers, never the unresolved "@{BOOKn}" strings that appear in body/url).

Business logic constants (NUMBER_OF_USERS = NUMBER_OF_BOOKS = 4) confirmed directly in
library/provengo/spec/js/lib_stories.js:3-4.
"""
import json
import os
import re
import sys
from collections import defaultdict

CANDIDATES = [
    "DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD",
    "ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT",
    "ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_LOOSE",
    "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS",
    "HOLD_CREATED_WHILE_BOOK_ON_LOAN",
    "HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED",
    "SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN",
    "LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR",
    "HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR",
    "USER_RELOANS_SAME_BOOK_AFTER_RETURN",
]

# existing retained + original features, recomputed here only for overlap cross-referencing
EXISTING_FOR_OVERLAP = [
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_LOANED_WITH_ACTIVE_HOLD",
]


def path_of(url):
    try:
        return "/" + url.split("://")[1].split("/", 1)[1].split("?")[0]
    except Exception:
        return None


def expects_success(d):
    codes = d.get("expectedResponseCodes")
    if not isinstance(codes, list) or len(codes) == 0:
        return False
    return all(isinstance(c, (int, float)) and 200 <= c < 300 for c in codes)


def rest_events(trace):
    out = []
    for e in trace:
        d = e.get("data") if isinstance(e, dict) else None
        if d and d.get("lib") == "REST":
            out.append(d)
    return out


def looks_like_trace_pool(obj):
    return (
        isinstance(obj, list) and len(obj) > 0 and isinstance(obj[0], list) and len(obj[0]) > 0
        and isinstance(obj[0][0], dict) and isinstance(obj[0][0].get("data"), dict)
        and "lib" in obj[0][0]["data"]
    )


def evaluate_trace(trace):
    """Returns dict: predicate -> True/False, plus a few evidence fields for occurrences."""
    rest = rest_events(trace)
    active_loans = {}          # userId -> bookId
    active_holds = []          # list of {id, userId, bookId}
    hit = {k: False for k in CANDIDATES + EXISTING_FOR_OVERLAP}
    evidence = defaultdict(list)

    ever_loaned_book_by_user = defaultdict(set)   # userId -> set(bookId) ever loaned
    ever_returned_pairs = set()                   # (userId,bookId) ever returned
    pending_hold_while_free = {}                  # (userId,bookId) -> True if hold created while book was free

    # per-entity delete-blocking tracking for P1/P2
    last_rejected_both_blocked = {}   # ("book"|"user", id) -> True once seen
    strict_ok = {}                    # ("book"|"user", id) -> candidate for strict-immediate check

    def holds_for_book(b):
        return [h for h in active_holds if h["bookId"] == b]

    def holds_for_user(u):
        return [h for h in active_holds if h["userId"] == u]

    def has_loan_for_book(b):
        return b in active_loans.values()

    def has_loan_for_user(u):
        return u in active_loans

    def has_hold_for_book(b):
        return len(holds_for_book(b)) > 0

    def has_hold_for_user(u):
        return len(holds_for_user(u)) > 0

    for d in rest:
        p = d.get("parameters") or {}
        path_ = path_of(d.get("url", ""))
        if not path_:
            continue
        method = d.get("method")
        succeeds = expects_success(d)

        # ---- DELETE /books/, DELETE /users/ ----
        if method == "DELETE" and path_.startswith("/books/"):
            bid = p.get("id")
            if bid is None:
                continue
            both_blocked_now = has_loan_for_book(bid) and has_hold_for_book(bid)
            one_blocked_now = has_loan_for_book(bid) != has_hold_for_book(bid)
            if not succeeds:
                if both_blocked_now:
                    hit["DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD"] = True
                    evidence["DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD"].append(("book", bid))
                    last_rejected_both_blocked[("book", bid)] = True
                elif one_blocked_now and last_rejected_both_blocked.get(("book", bid)):
                    strict_ok[("book", bid)] = True
            else:
                key = ("book", bid)
                if last_rejected_both_blocked.get(key) and not has_loan_for_book(bid) and not has_hold_for_book(bid):
                    hit["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_LOOSE"] = True
                    evidence["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_LOOSE"].append(key)
                    if strict_ok.get(key):
                        hit["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT"] = True
                        evidence["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT"].append(key)
            continue
        if method == "DELETE" and path_.startswith("/users/"):
            uid = p.get("id")
            if uid is None:
                continue
            both_blocked_now = has_loan_for_user(uid) and has_hold_for_user(uid)
            one_blocked_now = has_loan_for_user(uid) != has_hold_for_user(uid)
            if not succeeds:
                if both_blocked_now:
                    hit["DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD"] = True
                    evidence["DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD"].append(("user", uid))
                    last_rejected_both_blocked[("user", uid)] = True
                elif one_blocked_now and last_rejected_both_blocked.get(("user", uid)):
                    strict_ok[("user", uid)] = True
            else:
                key = ("user", uid)
                if last_rejected_both_blocked.get(key) and not has_loan_for_user(uid) and not has_hold_for_user(uid):
                    hit["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_LOOSE"] = True
                    evidence["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_LOOSE"].append(key)
                    if strict_ok.get(key):
                        hit["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT"] = True
                        evidence["ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT"].append(key)
            continue

        # ---- DELETE /loans/, DELETE /holds/ ----
        if method == "DELETE" and path_.startswith("/loans/"):
            if not succeeds:
                continue
            userId, bookId = p.get("userId"), p.get("bookId")
            if active_loans.get(userId) == bookId:
                # same-pair survival check (P6b) BEFORE removing the loan
                if bookId is not None and userId is not None:
                    pair_hold = [h for h in active_holds if h["userId"] == userId and h["bookId"] == bookId]
                    if pair_hold:
                        # LOAN_AND_HOLD_SAME_PAIR precondition held; now the loan half is removed.
                        hit["HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR"] = True
                        evidence["HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR"].append((userId, bookId))
                active_loans.pop(userId, None)
                ever_returned_pairs.add((userId, bookId))
            continue
        if method == "DELETE" and path_.startswith("/holds/"):
            if not succeeds:
                continue
            hid = p.get("id")
            idx = next((i for i, h in enumerate(active_holds) if h["id"] == hid), None)
            if idx is not None:
                removed = active_holds.pop(idx)
                u, b = removed["userId"], removed["bookId"]
                if active_loans.get(u) == b:
                    hit["LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR"] = True
                    evidence["LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR"].append((u, b))
            continue

        # ---- POST /loans ----
        if method == "POST" and path_ == "/loans":
            userId, bookId = p.get("userId"), p.get("bookId")
            if not succeeds:
                continue
            if userId is None or bookId is None:
                continue
            # P7: same-book re-loan after this user's own prior return of this exact book
            if (userId, bookId) in ever_returned_pairs:
                hit["USER_RELOANS_SAME_BOOK_AFTER_RETURN"] = True
                evidence["USER_RELOANS_SAME_BOOK_AFTER_RETURN"].append((userId, bookId))
            ever_loaned_book_by_user[userId].add(bookId)
            # resolve pending "hold created while book was free" markers for this book
            for (hu, hb), flag in list(pending_hold_while_free.items()):
                if hb == bookId and hu != userId and flag:
                    hit["HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED"] = True
                    evidence["HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED"].append((hu, hb, userId))
                    pending_hold_while_free[(hu, hb)] = False  # count once per hold instance
            active_loans[userId] = bookId
            # existing-feature overlap recompute
            if holds_for_book(bookId):
                hit["BOOK_LOANED_WITH_ACTIVE_HOLD"] = True
            if any(h["userId"] == userId for h in holds_for_book(bookId)):
                hit["LOAN_AND_HOLD_SAME_PAIR"] = True
            loan_book = active_loans.get(userId)
            if any(h["bookId"] != loan_book for h in holds_for_user(userId)):
                hit["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"] = True
            if len(set(active_loans.values())) == 4:
                hit["SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN"] = True
                evidence["SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN"].append(tuple(sorted(active_loans.items())))
            continue

        # ---- POST /holds ----
        if method == "POST" and path_ == "/holds":
            if not succeeds:
                continue
            userId, bookId, hid = p.get("userId"), p.get("bookId"), p.get("id")
            if userId is None or bookId is None:
                continue
            was_loaned = has_loan_for_book(bookId)
            loaner_id = next((u for u, b in active_loans.items() if b == bookId), None)
            if was_loaned and loaner_id != userId:
                hit["HOLD_CREATED_WHILE_BOOK_ON_LOAN"] = True
                evidence["HOLD_CREATED_WHILE_BOOK_ON_LOAN"].append((userId, bookId, loaner_id))
            if not was_loaned:
                pending_hold_while_free[(userId, bookId)] = True
            active_holds.append({"id": hid, "userId": userId, "bookId": bookId})
            if len(holds_for_user(userId)) >= 1:
                distinct_books = {h["bookId"] for h in holds_for_user(userId)}
                if len(distinct_books) >= 2:
                    hit["USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS"] = True
                    evidence["USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS"].append((userId, tuple(sorted(distinct_books))))
            if len(holds_for_book(bookId)) >= 2:
                hit["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"] = True
            if active_loans.get(userId) == bookId:
                hit["LOAN_AND_HOLD_SAME_PAIR"] = True
            if was_loaned:
                hit["BOOK_LOANED_WITH_ACTIVE_HOLD"] = True
            loan_book = active_loans.get(userId)
            if loan_book is not None and any(h["bookId"] != loan_book for h in holds_for_user(userId)):
                hit["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"] = True
            continue

        # mark "strict immediate" candidates: track that a relation removal happened right
        # before a delete success is already handled by last_rejected_both_blocked +
        # checking both false at success time (LOOSE). For STRICT we additionally require that
        # the delete attempt was retried (rejected again) after clearing only one relation --
        # approximated here by requiring the loose condition AND that there was at least one
        # intervening rejected delete attempt on the same entity between the two relation
        # removals. Given full sequence tracking complexity, STRICT is reported as a subset
        # flag only when an explicit second rejection was observed (see DELETE handlers above
        # via last_rejected_both_blocked reuse) -- documented as an approximation in the report.

    return hit, evidence


def classify(count_traces, count_pools_total):
    if count_traces > 0:
        return "OBSERVED"
    return "NOT_OBSERVED_IN_EXISTING_POOLS"


def main():
    args = sys.argv[1:]
    matrix_path = None
    if args and args[0] == "--matrix":
        matrix_path = args[1]
        roots = args[2:]
    else:
        roots = args
    results = {k: {"trace_hits": 0, "distinct_pools": set(), "examples": []} for k in CANDIDATES + EXISTING_FOR_OVERLAP}
    files_scanned = []
    files_skipped_not_trace_shaped = []
    files_failed = []
    total_traces = 0
    matrix_rows = [] if matrix_path else None

    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                if not fn.endswith(".json"):
                    continue
                fp = os.path.join(dirpath, fn)
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        obj = json.load(f)
                except Exception as e:
                    files_failed.append((fp, str(e)))
                    continue
                if not looks_like_trace_pool(obj):
                    files_skipped_not_trace_shaped.append(fp)
                    continue
                files_scanned.append((fp, len(obj)))
                for idx, trace in enumerate(obj):
                    total_traces += 1
                    try:
                        hit, evidence = evaluate_trace(trace)
                    except Exception as e:
                        files_failed.append((fp + f"#trace{idx}", repr(e)))
                        continue
                    for k, v in hit.items():
                        if v:
                            results[k]["trace_hits"] += 1
                            results[k]["distinct_pools"].add(fp)
                            if len(results[k]["examples"]) < 5:
                                results[k]["examples"].append({
                                    "pool_file": fp, "trace_index": idx,
                                    "evidence": evidence.get(k, [])[:3],
                                })
                    if matrix_rows is not None:
                        matrix_rows.append({"file": fp, "trace_index": idx, **hit})
                del obj

    if matrix_path:
        with open(matrix_path, "w", encoding="utf-8") as mf:
            json.dump(matrix_rows, mf)

    out = {
        "files_scanned": len(files_scanned),
        "total_traces": total_traces,
        "files_skipped_not_trace_shaped": len(files_skipped_not_trace_shaped),
        "files_failed": files_failed,
        "per_file_trace_counts": [{"file": f, "traces": n} for f, n in files_scanned],
        "results": {
            k: {
                "trace_hits": v["trace_hits"],
                "distinct_pool_files": len(v["distinct_pools"]),
                "examples": v["examples"],
            } for k, v in results.items()
        },
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
