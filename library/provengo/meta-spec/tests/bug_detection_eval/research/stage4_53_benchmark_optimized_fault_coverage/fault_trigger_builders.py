"""Stage 4.53 Part 3: parameterized, offset-able trigger builders for B1-B6, reusing the exact
business-semantic sequences already validated in prior stages (fault_oracles.py::check_B1,
b2_three_book_chain.py, the real b3_deferred_repair_candidate_trace.json shape, and
validate_b456_controls.py's build_b4/b5/b6_trace), never inventing a new mechanism. Each builder
takes an `offset` so several fault sequences can share one trace with disjoint entity-id ranges
(a legitimate "independent filler/unrelated entities" variation per Part 3.3, not a change to any
fault's actual activation condition).
"""
from __future__ import annotations
import json

BASE = "http://localhost:0"


class EventBuilder:
    def __init__(self, offset: int):
        self.events = []
        self.offset = offset
        self._next = {"USER": 0, "BOOK": 0, "HOLD": 0}

    def _id(self, etype, n=None):
        if n is None:
            self._next[etype] += 1
            n = self._next[etype]
        return self.offset + n

    def _push(self, method, url, params, codes, body=None):
        d = {"lib": "REST", "method": method, "url": url, "parameters": params,
             "expectedResponseCodes": list(codes)}
        if body is not None:
            d["body"] = json.dumps(body)
        self.events.append({"data": d})
        return len(self.events) - 1

    def create_user(self, n=None):
        uid = self._id("USER", n)
        self._push("POST", f"{BASE}/users", {"id": uid, "description": f"Create: User {uid}"}, [201],
                   body={"name": f"User{uid}"})
        return uid

    def create_book(self, n=None):
        bid = self._id("BOOK", n)
        self._push("POST", f"{BASE}/books", {"id": bid, "description": f"Create: Book {bid}"}, [201],
                   body={"title": f"Book{bid}"})
        return bid

    def loan(self, u, b):
        self._push("POST", f"{BASE}/loans", {"userId": u, "bookId": b,
                   "description": f"Create: Loan {u}/{b}"}, [201],
                   body={"userId": f"@{{USER{u}}}", "bookId": f"@{{BOOK{b}}}"})

    def hold(self, u, b, n=None):
        hid = self._id("HOLD", n)
        self._push("POST", f"{BASE}/holds", {"id": hid, "userId": u, "bookId": b,
                   "description": f"Create: Hold {hid}"}, [201],
                   body={"userId": f"@{{USER{u}}}", "bookId": f"@{{BOOK{b}}}"})
        return hid

    def delete_loan(self, u, b):
        self._push("DELETE", f"{BASE}/loans/@{{USER{u}}}/@{{BOOK{b}}}",
                   {"userId": u, "bookId": b, "description": f"Delete: Loan {u}/{b}"}, [200])

    def delete_hold(self, h):
        self._push("DELETE", f"{BASE}/holds/@{{HOLD{h}}}", {"id": h, "description": f"Delete: Hold {h}"}, [200])

    def delete_book(self, b):
        return self._push("DELETE", f"{BASE}/books/@{{BOOK{b}}}", {"id": b, "description": f"Delete: Book {b}"}, [200])

    def get_loans(self, **filters):
        params = {k: f"@{{{('USER' if k == 'userId' else 'BOOK')}{v}}}" for k, v in filters.items()}
        params["description"] = "Verify: loans filtered read"
        return self._push("GET", f"{BASE}/loans", params, [200])

    def get_books(self, q=None):
        params = {"description": "Verify: books read"}
        if q is not None:
            params["q"] = f"@{{BOOK{q}}}"
        self._push("GET", f"{BASE}/books", params, [200])

    def get_book(self, b):
        return self._push("GET", f"{BASE}/books/@{{BOOK{b}}}", {"id": b, "description": f"Verify: book {b} read"}, [200])


def build_b1_trace(offset: int):
    """fault_oracles.py::check_B1's exact sequence (lines 190-209), converted to REST events."""
    e = EventBuilder(offset)
    u0, u1, u2, u3 = e.create_user(), e.create_user(), e.create_user(), e.create_user()
    b = e.create_book()
    b2 = e.create_book()
    e.loan(u0, b)
    h1 = e.hold(u1, b)
    h2 = e.hold(u2, b)
    e.delete_loan(u0, b)
    e.delete_hold(h1)
    e.loan(u1, b)
    e.delete_loan(u1, b)
    e.loan(u0, b2)
    e.delete_hold(h2)
    e.loan(u3, b)
    u3_loan_event_idx = len(e.events) - 1
    return e.events, {"probe_idx": u3_loan_event_idx, "fresh_user": u3, "book": b}


