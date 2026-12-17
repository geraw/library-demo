"""Stage 1.2, Section 5: an INDEPENDENT reference reconstruction, written fresh from business
semantics (not adapted from seven_feature_evaluator.js / advanced_feature_evaluator.js), for the
2 "additional" features and (as a cross-check) the 5 "advanced" features. The original 5 already
have an independent reference (reconstruct_original5_from_rest.py vs. the native marker ground
truth) built in a prior stage -- not duplicated here.

Independently-derived semantics (from dal.js/lib_stories.js business rules: one active loan per
user, one borrower per book, holds unconstrained):

CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS: two distinct users u1, u2 each currently hold an active
loan (necessarily on different books, by the loan-exclusivity rule), AND u1 currently has an
active HOLD on u2's loaned book, AND u2 currently has an active HOLD on u1's loaned book, at the
same simultaneous moment in time (not just at any time independently).

USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK: a user who has, at some earlier point, successfully
returned (deleted) a loan, later successfully creates a NEW loan on a book that is not identical
to ANY book that user has EVER successfully loaned before (full history, not just the immediately
preceding one).
"""
from __future__ import annotations
import json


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


def independent_reconstruct(trace):
    rest = rest_events(trace)
    active_loans = {}          # userId -> bookId
    active_holds = []          # list of {id, userId, bookId}
    ever_loaned_books = {}     # userId -> set(bookId) -- FULL history, independent of "returned" guard
    ever_returned = set()      # userId who has EVER had a loan successfully deleted
    hit = {"CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS": False, "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK": False}

    def holds_for_user(u):
        return [h for h in active_holds if h["userId"] == u]

    def check_crossed():
        users = list(active_loans.keys())
        for i, u1 in enumerate(users):
            for u2 in users[i + 1:]:
                b1, b2 = active_loans[u1], active_loans[u2]
                u1_holds_b2 = any(h["bookId"] == b2 for h in holds_for_user(u1))
                u2_holds_b1 = any(h["bookId"] == b1 for h in holds_for_user(u2))
                if u1_holds_b2 and u2_holds_b1:
                    hit["CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS"] = True
                    return

    for d in rest:
        method = d.get("method")
        path_ = path_of(d.get("url") or "")
        p = d.get("parameters") or {}
        succeeds = expects_success(d)

        if method == "POST" and path_ == "/loans":
            userId, bookId = p.get("userId"), p.get("bookId")
            if userId is None or bookId is None or not succeeds:
                continue
            if userId in ever_returned and bookId not in ever_loaned_books.get(userId, set()):
                hit["USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"] = True
            active_loans[userId] = bookId
            ever_loaned_books.setdefault(userId, set()).add(bookId)
            check_crossed()
            continue

        if method == "DELETE" and path_ and path_.startswith("/loans/"):
            if not succeeds:
                continue
            uid, bid = p.get("userId"), p.get("bookId")
            if uid is not None and active_loans.get(uid) == bid:
                del active_loans[uid]
                ever_returned.add(uid)
            continue

        if method == "POST" and path_ == "/holds":
            if not succeeds:
                continue
            userId, bookId, hid = p.get("userId"), p.get("bookId"), p.get("id")
            if userId is None or bookId is None:
                continue
            active_holds.append({"id": hid, "userId": userId, "bookId": bookId})
            check_crossed()
            continue

        if method == "DELETE" and path_ and path_.startswith("/holds/"):
            if not succeeds:
                continue
            hid = p.get("id")
            active_holds[:] = [h for h in active_holds if h.get("id") != hid]
            continue

    return hit


if __name__ == "__main__":
    import sys
    trace = json.load(open(sys.argv[1], encoding="utf-8"))
    print(json.dumps(independent_reconstruct(trace), indent=2))
