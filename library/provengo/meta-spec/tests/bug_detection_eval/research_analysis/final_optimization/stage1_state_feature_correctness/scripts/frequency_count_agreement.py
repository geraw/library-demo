"""Stage 1, Section 6: frequency-count agreement between native markers and REST reconstruction,
extending Stage 3.7's binary-only validation. Read-only against the same 110-trace corpus Stage 3.7
used. Measures native marker RAW EVENT COUNT per feature per trace (every Ctrl/marker event of that
feature's value, not just presence) against a REST-reconstructed TRIGGERING-EVENT COUNT (every REST
event this script's logic classifies as a qualifying occurrence for that feature). These are
explicitly NOT assumed to be the same quantity -- see reconstruct_original5_from_rest.py's own
LOAN_BLOCKED docstring: the real "Rescan" bthread re-derives and re-emits LOAN_BLOCKED on every new
Loan.All event for which ANY blocked pair currently exists, not only on the specific REST event that
newly satisfies the predicate. This script measures the actual agreement rather than assuming it, and
reports whichever outcome the data shows.
"""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent
SRC_SCRIPTS = HERE.parents[1] / "full_15_fault_reassessment" / "scripts"
sys.path.insert(0, str(SRC_SCRIPTS))
from reconstruct_original5_from_rest import ORIGINAL_FIVE, path_of, expects_success, rest_events  # noqa: E402

POOLS = (
    [SRC_SCRIPTS.parents[2] / "ranking_framework_v4" / "data" / "pools_v4" / f"pool_{i}.json" for i in range(0, 3)]
    + [SRC_SCRIPTS.parents[2] / "ranking_framework_v5" / "data" / "pools_v5" / f"pool_{i}.json" for i in range(0, 8)]
    + [SRC_SCRIPTS.parents[0] / "phase_4_final_validation" / "data" / "pools_p4" / f"pool_{i}.json" for i in range(0, 10)]
    + [SRC_SCRIPTS.parents[0] / "phase_6_final_state_validation" / "data" / "pools_p6" / f"pool_{i}.json" for i in range(0, 15)]
)


def native_marker_counts(trace):
    counts = {f: 0 for f in ORIGINAL_FIVE}
    for e in trace:
        d = e.get("data") if isinstance(e, dict) else None
        if d and d.get("lib") == "Ctrl" and d.get("verb") == "marker" and d.get("value") in counts:
            counts[d["value"]] += 1
    return counts


def rest_triggering_counts(trace):
    """Count every REST event this script's own classification logic treats as a NEW qualifying
    occurrence for each feature (rising-edge style for the 4 relational features; every reactive
    recompute point for LOAN_BLOCKED, matching reconstruct()'s own per-event checks)."""
    rest = rest_events(trace)
    active_loans = {}
    active_holds = []
    active_users = set()
    active_books = set()
    counts = {f: 0 for f in ORIGINAL_FIVE}

    def holds_for_book(b):
        return [h for h in active_holds if h["bookId"] == b]

    def holds_for_user(u):
        return [h for h in active_holds if h["userId"] == u]

    def has_loan_for_user(u):
        return u in active_loans

    def has_loan_for_book(b):
        return b in active_loans.values()

    for d in rest:
        method = d.get("method")
        url = d.get("url") or ""
        path_ = path_of(url)
        p = d.get("parameters") or {}
        succeeds = expects_success(d)

        if method == "POST" and path_ == "/users":
            uid = p.get("id")
            if succeeds and uid is not None:
                active_users.add(uid)
                if len(active_loans) >= 1:
                    counts["LOAN_BLOCKED"] += 1
            continue
        if method == "DELETE" and path_ and path_.startswith("/users/"):
            uid = p.get("id")
            if succeeds and uid is not None:
                active_users.discard(uid)
            continue
        if method == "POST" and path_ == "/books":
            bid = p.get("id")
            if succeeds and bid is not None:
                active_books.add(bid)
                if len(active_loans) >= 1:
                    counts["LOAN_BLOCKED"] += 1
            continue
        if method == "DELETE" and path_ and path_.startswith("/books/"):
            bid = p.get("id")
            if succeeds and bid is not None:
                active_books.discard(bid)
            continue
        if method == "POST" and path_ == "/loans":
            userId, bookId = p.get("userId"), p.get("bookId")
            if userId is None or bookId is None:
                continue
            if not succeeds:
                if userId not in active_users or bookId not in active_books:
                    continue
                if active_loans.get(userId) == bookId:
                    continue
                if has_loan_for_user(userId) or has_loan_for_book(bookId):
                    counts["LOAN_BLOCKED"] += 1
                continue
            active_loans[userId] = bookId
            if len(active_loans) >= 1 and (len(active_users) >= 2 or len(active_books) >= 2):
                counts["LOAN_BLOCKED"] += 1
            if holds_for_book(bookId):
                counts["BOOK_LOANED_WITH_ACTIVE_HOLD"] += 1
            if any(h["userId"] == userId for h in holds_for_book(bookId)):
                counts["LOAN_AND_HOLD_SAME_PAIR"] += 1
            loan_book = active_loans.get(userId)
            if any(h["bookId"] != loan_book for h in holds_for_user(userId)):
                counts["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"] += 1
            continue
        if method == "DELETE" and path_ and path_.startswith("/loans/"):
            if not succeeds:
                continue
            uid, bid = p.get("userId"), p.get("bookId")
            if uid is not None and active_loans.get(uid) == bid:
                del active_loans[uid]
            continue
        if method == "POST" and path_ == "/holds":
            if not succeeds:
                continue
            userId, bookId, hid = p.get("userId"), p.get("bookId"), p.get("id")
            if userId is None or bookId is None:
                continue
            was_loaned = has_loan_for_book(bookId)
            active_holds.append({"id": hid, "userId": userId, "bookId": bookId})
            if len(holds_for_book(bookId)) >= 2:
                counts["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"] += 1
            if active_loans.get(userId) == bookId:
                counts["LOAN_AND_HOLD_SAME_PAIR"] += 1
            if was_loaned:
                counts["BOOK_LOANED_WITH_ACTIVE_HOLD"] += 1
            loan_book = active_loans.get(userId)
            if loan_book is not None and any(h["bookId"] != loan_book for h in holds_for_user(userId)):
                counts["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"] += 1
            continue
        if method == "DELETE" and path_ and path_.startswith("/holds/"):
            if not succeeds:
                continue
            hid = p.get("id")
            active_holds[:] = [h for h in active_holds if h.get("id") != hid]
            continue
    return counts