def build_b2_trace(offset: int):
    """b2_three_book_chain.py's real 17-action / 29-event canonical shape, offset-parameterized.
    Exact event order re-verified against the real canonical
    b2_three_book_chain_candidate_trace.json dump (Stage 4.52.1)."""
    e = EventBuilder(offset)
    u = [e.create_user() for _ in range(7)]  # u[0]=U1 ... u[6]=U7
    b1, b2, b3 = e.create_book(), e.create_book(), e.create_book()

    e.loan(u[0], b1)
    h1 = e.hold(u[1], b1)
    e.delete_loan(u[0], b1)                 # retired[b1] = L1 (held by U2)
    e.loan(u[0], b2)                          # L2: U1 -> b2
    e.loan(u[2], b1)                          # handoffs[b1]: retired=L1, successor=L2(on b2)

    e.hold(u[3], b2)
    e.delete_loan(u[0], b2)                 # retired[b2] = L2 (held by U4)
    e.loan(u[0], b3)                          # L3: U1 -> b3
    e.loan(u[4], b2)                          # handoffs[b2]: retired=L2, successor=L3(on b3)

    e.hold(u[5], b3)
    e.delete_loan(u[0], b3)                 # retired[b3] = L3 (held by U6)
    e.delete_loan(u[4], b2)                   # free b2 again
    e.loan(u[0], b2)                          # L4 -- FINAL loan for U1, on b2
    final_loan_idx = len(e.events) - 1
    e.loan(u[6], b3)                          # handoffs[b3]: retired=L3, successor=L4(on b2) -- CYCLE closes

    e.delete_hold(h1)                         # clear the hold on b1
    e.delete_loan(u[2], b1)                   # clear U3's loan on b1
    before_idx = e.get_loans(userId=u[0], bookId=b2)
    trigger_idx = e.delete_book(b1)           # TRIGGER: pops handoffs[b1], walks the cycle
    after_idx = e.get_loans(userId=u[0], bookId=b2)  # OBSERVATION

    return e.events, {"final_loan_idx": final_loan_idx, "owner": u[0], "deleted_book": b1,
                       "surviving_book": b2, "trigger_idx": trigger_idx, "observation_idx": after_idx}


def build_b3_trace(offset: int):
    """Mirrors the real b3_deferred_repair_candidate_trace.json's exact 23-event shape
    (dumped and confirmed during Stage 4.52.1), offset-parameterized."""
    e = EventBuilder(offset)
    u1 = e.create_user()
    b1 = e.create_book()
    h1 = e.hold(u1, b1)
    u2 = e.create_user()
    b2 = e.create_book()
    b3 = e.create_book()
    e.loan(u2, b2)
    h2 = e.hold(u2, b2)
    h3 = e.hold(u2, b3)
    u3 = e.create_user()
    b4 = e.create_book()
    b5 = e.create_book()
    b6 = e.create_book()
    e.loan(u3, b6)
    h4 = e.hold(u3, b4)
    h5 = e.hold(u3, b5)
    e.delete_hold(h1)
    e.delete_loan(u2, b2)
    e.loan(u2, b3)
    e.delete_loan(u3, b6)
    e.delete_loan(u2, b3)
    target_hold_delete_idx = e.delete_hold(h2)
    e.get_holds_unfiltered()
    return e.events, {"target_hold": h2, "wrong_victim_candidate": h3}


# get_holds helper (not needed by B1/B2/B4/B5/B6, only B3's final observation).
def _patch_get_holds():
    def get_holds_unfiltered(self):
        self._push("GET", f"{BASE}/holds", {"description": "Verify: holds final read"}, [200])
        return len(self.events) - 1
    EventBuilder.get_holds_unfiltered = get_holds_unfiltered


_patch_get_holds()


def build_b4_trace(offset: int):
    e = EventBuilder(offset)
    u1, u2 = e.create_user(), e.create_user()
    b1, b2 = e.create_book(), e.create_book()
    e.loan(u1, b1)
    e.loan(u2, b2)
    h1 = e.hold(u1, b2)
    h2 = e.hold(u2, b1)
    e.get_loans(userId=u1, bookId=b1)
    e.delete_loan(u1, b1)
    e.loan(u1, b1)
    e.get_loans(userId=u1, bookId=b1)
    e.delete_hold(h1)
    e.delete_hold(h2)
    e.get_loans(userId=u1, bookId=b1)
    return e.events, {}


def build_b5_trace(offset: int):
    e = EventBuilder(offset)
    u1, u2, u3 = e.create_user(), e.create_user(), e.create_user()
    b1, b2, b3 = e.create_book(), e.create_book(), e.create_book()
    e.loan(u1, b1)
    e.loan(u2, b2)
    e.hold(u1, b2)
    e.hold(u2, b1)
    e.delete_loan(u1, b1)
    e.loan(u3, b1)
    e.delete_loan(u3, b1)
    e.loan(u1, b3)
    e.delete_loan(u1, b3)
    e.loan(u1, b1)
    e.delete_loan(u1, b1)
    e.get_loans(userId=u1, bookId=b1)
    return e.events, {}


def build_f1_trace(offset: int):
    """fault_oracles.py::check_F1's exact sequence (lines 132-137): hold(u,a) then a valid
    loan(u,b) on an unrelated book. Generic replay_full/new_mismatches detection (no Finder)."""
    e = EventBuilder(offset)
    u = e.create_user()
    a = e.create_book()
    b = e.create_book()
    e.hold(u, a)
    e.loan(u, b)
    probe_idx = len(e.events) - 1
    return e.events, {"probe_idx": probe_idx}


