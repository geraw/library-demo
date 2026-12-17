"""Stage 3.7, Task (decision 4/5): attempt a faithful, REST-event-only reconstruction of the five
ORIGINAL state features, for use on generator-produced (pure-REST, no live BThread run) candidate
traces such as the B2/B3 triggers, which cannot emit the real Ctrl/marker events the production
detector (`ensemble-code.js::stateFeaturesHitByTraceSet`, confirmed at
extract_pool_features.js:36) relies on.

Source of truth for the real predicate logic: `library/provengo/spec/js/lib_stories.js:388-470`
(read-only, not modified). Each of the five features is emitted by a dedicated bthread that fires
on a Loan.All or Hold.All DAL event and checks a simple relational predicate over the CURRENTLY
ACTIVE loans/holds -- exactly the kind of state this campaign has already reconstructed from REST
events for other features (Phase 8's reachability_scan.py, Phase 9's advanced_feature_evaluator.js,
the sprint's seven_feature_evaluator.js). Four of five (BOOK_LOANED_WITH_ACTIVE_HOLD,
BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, LOAN_AND_HOLD_SAME_PAIR, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS) are
reused directly from Phase 8's reachability_scan.py EXISTING_FOR_OVERLAP logic (already written,
just never validated against real marker ground truth -- that validation is this script's other
job, see validate_reconstruction_against_markers.py).

LOAN_BLOCKED is new logic: lib_stories.js's markLoanBlockedSubConditions/...ViaBothRescan bthreads
fire whenever the DAL's own "UserBook.CannotCreateLoan" query recognizes a blocked pair -- this can
include pairs for which no REST attempt was ever actually recorded in the trace (the "Rescan"
bthread re-derives blocked-ness for ALL pairs on every new Loan.All event, not just an explicitly
attempted one). A REST-only reconstruction can only see explicit rejected POST /loans attempts, so
it is a strictly WEAKER signal in theory. Whether this gap matters in practice (i.e. whether real
generated traces always do include an explicit rejected attempt whenever the condition arises) is
an empirical question this stage's validation script answers directly, not assumed.

For each attempted POST /loans with a non-2xx expectedResponseCodes, classify using the SAME
tracked active_loans/active_holds state already used for the other four features (not from the
human-readable "description" field, which is sampling-debug metadata the real model does not
guarantee machine-readably -- the whole point is to prove this is derivable from the SAME
structural fields every other adapter in this campaign already relies on: method/url/parameters).
"""
from __future__ import annotations
import json
from collections import defaultdict

