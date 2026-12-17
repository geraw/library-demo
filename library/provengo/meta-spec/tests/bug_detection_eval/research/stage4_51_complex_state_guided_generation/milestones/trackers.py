"""Stage 4.51 section 4: progressive milestone trackers for B1-B6.

Separate from the generic State motifs (../motifs/) and from the official R50 Log scorer
(ensemble-code.js, never imported here). Each tracker IS allowed to use the exact validated
activation sequence's own structure (per-fault role assignment: "the original loaner",
"the stale owner", "the relay book") -- this is diagnostic instrumentation to measure
experimental progress, not a generic reusable State.

Each milestones_B*(trace) returns {"level": int, "max_level": 5, "detail": {...}} where level is
the highest milestone reached (0 = none). Level 5 ("complete structural activation opportunity")
is the "structural preflight" gate Stage 4.51 section 8 asks for: a trace below level 5 is never
worth the cost of a real SUT replay for that fault. Reaching level 5 is NOT itself a confirmed
detection -- confirmation requires live replay (see ../replay_and_detect.py); do not count partial
or even full structural progress as a confirmed detection (the task's own explicit instruction).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motifs"))
from common import hold_intervals, intervals_overlap, loan_intervals  # noqa: E402


def _by_book(intervals: list[dict]) -> dict:
    out: dict = {}
    for iv in intervals:
        out.setdefault(iv["bookId"], []).append(iv)
    return out


def _open_at(iv: dict, idx: int, end_default: int) -> bool:
    end = iv["end_idx"] if iv["end_idx"] is not None else end_default
    return iv["start_idx"] <= idx < end


def milestones_B1(trace: list[dict]) -> dict:
    """L1 loan+1 hold on the SAME book simultaneously (corrected per Stage 4.51 section 2: the
    initial loan must be on the same book as the holds, not an unrelated book).
    L2 full ticket formation (loan + >=2 distinct holders, same book).
    L3 handoff completed (a former holder on that book receives a new loan on it after the
       original loan and one hold are released).
    L4 stale owner given an UNRELATED loan (the original loaner holds a loan on a DIFFERENT
       book while this book still has >=1 hold open).
    L5 last hold on the book releases while L4 still holds, AND a fresh (previously uninvolved)
       user later attempts a loan on the now-free book -- full structural opportunity."""
    n = len(trace)
    holds = _by_book(hold_intervals(trace))
    loans = _by_book(loan_intervals(trace))
    best = {"level": 0, "detail": {}}

    for book in set(holds) | set(loans):
        book_loans = sorted(loans.get(book, []), key=lambda x: x["start_idx"])
        book_holds = sorted(holds.get(book, []), key=lambda x: x["start_idx"])
        if not book_loans or not book_holds:
            continue
        original_loan = book_loans[0]
        original_loaner = original_loan["userId"]

        l1 = any(_open_at(original_loan, h["start_idx"], n) for h in book_holds)
        if not l1:
            continue
        level, detail = 1, {"book": book, "original_loaner": original_loaner}

        two_holders_idx = None
        for i, h in enumerate(book_holds):
            concurrent = [h2 for h2 in book_holds if h2 is not h and intervals_overlap(h, h2, n)]
            if concurrent and _open_at(original_loan, h["start_idx"], n):
                two_holders_idx = h["start_idx"]
                break
        if two_holders_idx is None:
            best = max(best, {"level": level, "detail": detail}, key=lambda x: x["level"])
            continue
        level = 2

        handoff_idx = None
        former_holders = {h["userId"] for h in book_holds}
        for l in book_loans[1:]:
            if l["userId"] in former_holders and l["start_idx"] > two_holders_idx:
                handoff_idx = l["start_idx"]
                break
        if handoff_idx is None:
            best = max(best, {"level": level, "detail": detail}, key=lambda x: x["level"])
            continue
        level = 3

        remaining_holds_open = [h for h in book_holds if h["end_idx"] is None or h["end_idx"] > handoff_idx]
        unrelated_loan_idx = None
        for l in loans.get(None, []) + [l for bk, lst in loans.items() if bk != book for l in lst]:
            if l["userId"] == original_loaner and l["start_idx"] > handoff_idx and remaining_holds_open:
                unrelated_loan_idx = l["start_idx"]
                break
        if unrelated_loan_idx is None:
            best = max(best, {"level": level, "detail": detail}, key=lambda x: x["level"])
            continue
        level = 4

        last_release_idx = max((h["end_idx"] for h in book_holds if h["end_idx"] is not None), default=None)
        all_closed_after = last_release_idx is not None and all(
            h["end_idx"] is not None and h["end_idx"] <= last_release_idx for h in book_holds)
        fresh_loan_attempt = None
        involved_users = {original_loaner} | {h["userId"] for h in book_holds}
        if all_closed_after:
            for l in book_loans:
                if l["userId"] not in involved_users and l["start_idx"] > last_release_idx:
                    fresh_loan_attempt = l["start_idx"]
                    break
        if fresh_loan_attempt is not None:
            level = 5
        detail["level_reached_detail"] = {
            "two_holders_idx": two_holders_idx, "handoff_idx": handoff_idx,
            "unrelated_loan_idx": unrelated_loan_idx, "last_release_idx": last_release_idx,
            "fresh_loan_attempt_idx": fresh_loan_attempt,
        }
        candidate = {"level": level, "detail": detail}
        if candidate["level"] > best["level"]:
            best = candidate
    return {"fault_id": "B1", "max_level": 5, **best}


def milestones_B2(trace: list[dict]) -> dict:
    """L1 a book is retired (loan deleted) while held. L2 a new borrower re-loans it (handoff
    link 1). L3 a second, independent retire+re-loan link exists for a DIFFERENT book under the
    same original user. L4 a third link exists. L5 the chain revisits an already-visited book
    (the actual cycle-closing condition) -- i.e. the user's loan sequence touches the same book
    twice with >=2 other books acting as relays in between."""
    loans = loan_intervals(trace)
    holds = hold_intervals(trace)
    held_books = {h["bookId"] for h in holds}
    by_user_loans: dict = {}
    for l in loans:
        by_user_loans.setdefault(l["userId"], []).append(l)

    best = {"level": 0, "detail": {}}
    for user, user_loans in by_user_loans.items():
        user_loans = sorted(user_loans, key=lambda x: x["start_idx"])
        retire_links = [l for l in user_loans if l["end_idx"] is not None and l["bookId"] in held_books]
        if not retire_links:
            continue
        level = 1
        all_books_touched = [l["bookId"] for l in user_loans]  # raw sequence, repeats kept
        distinct_books = set(all_books_touched)
        level = min(4, 1 + max(0, len(distinct_books) - 1))
        revisit = len(all_books_touched) != len(distinct_books)  # a book appears >1 time
        cycle_closed = revisit and len(distinct_books) >= 3
        if cycle_closed:
            level = 5
        candidate = {"level": level, "detail": {"user": user, "books_touched_in_order": all_books_touched,
                                                   "cycle_closed": cycle_closed}}
        if candidate["level"] > best["level"]:
            best = candidate
    return {"fault_id": "B2", "max_level": 5, **best}


def milestones_B3(trace: list[dict]) -> dict:
    """L1 a user is "pinned" (an open loan + holds on >=2 distinct books simultaneously).
    L2 a second, different user is also pinned at an overlapping time.
    L3 the first pinned user unpins (loan deleted) while the second is still pinned.
    L4 the first user repins (new loan).
    L5 the second user also unpins, and global pin-count returns to zero at some point after
       at least 2 separate pin/unpin transitions -- the structural window the real B3 bug (the
       pending_repairs/superseded mechanism) depends on."""
    loans = loan_intervals(trace)
    holds = hold_intervals(trace)
    n = len(trace)
    by_user_holds: dict = {}
    for h in holds:
        by_user_holds.setdefault(h["userId"], []).append(h)
    by_user_loans: dict = {}
    for l in loans:
        by_user_loans.setdefault(l["userId"], []).append(l)

    def pinned_intervals(user):
        """Returns loan intervals for `user` during which >=2 distinct books are held by them."""
        out = []
        for l in by_user_loans.get(user, []):
            uholds = by_user_holds.get(user, [])
            concurrent_books = set()
            for h in uholds:
                if intervals_overlap(l, h, n):
                    concurrent_books.add(h["bookId"])
            if len(concurrent_books) >= 2:
                out.append(l)
        return out

    users = set(by_user_loans)
    pin_events = {u: pinned_intervals(u) for u in users}
    pinned_users = [u for u, ivs in pin_events.items() if ivs]
    level = 0
    detail = {"pinned_users": pinned_users}
    if len(pinned_users) >= 1:
        level = 1
    if len(pinned_users) >= 2:
        level = 2
    transitions = 0
    for u in pinned_users:
        for iv in pin_events[u]:
            if iv["end_idx"] is not None:
                transitions += 1
    if level >= 2 and transitions >= 1:
        level = 3
    repins = sum(1 for u in pinned_users for iv in by_user_loans.get(u, []) if iv["start_idx"] > 0)
    if level == 3 and any(len(pin_events[u]) >= 2 for u in pinned_users):
        level = 4
    if level == 4 and transitions >= 2:
        level = 5
    return {"fault_id": "B3", "max_level": 5, "level": level, "detail": {**detail, "transitions": transitions}}


def milestones_B4(trace: list[dict]) -> dict:
    """L1 a cross-hold pair exists (u1 loans b1 & holds b2; u2 loans b2 & holds b1).
    L2 a filtered read on (u1,b1) occurs while the cross is open.
    L3 the (u1,b1) loan is deleted (cache marked dirty).
    L4 (u1,b1) is RECREATED, then a second filtered read occurs while still cross-held.
    L5 both cross-holds are released -- full structural opportunity for the merge to fire."""
    loans = loan_intervals(trace)
    holds = hold_intervals(trace)
    n = len(trace)
    reads = [idx for idx, ev in enumerate(trace)
             if ev["data"].get("lib") == "REST" and ev["data"].get("method") == "GET"
             and "/loans" in ev["data"].get("url", "")]

    by_pair_loans: dict = {}
    for l in loans:
        by_pair_loans.setdefault((l["userId"], l["bookId"]), []).append(l)

    best = {"level": 0, "detail": {}}
    for (u1, b1), ivs in by_pair_loans.items():
        ivs = sorted(ivs, key=lambda x: x["start_idx"])
        u1_holds_b2 = [h for h in holds if h["userId"] == u1 and h["bookId"] != b1]
        for h2 in u1_holds_b2:
            b2 = h2["bookId"]
            cross_holds = [h for h in holds if h["bookId"] == b1 and h["userId"] != u1]
            if not cross_holds:
                continue
            cross_open_at = lambda idx: intervals_overlap(h2, {"start_idx": idx, "end_idx": idx + 1}, n) and \
                any(intervals_overlap(ch, {"start_idx": idx, "end_idx": idx + 1}, n) for ch in cross_holds)
            level = 1 if any(cross_open_at(l["start_idx"]) for l in ivs) else 0
            if level == 0:
                continue
            read1 = next((r for r in reads if any(l["start_idx"] <= r and (l["end_idx"] is None or r < l["end_idx"]) for l in ivs)
                          and cross_open_at(r)), None)
            if read1 is not None:
                level = 2
            recreate = len(ivs) >= 2
            if level == 2 and recreate:
                level = 3
                second_iv = ivs[1]
                read2 = next((r for r in reads if r >= second_iv["start_idx"] and cross_open_at(min(r, n - 1))), None)
                if read2 is not None:
                    level = 4
                    all_released = all(h["end_idx"] is not None for h in [h2] + cross_holds)
                    if all_released:
                        level = 5
            candidate = {"level": level, "detail": {"pair": (u1, b1), "b2": b2}}
            if candidate["level"] > best["level"]:
                best = candidate
    return {"fault_id": "B4", "max_level": 5, **best}


def milestones_B5(trace: list[dict]) -> dict:
    """L1 a cross-hold pair (u1,b1)/(u2,b2) exists and (u1,b1) is released (cross0).
    L2 a THIRD user's loan touches b1 and is released (book_side set).
    L3 u1 loans and releases a DIFFERENT book (user_side set, u1 freed).
    L4 u1 re-loans b1 (rebound window open).
    L5 (u1,b1) is deleted again -- full structural opportunity for the stale-id filter bug."""
    loans = loan_intervals(trace)
    holds = hold_intervals(trace)
    by_pair_loans: dict = {}
    for l in loans:
        by_pair_loans.setdefault((l["userId"], l["bookId"]), []).append(l)

    best = {"level": 0, "detail": {}}
    for (u1, b1), ivs in by_pair_loans.items():
        ivs = sorted(ivs, key=lambda x: x["start_idx"])
        cross0 = next((l for l in ivs if l["end_idx"] is not None), None)
        u1_holds = [h for h in holds if h["userId"] == u1 and h["bookId"] != b1]
        cross_holds_on_b1 = [h for h in holds if h["bookId"] == b1 and h["userId"] != u1]
        if cross0 is None or not u1_holds or not cross_holds_on_b1:
            continue
        level = 1
        third_party = [l for l in loans if l["bookId"] == b1 and l["userId"] != u1
                        and l["start_idx"] > cross0["end_idx"] and l["end_idx"] is not None]
        if third_party:
            level = 2
            relay = next((l for l in loans if l["userId"] == u1 and l["bookId"] != b1
                          and l["start_idx"] > third_party[0]["end_idx"] and l["end_idx"] is not None), None)
            if relay is not None:
                level = 3
                rebound = next((l for l in ivs if l["start_idx"] > relay["end_idx"]), None)
                if rebound is not None:
                    level = 4
                    if rebound["end_idx"] is not None:
                        level = 5
        candidate = {"level": level, "detail": {"pair": (u1, b1)}}
        if candidate["level"] > best["level"]:
            best = candidate
    return {"fault_id": "B5", "max_level": 5, **best}


def milestones_B6(trace: list[dict]) -> dict:
    """L1 one holder holds 2 different books, each currently loaned by a DIFFERENT borrower.
    L2 a catalog/search read on one of those books occurs while both holds are open.
    L3 one of the two (loan,hold) lease pairs fully releases.
    L4 the book whose lease released is deleted while the OTHER lease is still open.
    L5 the last remaining lease also releases -- full structural opportunity for resurrection."""
    loans = loan_intervals(trace)
    holds = hold_intervals(trace)
    n = len(trace)
    by_user_holds: dict = {}
    for h in holds:
        by_user_holds.setdefault(h["userId"], []).append(h)

    deletes = {idx for idx, ev in enumerate(trace)
               if ev["data"].get("lib") == "REST" and ev["data"].get("method") == "DELETE"
               and "/books/" in ev["data"].get("url", "")}
    reads = [idx for idx, ev in enumerate(trace)
             if ev["data"].get("lib") == "REST" and ev["data"].get("method") == "GET"
             and "/books" in ev["data"].get("url", "")]

    best = {"level": 0, "detail": {}}
    for holder, hs in by_user_holds.items():
        books = {h["bookId"] for h in hs}
        if len(books) < 2:
            continue
        pairs = []
        for h in hs:
            lease_loan = next((l for l in loans if l["bookId"] == h["bookId"] and l["userId"] != holder
                               and intervals_overlap(l, h, n)), None)
            if lease_loan is not None:
                pairs.append((h, lease_loan))
        if len(pairs) < 2:
            continue
        level = 1
        read_idx = next((r for r in reads if any(intervals_overlap(h, {"start_idx": r, "end_idx": r + 1}, n)
                                                    for h, _ in pairs)), None)
        if read_idx is not None:
            level = 2
            released_pairs = [(h, l) for h, l in pairs if h["end_idx"] is not None and l["end_idx"] is not None]
            if released_pairs:
                level = 3
                h_rel, l_rel = released_pairs[0]
                still_open = [p for p in pairs if p is not released_pairs[0]]
                del_idx = next((d for d in deletes if d > max(h_rel["end_idx"], l_rel["end_idx"])
                                and any(h["end_idx"] is None or d < h["end_idx"] for h, _ in still_open)), None)
                if del_idx is not None:
                    level = 4
                    last_pair = still_open[0] if still_open else None
                    if last_pair and last_pair[0]["end_idx"] is not None and last_pair[1]["end_idx"] is not None:
                        level = 5
        candidate = {"level": level, "detail": {"holder": holder, "books": sorted(books)}}
        if candidate["level"] > best["level"]:
            best = candidate
    return {"fault_id": "B6", "max_level": 5, **best}


TRACKERS = {
    "B1": milestones_B1, "B2": milestones_B2, "B3": milestones_B3,
    "B4": milestones_B4, "B5": milestones_B5, "B6": milestones_B6,
}
