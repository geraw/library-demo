"""Offline F1 evidence. Findings are supplemental and are never cache verdicts."""

from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class F1Evidence:
    confirmed_indices: tuple[int, ...]
    replay_complete: bool
    failure_kind: str
    dependent_chain: tuple[int, ...] = ()


def _path(event):
    return urlsplit(event["url"]).path.strip("/").split("/")


def _status(event, status):
    return event.get("infra_error") is None and event.get("actual_status") == status


class _Relationships:
    def __init__(self):
        self.users = set()
        self.books = set()
        self.loans = set()
        self.holds = {}

    def advance(self, event):
        method, path = event["method"], _path(event)
        route = path[0]
        if method == "POST" and _status(event, 201):
            body = event.get("actual_body")
            if not isinstance(body, dict) or type(body.get("id")) is not int:
                return False
            if route in {"users", "books"}:
                (self.users if route == "users" else self.books).add(body["id"])
            elif route in {"loans", "holds"}:
                pair = body.get("userId"), body.get("bookId")
                if pair[0] not in self.users or pair[1] not in self.books:
                    return False
                if route == "loans":
                    self.loans.add(pair)
                else:
                    self.holds[body["id"]] = pair
            else:
                return False
        elif method == "DELETE" and _status(event, 200):
            try:
                ids = tuple(map(int, path[1:]))
            except ValueError:
                return False
            if route == "loans" and len(ids) == 2:
                self.loans.discard(ids)
            elif len(ids) == 1 and route in {"holds", "users", "books"}:
                if route == "holds":
                    self.holds.pop(ids[0], None)
                else:
                    users = route == "users"
                    (self.users if users else self.books).discard(ids[0])
                    endpoint = 0 if users else 1
                    self.loans = {pair for pair in self.loans if pair[endpoint] != ids[0]}
                    self.holds = {key: pair for key, pair in self.holds.items()
                                  if pair[endpoint] != ids[0]}
            else:
                return False
        return True

    def vacant_pair(self, user, book):
        return (user in self.users and book in self.books
                and all(u != user and b != book for u, b in self.loans))


def _dependency(healthy, mutant, witnesses):
    """Prove the observed loan rejection -> book deletion -> rejected hold chain."""
    key = mutant.get("missing_binding", "")
    consumer = mutant.get("consumer_event_index")
    producers = mutant.get("producer_event_indices", [])
    if not (mutant.get("exception_type") == "UnmappedIdError" and key.startswith("HOLD")
            and len(producers) == 1 and isinstance(consumer, int)):
        return ()
    producer = producers[0]
    h_events, f_events = healthy["events"], mutant["events"]
    if not 0 <= producer < consumer == len(f_events) < len(h_events):
        return ()
    request = mutant.get("consumer_request") or {}
    placeholder = "@{" + key + "}"
    if (request != h_events[consumer].get("modeled_request")
            or (placeholder not in str(request.get("url", ""))
                and placeholder not in (request.get("parameters") or {}).values()
                and placeholder not in str(request.get("body", "")))):
        return ()
    hc, fc = h_events[producer], f_events[producer]
    hold = fc.get("sent_body") or {}
    book = hold.get("bookId")
    if not (hc["method"] == fc["method"] == "POST" and _path(hc) == _path(fc) == ["holds"]
            and _status(hc, 201) and _status(fc, 400)
            and hc.get("captured_id_mapping", {}).get(key) is not None
            and key not in mutant.get("issued_bindings", {})
            and fc.get("actual_body") == {"error": f"Book {book} does not exist"}):
        return ()
    for loan in witnesses:
        if f_events[loan]["sent_body"]["bookId"] != book:
            continue
        healthy_loan = h_events[loan]["sent_body"]
        if (hc.get("sent_body") or {}).get("bookId") != healthy_loan["bookId"]:
            continue
        for i in range(loan + 1, producer):
            deletion = f_events[i]
            reference = h_events[i]
            if (deletion["method"] != "DELETE" or not _status(deletion, 200)
                    or _path(deletion) != ["books", str(book)]
                    or reference["method"] != "DELETE" or not _status(reference, 400)
                    or _path(reference) != ["books", str(healthy_loan["bookId"])]):
                continue
            loan_path = ["loans", str(healthy_loan["userId"]), str(healthy_loan["bookId"])]
            if any(e["method"] == "DELETE" and _status(e, 200) and _path(e) == loan_path
                   for e in h_events[loan + 1:i]):
                continue
            return loan, i, producer, consumer
    return ()


def assess_f1_prefix(healthy, mutant):
    """Verify paired F1 witnesses without assigning a historical or live verdict."""
    h_state, f_state = _Relationships(), _Relationships()
    witnesses = []
    paired = 0
    for i, (h, f) in enumerate(zip(healthy["events"], mutant["events"])):
        if (h["index"] != i or f["index"] != i or h["method"] != f["method"]
                or h.get("infra_error") is not None or f.get("infra_error") is not None
                or type(h.get("actual_status")) is not int or type(f.get("actual_status")) is not int
                or h.get("modeled_request") != f.get("modeled_request")):
            break
        if (h["method"] == "POST" and _path(h) == _path(f) == ["loans"]
                and (h.get("modeled_request") or {}).get("expectedResponseCodes") == [201]
                and _status(h, 201) and _status(f, 400)
                and f.get("actual_body") == {"error": "User already has an active loan"}):
            hu, hb = ((h.get("sent_body") or {}).get(k) for k in ("userId", "bookId"))
            fu, fb = ((f.get("sent_body") or {}).get(k) for k in ("userId", "bookId"))
            if (h_state.vacant_pair(hu, hb) and f_state.vacant_pair(fu, fb)
                    and any(u == fu and b != fb for u, b in f_state.holds.values())):
                witnesses.append(i)
        if not h_state.advance(h) or not f_state.advance(f):
            break
        paired += 1
    complete = (healthy.get("outcome") == mutant.get("outcome") == "COMPLETED"
                and paired == len(healthy["events"]) == len(mutant["events"]))
    chain = (_dependency(healthy, mutant, witnesses)
             if not complete and paired == len(mutant["events"]) else ())
    failure = "none" if complete else "unresolved"
    if chain:
        failure = "candidate_dependent"
    elif (not complete and healthy.get("failure_signature") is not None
          and healthy["failure_signature"] == mutant.get("failure_signature")
          and paired == len(healthy["events"]) == len(mutant["events"])
          and all(h.get("actual_status") == f.get("actual_status")
                  for h, f in zip(healthy["events"], mutant["events"]))):
        failure = "independent_replay_failure"
    return F1Evidence(tuple(witnesses), complete, failure, chain)