def build_f6_trace(offset: int):
    """fault_oracles.py::check_F6's exact sequence (lines 155-161): loan(u1,b) + hold(u2,b),
    then deleteLoan(u1,b) must return 200. Generic replay_full/new_mismatches detection."""
    e = EventBuilder(offset)
    u1, u2 = e.create_user(), e.create_user()
    b = e.create_book()
    e.loan(u1, b)
    e.hold(u2, b)
    e.delete_loan(u1, b)
    probe_idx = len(e.events) - 1
    return e.events, {"probe_idx": probe_idx}


def build_f2_trace(offset: int):
    """fault_oracles.py::check_F2's exact sequence (lines 233-238): v loans a, w loans b
    (different users), then u holds a, u holds b -- find_precondition_pairs' F2 shape
    (group_key=userId, actor=bookId) requires both books actively loaned by a DIFFERENT user
    before the second hold, and the first hold still alive -- satisfied exactly as in the
    oracle's own proven witness."""
    e = EventBuilder(offset)
    v, w, u = e.create_user(), e.create_user(), e.create_user()
    a, b = e.create_book(), e.create_book()
    e.loan(v, a)
    e.loan(w, b)
    e.hold(u, a)
    e.hold(u, b)
    return e.events, {"holder": u, "first_book": a, "second_book": b}


def build_f5_trace(offset: int):
    """fault_oracles.py::check_F5's exact sequence (lines 313-317): u holds b, then v holds the
    SAME book b -- find_precondition_pairs' F5 shape (group_key=bookId, actor=userId) requires
    only that the first hold is still alive when the second fires."""
    e = EventBuilder(offset)
    u, v = e.create_user(), e.create_user()
    b = e.create_book()
    e.hold(u, b)
    e.hold(v, b)
    return e.events, {"first_holder": u, "second_holder": v, "book": b}


def build_f3_trace(offset: int):
    """fault_oracles.py::check_F3's exact sequence (lines 261-269): loan(u,b) + 2 holds, return
    the loan, delete the FIRST hold, then an unfiltered GET /holds observes whether it is gone."""
    e = EventBuilder(offset)
    u, v, w = e.create_user(), e.create_user(), e.create_user()
    b = e.create_book()
    e.loan(u, b)
    h_first = e.hold(v, b)
    h_second = e.hold(w, b)
    e.delete_loan(u, b)
    target_delete_idx = e.delete_hold(h_first)
    obs_idx = e.get_holds_unfiltered()
    return e.events, {"deleted_hold": h_first, "surviving_hold": h_second,
                       "target_delete_idx": target_delete_idx, "observation_idx": obs_idx}


def build_f4_trace(offset: int):
    """fault_oracles.py::check_F4's exact sequence (lines 288-294): u1 loans b, returns it, u2
    loans b, then a filtered GET /loans?userId=u1&bookId=b must be []."""
    e = EventBuilder(offset)
    u1, u2 = e.create_user(), e.create_user()
    b = e.create_book()
    e.loan(u1, b)
    e.delete_loan(u1, b)
    e.loan(u2, b)
    obs_idx = e.get_loans(userId=u1, bookId=b)
    return e.events, {"old_user": u1, "new_user": u2, "book": b, "observation_idx": obs_idx}


def build_c1_trace(offset: int):
    """fault_oracles.py::check_C1's exact sequence (lines 385-391): 2 loans for different pairs,
    a filtered GET /loans for one of them, then an unfiltered GET /loans must still list both."""
    e = EventBuilder(offset)
    dana, yossi = e.create_user(), e.create_user()
    book_a, book_b = e.create_book(), e.create_book()
    e.loan(dana, book_a)
    e.loan(yossi, book_b)
    e.get_loans(userId=dana)
    obs_idx = e.get_loans()
    return e.events, {"observation_idx": obs_idx}


def build_c3_trace(offset: int):
    """fault_oracles.py::check_C3's exact sequence (lines 415-420): create 2 books, delete the
    first, create a third, then GET /books/<third> must show the NEW book, not the reused id."""
    e = EventBuilder(offset)
    first = e.create_book()
    second = e.create_book()
    e.delete_book(first)
    third = e.create_book()
    obs_idx = e.get_book(third)
    return e.events, {"deleted_book": first, "surviving_book": second, "third_book": third,
                       "observation_idx": obs_idx}


def build_b6_trace(offset: int):
    e = EventBuilder(offset)
    ua, ub, uu = e.create_user(), e.create_user(), e.create_user()
    b1, b2 = e.create_book(), e.create_book()
    e.loan(ua, b1)
    e.loan(ub, b2)
    h1 = e.hold(uu, b1)
    h2 = e.hold(uu, b2)
    e.get_books(b1)
    e.delete_loan(ua, b1)
    e.delete_hold(h1)
    e.delete_book(b1)
    e.delete_loan(ub, b2)
    e.delete_hold(h2)
    e.get_books(b1)
    return e.events, {}
