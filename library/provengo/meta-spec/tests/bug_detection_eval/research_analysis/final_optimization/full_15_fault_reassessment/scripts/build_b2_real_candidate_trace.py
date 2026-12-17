"""Stage 3.7: the real, pool-compatible trace-JSON encoding of B2's validated 3-book handoff
chain (b2_three_book_chain.py::run_b2_three_book_chain, confirmed live against the SUT in Stage
3/3.5 with real_divergence_observed=true). The earlier test_b2_generalized.py::build_trace() was
explicitly a FINDER-validation fixture only (no /users or /books creation events at all, since it
only needed to exercise the pattern-matcher) -- it is NOT a replayable candidate and cannot be
seeded into a real pool. This script builds the actual replayable REST-event trace, in the exact
bare `{"data": {...}}` schema already confirmed compatible with every real consumer in this
campaign (extractor, v3/v4/v5 evaluators, reconstruct_original5_from_rest.py), following the same
id/RTV-placeholder convention already used by data/b3_deferred_repair_candidate_trace.json."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rest(method, url, params, codes, body=None):
    d = {"lib": "REST", "method": method, "url": "http://localhost:0" + url,
         "parameters": params, "expectedResponseCodes": codes}
    if body is not None:
        d["body"] = body
    return {"data": d}


def build():
    t = []
    # Users U1..U7 (ids 1..7), Books B1..B3 (ids 1..3) -- exact creation order from
    # b2_three_book_chain.py::run_b2_three_book_chain.
    for i, name in enumerate(["U1", "U2", "U3", "U4", "U5", "U6", "U7"], start=1):
        t.append(rest("POST", "/users", {"id": i, "description": f"Create: User {i}"}, [201],
                       body=json.dumps({"name": name})))
    for i, name in enumerate(["B1", "B2", "B3"], start=1):
        t.append(rest("POST", "/books", {"id": i, "description": f"Create: Book {i}"}, [201],
                       body=json.dumps({"title": name})))

    def loan(uid, bid, lid):
        t.append(rest("POST", "/loans", {"id": lid, "userId": uid, "bookId": bid,
                                          "description": f"Create: Loan {uid}/{bid}"}, [201],
                       body=json.dumps({"userId": f"@{{USER{uid}}}", "bookId": f"@{{BOOK{bid}}}"})))

    def hold(uid, bid, hid):
        t.append(rest("POST", "/holds", {"id": hid, "userId": uid, "bookId": bid,
                                          "description": f"Create: Hold {hid} for User {uid} and Book {bid}"}, [201],
                       body=json.dumps({"userId": f"@{{USER{uid}}}", "bookId": f"@{{BOOK{bid}}}"})))

    def delete_loan(uid, bid):
        t.append(rest("DELETE", f"/loans/@{{USER{uid}}}/@{{BOOK{bid}}}",
                       {"userId": uid, "bookId": bid, "description": f"Delete: Loan {uid}/{bid}"}, [200]))

    def delete_hold(hid):
        t.append(rest("DELETE", f"/holds/@{{HOLD{hid}}}", {"id": hid, "description": f"Delete: Hold {hid}"}, [200]))

    # Chain link 1: b1 retires under U1, U3 takes over.
    loan(1, 1, 1)             # L1 U1->B1
    hold(2, 1, 1)             # H1 U2 holds B1
    delete_loan(1, 1)         # retired[b1] = L1
    loan(1, 2, 2)             # L2 U1->B2
    loan(3, 1, 3)             # handoffs[b1] created (U3 re-borrows B1)

    # Chain link 2: b2 retires under U1, U5 takes over.
    hold(4, 2, 2)             # H2 U4 holds B2
    delete_loan(1, 2)         # retired[b2] = L2
    loan(1, 3, 4)             # L3 U1->B3
    loan(5, 2, 5)             # handoffs[b2] created (U5 re-borrows B2)

    # Chain link 3: b3 retires under U1, U7 takes over, closing the cycle onto B2.
    hold(6, 3, 3)             # H3 U6 holds B3
    delete_loan(1, 3)         # retired[b3] = L3
    delete_loan(5, 2)         # free B2 again
    loan(1, 2, 6)             # L4 U1->B2 (FINAL, the one that must survive)
    loan(7, 3, 7)             # handoffs[b3] created (U7 re-borrows B3), chain cycle closes

    # Clear B1 of its active loan+hold so delete_book(B1) is not blocked, without touching
    # handoffs[b1] itself (a separate dict, only popped by delete_book).
    delete_hold(1)            # delete H1 (U2's hold on B1)
    delete_loan(3, 1)         # clear U3's loan on B1

    # Observation + trigger.
    t.append(rest("GET", "/loans", {"userId": "@{USER1}", "bookId": "@{BOOK2}",
                                     "description": "Verify: Loan 1/2 state (before)"}, [200]))
    read_idx_before = len(t) - 1
    t.append(rest("DELETE", "/books/@{BOOK1}", {"id": 1, "description": "Delete: Book 1 (trigger)"}, [200]))
    t.append(rest("GET", "/loans", {"userId": "@{USER1}", "bookId": "@{BOOK2}",
                                     "description": "Verify: Loan 1/2 state (after)"}, [200]))
    read_idx_after = len(t) - 1
    return t, read_idx_before, read_idx_after


def main():
    trace, before, after = build()
    out = HERE.parent / "data" / "b2_three_book_chain_candidate_trace.json"
    out.write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(f"wrote {out} ({len(trace)} events), read_idx_before={before}, read_idx_after={after}")


if __name__ == "__main__":
    main()