def extract_native(pool_path):
    out_path = HERE / "_tmp_native_counts.json"
    pool = json.loads(pool_path.read_text(encoding="utf-8"))
    rows = []
    for idx, trace in enumerate(pool):
        rows.append({"traceIndex": idx, "counts": native_marker_counts(trace)})
    return rows


def main():
    total = 0
    abs_errors = defaultdict(list)
    exact_match = {f: 0 for f in ORIGINAL_FIVE}
    native_zero_recon_nonzero = {f: 0 for f in ORIGINAL_FIVE}
    native_nonzero_recon_zero = {f: 0 for f in ORIGINAL_FIVE}
    examples = defaultdict(list)

    for pool_path in POOLS:
        if not pool_path.exists():
            continue
        pool = json.loads(pool_path.read_text(encoding="utf-8"))
        native_rows = extract_native(pool_path)
        for row in native_rows:
            idx = row["traceIndex"]
            trace = pool[idx]
            native = row["counts"]
            recon = rest_triggering_counts(trace)
            total += 1
            for f in ORIGINAL_FIVE:
                n, r = native[f], recon[f]
                abs_errors[f].append(abs(n - r))
                if n == r:
                    exact_match[f] += 1
                if n == 0 and r > 0:
                    native_zero_recon_nonzero[f] += 1
                if n > 0 and r == 0:
                    native_nonzero_recon_zero[f] += 1
                if (n != r) and len(examples[f]) < 5:
                    examples[f].append({"pool": str(pool_path.name), "traceIndex": idx, "native": n, "reconstructed": r})

    result = {
        "total_traces_checked": total,
        "per_feature": {
            f: {
                "exact_count_match_rate": exact_match[f] / total if total else None,
                "mean_absolute_error": sum(abs_errors[f]) / len(abs_errors[f]) if abs_errors[f] else None,
                "max_absolute_error": max(abs_errors[f]) if abs_errors[f] else None,
                "native_zero_but_reconstructed_nonzero": native_zero_recon_nonzero[f],
                "native_nonzero_but_reconstructed_zero": native_nonzero_recon_zero[f],
                "examples_of_disagreement": examples[f],
            }
            for f in ORIGINAL_FIVE
        },
    }
    out = HERE.parent / "data" / "frequency_count_agreement.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({f: result["per_feature"][f]["exact_count_match_rate"] for f in ORIGINAL_FIVE}, indent=2))
    print(json.dumps({f: result["per_feature"][f]["mean_absolute_error"] for f in ORIGINAL_FIVE}, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
