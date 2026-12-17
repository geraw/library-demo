"""Stage 3 positive/negative control validation for the new B4/B5/B6 generic adapters
(b456_fault_adapters.py). Builds synthetic REST-event "traces" in the exact format real Provengo
pool JSON uses (confirmed by direct inspection of
`candidate_generation_design/smoke_pools/track2_smoke_raw.json`: POST bodies use "@{TYPE<n>}"
placeholder strings for FK references, `parameters` mirrors the same fields as plain model-local
integers for write events, GET/DELETE urls embed "@{TYPE<n>}" placeholders for existing entities),
matching each fault's own already-validated `fault_oracles.py::check_B*` sequence exactly. Feeds
each synthetic trace through the new FINDER (candidate-shape detection, no live SUT needed) and
then the new DETECTOR against real healthy ("baseline") and faulty (B4/B5/B6) SUT replay logs.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
RFV3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
sys.path.insert(0, str(RFV3_SRC))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVAL_DIR))
import sut_launcher as sl  # noqa: E402
from trace_observer import TraceObserver  # noqa: E402
from state_fault_adapters import _replay_with_log, HEALTHY_STARTERS, FAULTY_STARTERS  # noqa: E402
import b456_fault_adapters as b456  # noqa: E402

BASE = "http://localhost:0"  # host/port rewritten by replay_driver; path/body/parameters are what matter


class EventBuilder:
    def __init__(self):
        self.events = []
        self._next_id = {"USER": 0, "BOOK": 0, "HOLD": 0}

    def _new_id(self, etype):
        self._next_id[etype] += 1
        return self._next_id[etype]

    def _push(self, method, url, params, body=None, codes=(201,)):
        d = {"lib": "REST", "method": method, "url": url, "parameters": params,
             "expectedResponseCodes": list(codes)}
        if body is not None:
            d["body"] = json.dumps(body)
        self.events.append({"data": d})
        return len(self.events) - 1

    def create_user(self, name):
        n = self._new_id("USER")
        self._push("POST", f"{BASE}/users", {"id": n, "description": f"Create: User {n}"}, {"name": name})
        return n  # model-local id; real id resolved via id_map at replay time

    def create_book(self, title):
        n = self._new_id("BOOK")
        self._push("POST", f"{BASE}/books", {"id": n, "description": f"Create: Book {n}"}, {"title": title})
        return n

    def loan(self, u, b):
        self._push("POST", f"{BASE}/loans", {"userId": u, "bookId": b, "description": f"Create: Loan {u}/{b}"},
                   {"userId": f"@{{USER{u}}}", "bookId": f"@{{BOOK{b}}}"})

    def hold(self, u, b):
        n = self._new_id("HOLD")
        self._push("POST", f"{BASE}/holds", {"id": n, "userId": u, "bookId": b, "description": f"Create: Hold {n}"},
                   {"userId": f"@{{USER{u}}}", "bookId": f"@{{BOOK{b}}}"})
        return n

    def delete_loan(self, u, b):
        self._push("DELETE", f"{BASE}/loans/@{{USER{u}}}/@{{BOOK{b}}}", {"userId": u, "bookId": b,
                   "description": f"Delete: Loan {u}/{b}"}, codes=(200,))

    def delete_hold(self, h):
        self._push("DELETE", f"{BASE}/holds/@{{HOLD{h}}}", {"id": h, "description": f"Delete: Hold {h}"}, codes=(200,))

    def delete_book(self, b):
        self._push("DELETE", f"{BASE}/books/@{{BOOK{b}}}", {"id": b, "description": f"Delete: Book {b}"}, codes=(200,))

    def get_loans(self, **filters):
        params = {k: f"@{{{('USER' if k == 'userId' else 'BOOK')}{v}}}" for k, v in filters.items()}
        params["description"] = "Verify: loans filtered read"
        self._push("GET", f"{BASE}/loans", params, codes=(200,))

    def get_books(self, q):
        self._push("GET", f"{BASE}/books", {"q": f"@{{BOOK{q}}}", "description": "Verify: books q read"}, codes=(200,))


def build_b4_trace():
    e = EventBuilder()
    u1, u2 = e.create_user("U1"), e.create_user("U2")
    b1, b2 = e.create_book("B1"), e.create_book("B2")
    e.loan(u1, b1)
    e.loan(u2, b2)
    h1 = e.hold(u1, b2)
    h2 = e.hold(u2, b1)
    e.get_loans(userId=u1, bookId=b1)
    e.delete_loan(u1, b1)
    e.loan(u1, b1)  # recreate
    e.get_loans(userId=u1, bookId=b1)
    e.delete_hold(h1)
    e.delete_hold(h2)
    e.get_loans(userId=u1, bookId=b1)  # final
    return e.events


def build_b5_trace():
    e = EventBuilder()
    u1, u2, u3 = e.create_user("U1"), e.create_user("U2"), e.create_user("U3")
    b1, b2, b3 = e.create_book("B1"), e.create_book("B2"), e.create_book("B3")
    e.loan(u1, b1)
    e.loan(u2, b2)
    e.hold(u1, b2)
    e.hold(u2, b1)
    e.delete_loan(u1, b1)
    e.loan(u3, b1)
    e.delete_loan(u3, b1)
    e.loan(u1, b3)
    e.delete_loan(u1, b3)
    e.loan(u1, b1)  # recreate, rebound now True
    e.delete_loan(u1, b1)  # trigger
    e.get_loans(userId=u1, bookId=b1)  # final
    return e.events


def build_b6_trace():
    e = EventBuilder()
    ua, ub, uu = e.create_user("A"), e.create_user("B"), e.create_user("U")
    b1, b2 = e.create_book("B1"), e.create_book("B2")
    e.loan(ua, b1)
    e.loan(ub, b2)
    h1 = e.hold(uu, b1)
    h2 = e.hold(uu, b2)
    e.get_books(b1)  # snapshot
    e.delete_loan(ua, b1)
    e.delete_hold(h1)
    e.delete_book(b1)
    e.delete_loan(ub, b2)
    e.delete_hold(h2)
    e.get_books(b1)  # final
    return e.events


def main():
    results = {}
    for fid, builder in (("B4", build_b4_trace), ("B5", build_b5_trace), ("B6", build_b6_trace)):
        trace = builder()
        obs = TraceObserver(trace)
        candidates = b456.FINDERS[fid](obs)
        entry = {"num_events": len(trace), "num_candidates": len(candidates), "candidates": candidates[:3]}
        if not candidates:
            entry["verdict"] = "FINDER_DID_NOT_MATCH_ITS_OWN_SCRIPTED_SEQUENCE"
            results[fid] = entry
            print(fid, "NO CANDIDATES FOUND -- investigate finder")
            continue
        family = b456.FAULT_FAMILY[fid]
        healthy = _replay_with_log(HEALTHY_STARTERS[family], trace)
        faulty = _replay_with_log(lambda f=fid: FAULTY_STARTERS[family](f), trace)
        entry["healthy_ok"] = healthy["ok"]
        entry["faulty_ok"] = faulty["ok"]
        entry["healthy_infra_error"] = healthy["infra_error"]
        entry["faulty_infra_error"] = faulty["infra_error"]
        if healthy["ok"] and faulty["ok"]:
            verdicts = [b456.DETECTORS[fid](trace, healthy, faulty, c) for c in candidates]
            entry["verdicts"] = verdicts
            entry["any_detected"] = any(verdicts)
            entry["verdict"] = "POSITIVE_CONTROL_PASS" if any(verdicts) else "POSITIVE_CONTROL_FAIL_NO_DETECTION"
        results[fid] = entry
        print(fid, entry.get("verdict"), "candidates=", len(candidates), "any_detected=", entry.get("any_detected"))

    out = HERE.parent / "data" / "b456_control_validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