ORIGINAL_FIVE = [
    "LOAN_BLOCKED",
    "BOOK_LOANED_WITH_ACTIVE_HOLD",
    "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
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


def reconstruct(trace):
    """Returns {feature: bool} for the 5 original features, reconstructed purely from REST
    events (method/url/parameters + expectedResponseCodes), plus a 'loan_blocked_evidence' list
    documenting exactly which rejected attempts were classified as LOAN_BLOCKED and why."""
    rest = rest_events(trace)
    active_loans = {}          # userId -> bookId
    active_holds = []          # list of {id, userId, bookId}
    active_users = set()
    active_books = set()
    hit = {k: False for k in ORIGINAL_FIVE}
    loan_blocked_evidence = []

    def holds_for_book(b):
        return [h for h in active_holds if h["bookId"] == b]

    def holds_for_user(u):
        return [h for h in active_holds if h["userId"] == u]

    def has_loan_for_book(b):
        return b in active_loans.values()

    def has_loan_for_user(u):
        return u in active_loans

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
                # UserBook.CannotCreateLoan is a DERIVED relation: creating a new user instantly
                # adds a new candidate pair (uid, b) for every book b that currently has an
                # active loan by someone else -- confirmed empirically (pools_v5/pool_4 trace 5):
                # the real marker fired immediately after a BOOK creation with no new loan at
                # all, which is only explainable if new entities (not just new loans) can
                # populate this derived set and re-trigger markLoanBlockedSubConditions.
                if len(active_loans) >= 1:
                    hit["LOAN_BLOCKED"] = True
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
                    hit["LOAN_BLOCKED"] = True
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
                # Rejected attempt. The real "UserBook.CannotCreateLoan" DAL query only ever
                # considers pairs where BOTH entities currently exist (mirrored here via
                # active_users/active_books), and lib_stories.js's own handler early-returns when
                # this EXACT pair already holds the loan (a redundant duplicate attempt, not a
                # "blocked by competing state" case) -- both guards are required to match real
                # marker semantics, confirmed empirically against ground truth (see
                # validate_reconstruction_against_markers.py).
                if userId not in active_users or bookId not in active_books:
                    continue
                if active_loans.get(userId) == bookId:
                    continue
                via_user = has_loan_for_user(userId)
                via_book = has_loan_for_book(bookId)
                if via_user or via_book:
                    hit["LOAN_BLOCKED"] = True
                    loan_blocked_evidence.append(
                        {"userId": userId, "bookId": bookId, "via_user": via_user, "via_book": via_book}
                    )
                continue
            # Successful loan creation -- existing-feature recompute (Phase 8 logic, reused).
            active_loans[userId] = bookId
            # LOAN_BLOCKED: lib_stories.js's markLoanBlockedSubConditions/...ViaBothRescan fire on
            # the DAL's reactive "UserBook.CannotCreateLoan" derived query, which is recomputed
            # over EVERY currently-existing (user,book) pair, not only ones a REST call actually
            # attempted. Root-caused empirically (not guessed): a real trace (pools_v4/pool_0,
            # trace 0) showed the marker firing the instant the FIRST loan was ever created, with
            # zero rejected-loan REST events anywhere nearby -- because as soon as one loan
            # (u0,b0) exists, ANY other currently-existing user u!=u0 forms a pair (u,b0) blocked
            # "viaBook", and any other existing book b!=b0 forms (u0,b) blocked "viaUser"; given
            # this model's 4 users/4 books, that is true almost as soon as a second user or book
            # exists alongside the loan. The condition is simply: at least one active loan AND at
            # least one OTHER existing user or book to form the cross pair.
            if len(active_loans) >= 1 and (len(active_users) >= 2 or len(active_books) >= 2):
                hit["LOAN_BLOCKED"] = True
            if holds_for_book(bookId):
                hit["BOOK_LOANED_WITH_ACTIVE_HOLD"] = True
            if any(h["userId"] == userId for h in holds_for_book(bookId)):
                hit["LOAN_AND_HOLD_SAME_PAIR"] = True
            loan_book = active_loans.get(userId)
            if any(h["bookId"] != loan_book for h in holds_for_user(userId)):
                hit["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"] = True
            continue

        if method == "DELETE" and path_ and path_.startswith("/loans/"):
            # delete_loan(user, book) -- remove from active_loans only on a SUCCESSFUL delete of
            # the CURRENTLY tracked pair. A rejected delete (e.g. "loan no longer exists", which
            # real traces generate often as negative tests on stale ids) must have zero effect --
            # confirmed as a real bug via empirical validation: an unguarded removal here was
            # wiping out a different, still-active loan for the same user id that a prior rejected
            # delete coincidentally named by parameters.userId.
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
                hit["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"] = True
            if active_loans.get(userId) == bookId:
                hit["LOAN_AND_HOLD_SAME_PAIR"] = True
            if was_loaned:
                hit["BOOK_LOANED_WITH_ACTIVE_HOLD"] = True
            loan_book = active_loans.get(userId)
            if loan_book is not None and any(h["bookId"] != loan_book for h in holds_for_user(userId)):
                hit["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"] = True
            continue

        if method == "DELETE" and path_ and path_.startswith("/holds/"):
            if not succeeds:
                continue
            hid = p.get("id")
            active_holds[:] = [h for h in active_holds if h.get("id") != hid]
            continue

    return hit, loan_blocked_evidence


if __name__ == "__main__":
    import sys
    tp = sys.argv[1] if len(sys.argv) > 1 else None
    if tp:
        trace = json.load(open(tp, encoding="utf-8"))
        h, ev = reconstruct(trace)
        print(json.dumps({"hit": h, "loan_blocked_evidence": ev}, indent=2))
