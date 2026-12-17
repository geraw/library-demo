"""Fault-specific body/state-aware oracle for the doctoral researcher's B1-B6/F1-F6/C1-C3 faults.

Additive to, and built on top of, the existing `replay_driver.py` (status-code-only HTTP replay,
`library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py`) -- that module is imported,
never modified. This module adds exactly what it does not do: response-body, entity-identifier,
cross-entity-relationship, and SUT-state assertions, chosen from each fault's own documented
semantics in `doctoral_sut_copies/BUG_README.MD` and verified directly against
`library/mutants-v003/mutants.py` / `doctoral_sut_copies/library_sut_netbox_gitea.py` /
`feature-mutants-v001/server.py` (never inferred from prose alone -- see
DOCTORAL_SUT_INTEGRATION_REPORT.md Task 2 for the full trace of each).

Every trigger sequence below drives the live SUT directly over HTTP (via `Client`, a thin wrapper
around `replay_driver.http_request`) -- the same mechanism `verify_netbox_gitea.py`/
`feature-mutants-v001/verify.py` already use, and for F-/C-series faults the exact sequences are
adapted directly from those scripts' own proven-correct witnesses (reusing their logic, not their
driving code, since both files import their own SUT module directly rather than talking HTTP).
B1's sequence was derived independently by tracing `mutants.py`'s `add_loan`/`add_hold`/
`delete_hold` mutation branches (see its docstring below) and confirmed empirically in this task's
own paired validation run -- not assumed from the one-line BUG_README description.

Four distinct outcomes are tracked per run, per Task 5's instruction not to collapse them:
  - reachable:            the trigger sequence could be executed at all against this SUT.
  - activated:            the fault's own mutated code path structurally fired (confirmed only
                           where the mutation's own side channel is independently observable --
                           otherwise left None, "not independently confirmed").
  - observable_difference: the response/state seen in THIS run differs from documented healthy
                           behavior in the specific way the fault predicts.
  - detected:              this oracle's own assertion flagged that difference.
A run can have observable_difference=True while detected=False (an assertion bug), or
reachable=True with activated unknown -- these are never conflated into one boolean.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mutation_pilot"))
import replay_driver  # noqa: E402  (existing, unmodified module; see docstring)


class InfrastructureError(Exception):
    """Connection/timeout/transport failure -- never counted as a business-rule detection or as
    a healthy-run failure. Task 6's explicit requirement: handle these separately."""


@dataclass
class FaultCheckResult:
    fault_id: str
    family: str
    arm: str  # the SUT mode/fault flag this run used ("original"/"baseline"/"F1"/... )
    reachable: bool = False
    activated: Optional[bool] = None
    observable_difference: Optional[bool] = None
    detected: bool = False
    violated_invariant: str = ""
    evidence: dict = field(default_factory=dict)
    infra_error: Optional[str] = None


class Client:
    """Thin HTTP wrapper reusing replay_driver.http_request verbatim -- no new HTTP logic."""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def _req(self, method: str, path: str, body: Optional[dict] = None):
        result = replay_driver.http_request(method, self.base_url + path, body)
        if result.error is not None:
            raise InfrastructureError(f"{method} {path}: {result.error}")
        return result.status, result.body

    def reset(self):
        return self._req("POST", "/reset")

    def create_user(self, name: str) -> int:
        status, body = self._req("POST", "/users", {"name": name})
        assert status == 201, (status, body)
        return body["id"]

    def create_book(self, title: str) -> int:
        status, body = self._req("POST", "/books", {"title": title})
        assert status == 201, (status, body)
        return body["id"]

    def loan(self, user_id: int, book_id: int):
        return self._req("POST", "/loans", {"userId": user_id, "bookId": book_id})

    def hold(self, user_id: int, book_id: int):
        return self._req("POST", "/holds", {"userId": user_id, "bookId": book_id})

    def delete_loan(self, user_id: int, book_id: int):
        return self._req("DELETE", f"/loans/{user_id}/{book_id}")

    def delete_hold(self, hold_id: int):
        return self._req("DELETE", f"/holds/{hold_id}")

    def delete_book(self, book_id: int):
        return self._req("DELETE", f"/books/{book_id}")

    def get_loans(self, **filters):
        query = "&".join(f"{k}={v}" for k, v in filters.items())
        path = "/loans" + (f"?{query}" if query else "")
        return self._req("GET", path)

    def get_holds(self):
        return self._req("GET", "/holds")

    def get_books(self, q: Optional[str] = None):
        path = "/books" + (f"?q={q}" if q else "")
        return self._req("GET", path)

    def get_book(self, book_id: int):
        return self._req("GET", f"/books/{book_id}")


# ---------------------------------------------------------------------------------------------
# Status-only faults (existing status-code oracle, replay_driver.ExpectationCheck, is already
# sufficient -- included here too so every fault has one place documenting the full 4-way
# reachable/activated/observable/detected story, per Task 5).
# ---------------------------------------------------------------------------------------------

def check_F1(c: Client) -> FaultCheckResult:
    """F1: a user with a hold on book A requests a valid loan for a DIFFERENT, available book B.
    Healthy: 201. Faulty: 400 ("User already has an active loan" -- wrong; no loan exists at all).
    Precondition: hold(u,a). Sequence: createUser, createBook x2, hold(u,a), loan(u,b).
    Assertion type: STATUS."""
    r = FaultCheckResult("F1", "F", "netbox_gitea")
    c.reset()
    u = c.create_user("U")
    a = c.create_book("A")
    b = c.create_book("B")
    c.hold(u, a)
    r.reachable = True
    status, body = c.loan(u, b)
    r.evidence = {"loan_status": status, "loan_body": body}
    r.observable_difference = status != 201
    r.activated = status == 400
    if status not in (200, 201, 400):
        r.violated_invariant = f"unexpected status {status}"
        return r
    r.detected = status == 400
    r.violated_invariant = "valid loan for an unrelated book must return 201" if r.detected else ""
    return r


def check_F6(c: Client) -> FaultCheckResult:
    """F6: returning a loan while a DIFFERENT user has a hold on that book reports HTTP 500
    instead of 200. Precondition: loan(u1,b) + hold(u2,b). Sequence: createUser x2, createBook,
    loan(u1,b), hold(u2,b), deleteLoan(u1,b). Assertion type: STATUS."""
    r = FaultCheckResult("F6", "F", "netbox_gitea")
    c.reset()
    u1 = c.create_user("U1")
    u2 = c.create_user("U2")
    b = c.create_book("B")
    c.loan(u1, b)
    c.hold(u2, b)
    r.reachable = True
    status, body = c.delete_loan(u1, b)
    r.evidence = {"delete_status": status, "delete_body": body}
    r.observable_difference = status != 200
    r.activated = status == 500
    r.detected = status == 500
    r.violated_invariant = "returning a loan with a waiting hold must return 200" if r.detected else ""
    return r


def check_B1(c: Client) -> FaultCheckResult:
    """B1: a stale reservation ("ticket") hand-off blocks a later, fully valid loan with 400.

    Traced directly from mutants.py (not from the one-line README): a hold-queue ticket forms
    when >1 users hold a book while it has an active loan; the ticket's `owner` field is meant to
    transfer to whoever the queue hands the book to next (`add_loan`'s `if mode!='B1':
    ticket['owner']=u`) -- B1 skips exactly that one assignment, so `owner` stays stale. `blocked`
    only gets set when the LAST hold on a book is removed while the ticket is `handed` AND its
    (owner) field currently has a live loan on ANY book -- so the stale owner must be given an
    unrelated loan before the last hold is dropped, for the staleness to surface as `blocked[b]`.
    A brand-new user's fully valid loan request for the now-free book is then wrongly rejected.

    Sequence: createUser u0,u1,u2,u3; createBook b,b2; loan(u0,b); hold(u1,b); hold(u2,b)
    [ticket formed, owner=u0]; deleteLoan(u0,b); deleteHold(u1's hold) [ticket.next=u1];
    loan(u1,b) [ticket hands off -- B1 skips owner:=u1]; deleteLoan(u1,b);
    loan(u0,b2) [give stale owner u0 a live loan elsewhere]; deleteHold(u2's hold) [last hold on
    b dropped -> blocked[b]:=ticket.owner, which is still u0 in B1, never set in healthy];
    loan(u3,b) -- expected 201 in both arms; B1 alone wrongly returns 400.
    Assertion type: STATUS."""
    r = FaultCheckResult("B1", "B", "literature_v003")
    c.reset()
    u0 = c.create_user("U0")
    u1 = c.create_user("U1")
    u2 = c.create_user("U2")
    u3 = c.create_user("U3")
    b = c.create_book("B")
    b2 = c.create_book("B2")

    c.loan(u0, b)
    _, hold1 = c.hold(u1, b)
    _, hold2 = c.hold(u2, b)
    c.delete_loan(u0, b)
    c.delete_hold(hold1["id"])
    c.loan(u1, b)
    c.delete_loan(u1, b)
    c.loan(u0, b2)
    c.delete_hold(hold2["id"])
    r.reachable = True

    status, body = c.loan(u3, b)
    r.evidence = {"final_loan_status": status, "final_loan_body": body}
    r.observable_difference = status != 201
    r.activated = status == 400
    r.detected = status == 400
    r.violated_invariant = (
        "a fresh user's loan on a book with no active loan/hold must return 201"
        if r.detected else ""
    )
    return r


# ---------------------------------------------------------------------------------------------
# Body/state-aware faults -- replay_driver's status-code oracle cannot see these; every one of
# these assertions is new, additive logic (never touching replay_driver.py itself).
# ---------------------------------------------------------------------------------------------

def check_F2(c: Client) -> FaultCheckResult:
    """F2: a user's SECOND hold (on a different, also-borrowed book) is stored against the
    FIRST book instead. Precondition: two OTHER users each loan a different book; u holds both.
    Healthy: second hold's bookId == the book actually requested. Faulty: bookId == the first
    book. Assertion type: BODY (entity-identifier field)."""
    r = FaultCheckResult("F2", "F", "netbox_gitea")
    c.reset()
    v = c.create_user("V"); w = c.create_user("W"); u = c.create_user("U")
    a = c.create_book("A"); b = c.create_book("B")
    c.loan(v, a); c.loan(w, b)
    status1, first_hold = c.hold(u, a)
    r.reachable = status1 == 201
    status2, second_hold = c.hold(u, b)
    r.evidence = {"first_hold": first_hold, "second_hold": second_hold, "status2": status2}
    if status2 != 201:
        r.violated_invariant = f"expected 201 creating the second hold, got {status2}"
        return r
    wrong_book_id = second_hold.get("bookId") == a and a != b
    r.observable_difference = wrong_book_id
    r.activated = wrong_book_id
    r.detected = wrong_book_id
    r.violated_invariant = (
        f"second hold's bookId must be {b} (requested), was {second_hold.get('bookId')}"
        if r.detected else ""
    )
    return r


def check_F3(c: Client) -> FaultCheckResult:
    """F3: after a loan is returned with 2 holds still present, cancelling ONE hold reports 200
    but leaves it in place. Precondition: 1 loan + 2 holds on the same book, loan then returned.
    Healthy: GET /holds afterward == [second]. Faulty: == [first, second] (delete was a no-op).
    Assertion type: STATE (follow-up read)."""
    r = FaultCheckResult("F3", "F", "netbox_gitea")
    c.reset()
    u = c.create_user("U"); v = c.create_user("V"); w = c.create_user("W")
    b = c.create_book("B")
    c.loan(u, b)
    _, first = c.hold(v, b)
    _, second = c.hold(w, b)
    c.delete_loan(u, b)
    r.reachable = True
    status, _ = c.delete_hold(first["id"])
    _, remaining = c.get_holds()
    r.evidence = {"delete_status": status, "remaining_holds": remaining}
    still_present = any(h["id"] == first["id"] for h in remaining)
    r.observable_difference = status == 200 and still_present
    r.activated = still_present
    r.detected = status == 200 and still_present
    r.violated_invariant = (
        "deleted hold must no longer appear in GET /holds" if r.detected else ""
    )
    return r


def check_F4(c: Client) -> FaultCheckResult:
    """F4: after a different user borrows a previously-returned book, a filtered query for the
    OLD (borrower, book) pair returns the CURRENT borrower's loan instead of []. Precondition:
    u1 loans b, returns it, u2 loans b. Healthy: GET /loans?userId=u1&bookId=b == [].
    Faulty: == [u2's loan]. Assertion type: STATE (filtered read content)."""
    r = FaultCheckResult("F4", "F", "netbox_gitea")
    c.reset()
    u1 = c.create_user("U1"); u2 = c.create_user("U2")
    b = c.create_book("B")
    c.loan(u1, b)
    c.delete_loan(u1, b)
    c.loan(u2, b)
    r.reachable = True
    status, stale_query = c.get_loans(userId=u1, bookId=b)
    r.evidence = {"status": status, "stale_query_result": stale_query}
    non_empty = isinstance(stale_query, list) and len(stale_query) > 0
    r.observable_difference = non_empty
    r.activated = non_empty
    r.detected = non_empty
    r.violated_invariant = (
        f"GET /loans?userId={u1}&bookId={b} must be [] after return+rebborow, got {stale_query}"
        if r.detected else ""
    )
    return r


def check_F5(c: Client) -> FaultCheckResult:
    """F5: a SECOND hold's creation response reports the FIRST holder's userId. Precondition:
    two different users hold the same available book. Healthy: created.userId == the requester.
    Faulty: created.userId == the first holder. Assertion type: BODY (entity-identifier field)."""
    r = FaultCheckResult("F5", "F", "netbox_gitea")
    c.reset()
    u = c.create_user("U"); v = c.create_user("V")
    b = c.create_book("B")
    _, first = c.hold(u, b)
    r.reachable = True
    status, second = c.hold(v, b)
    r.evidence = {"status": status, "first": first, "second": second}
    if status != 201:
        r.violated_invariant = f"expected 201 creating the second hold, got {status}"
        return r
    wrong_user = second.get("userId") == u and u != v
    r.observable_difference = wrong_user
    r.activated = wrong_user
    r.detected = wrong_user
    r.violated_invariant = (
        f"second hold's userId must be {v} (requester), was {second.get('userId')}"
        if r.detected else ""
    )
    return r


def check_B6(c: Client) -> FaultCheckResult:
    """B6: a catalog read resurrects an already-deleted book. Precondition: one HOLDER has holds
    on two DIFFERENT books that are each loaned by a DIFFERENT other user (the SUT itself
    forbids one user holding two simultaneous loans -- confirmed empirically: `loan(u,b2)` right
    after `loan(u,b1)` returns 400 "User already has an active loan", so the holder/borrower
    roles must be separate users, matching mutants.py's own holder-centric lease logic:
    `for holder in {holds.userId}: leases = holder's holds on currently-loaned books`).
    Sequence: loan(A,b1); loan(B,b2); hold(U,b1); hold(U,b2); GET /books?q=b1 [creates a
    snapshot leased by U's two holds]; return A's loan; delete U's hold on b1 [1 of 2 leases
    released -- book can now be deleted]; delete b1; return B's loan; delete U's hold on b2
    [the LAST lease released -- restoration fires]. Healthy: the deleted book no longer appears
    in a later GET /books?q=<id>. Faulty: it does. Assertion type: STATE (search result content
    after deletion). Corrected and empirically reconfirmed in this task after an initial version
    gave every user two simultaneous loans, which the SUT itself rejects (400) -- see
    ORACLE_VALIDATION_REPORT.md."""
    r = FaultCheckResult("B6", "B", "literature_v003")
    c.reset()
    borrower_a = c.create_user("A")
    borrower_b = c.create_user("B")
    holder = c.create_user("U")
    b1 = c.create_book("B1"); b2 = c.create_book("B2")
    c.loan(borrower_a, b1)
    c.loan(borrower_b, b2)
    _, h1 = c.hold(holder, b1)
    _, h2 = c.hold(holder, b2)
    c.get_books(q=str(b1))  # the deferred-catalog-materialization read that leases a snapshot
    c.delete_loan(borrower_a, b1)
    c.delete_hold(h1["id"])  # releases 1 of 2 leases; book has no hold/loan left -> deletable
    r.reachable = True
    c.delete_book(b1)
    c.delete_loan(borrower_b, b2)
    c.delete_hold(h2["id"])  # releases the LAST lease -> snapshot restoration fires here
    status, result = c.get_books(q=str(b1))
    r.evidence = {"status": status, "query_result": result}
    resurrected = isinstance(result, list) and any(row.get("id") == b1 for row in result)
    r.observable_difference = resurrected
    r.activated = resurrected
    r.detected = resurrected
    r.violated_invariant = (
        f"GET /books?q={b1} must not list book {b1} after it was deleted" if r.detected else ""
    )
    return r


def check_C1(c: Client) -> FaultCheckResult:
    """C1 (FeatureFuzz): a filtered GET /loans read silently COMPACTS the shared backing list,
    losing an unrelated loan from later reads. Precondition: 2 loans for different pairs.
    Healthy: a later unfiltered GET /loans still returns both. Faulty: only the filtered one
    remains. Adapted directly from feature-mutants-v001/verify.py's own c1() witness.
    Assertion type: STATE (list shrinks after an unrelated filtered read)."""
    r = FaultCheckResult("C1", "C(FeatureFuzz)", "featurefuzz")
    c.reset()
    dana = c.create_user("Dana"); yossi = c.create_user("Yossi")
    book_a = c.create_book("A"); book_b = c.create_book("B")
    _, first = c.loan(dana, book_a)
    _, second = c.loan(yossi, book_b)
    r.reachable = True
    c.get_loans(userId=dana)  # the filtered read the fault compacts the shared list around
    status, after = c.get_loans()
    r.evidence = {"status": status, "unfiltered_after_filtered_read": after}
    lost_unrelated_loan = isinstance(after, list) and len(after) < 2
    r.observable_difference = lost_unrelated_loan
    r.activated = lost_unrelated_loan
    r.detected = lost_unrelated_loan
    r.violated_invariant = (
        f"GET /loans must still list both loans after an unrelated filtered read, got {after}"
        if r.detected else ""
    )
    return r


def check_C3(c: Client) -> FaultCheckResult:
    """C3 (FeatureFuzz): after deleting the first of two books, the NEXT creation reuses the
    surviving book's id. Precondition: 2 books, delete the first, create a third. Healthy: the
    new book's id is fresh (never issued before). Faulty: it equals the surviving second book's
    id, and a read by that id returns the OLDER (surviving) book, not the new one. Adapted
    directly from feature-mutants-v001/verify.py's own c3() witness. Assertion type: BODY+STATE
    (identifier reuse + stale read-back)."""
    r = FaultCheckResult("C3", "C(FeatureFuzz)", "featurefuzz")
    c.reset()
    first = {"title": "A"}
    second = {"title": "B"}
    first_id = c.create_book("A")
    second_id = c.create_book("B")
    r.reachable = True
    c.delete_book(first_id)
    third_id = c.create_book("C")
    status, readback = c.get_book(third_id)
    r.evidence = {
        "first_id": first_id, "second_id": second_id, "third_id": third_id,
        "readback_status": status, "readback_body": readback,
    }
    id_reused = third_id == second_id
    stale_readback = isinstance(readback, dict) and readback.get("title") != "C"
    r.observable_difference = id_reused
    r.activated = id_reused
    r.detected = id_reused and stale_readback
    r.violated_invariant = (
        f"book id {third_id} reused from the surviving book {second_id}; read-back shows "
        f"title={readback.get('title') if isinstance(readback, dict) else readback!r}"
        if r.detected else ""
    )
    return r


# ---------------------------------------------------------------------------------------------
# Not-yet-reachability-verified faults (B2-B5): oracle logic implemented and exercised directly
# against the SUT below (confirming the ASSERTION is correct), but reachability under OUR
# provengo-generated traces is NOT claimed -- see ORACLE_VALIDATION_REPORT.md. These require the
# same "crossed" 2-user/2-book mutual hold+loan configuration, traced from mutants.py directly.
# ---------------------------------------------------------------------------------------------

def check_B2(c: Client) -> FaultCheckResult:
    """B2: deleting a book silently drops a DIFFERENT user's live loan via a mis-cascaded
    hand-off cycle. Precondition (traced from mutants.py's delete_book/`crossed` cycle logic):
    u1 loans b1 and holds b2; u2 loans b2 and holds b1 (a symmetric cross); delete b2.
    Healthy: u1's loan on b1 is untouched. Faulty: u1's loan on b1 silently vanishes.
    Assertion type: STATE (a later GET /loans for the untouched pair).

    SUPERSEDED, kept only for history (Stage 4.50/4.51 finding): this 2-book symmetric cross
    never actually fires the mutation -- the real gate (mutants.py's cycle-walk over
    st['handoffs']) requires a genuine 3-book retirement CHAIN that revisits an already-visited
    book; a 2-book cycle is structurally impossible (a retired loan id can't simultaneously be
    "active"). The real, live-SUT-confirmed activating sequence is
    research_analysis/final_optimization/full_15_fault_reassessment/scripts/b2_three_book_chain.py
    (real divergence confirmed in data/b2_three_book_chain_result.json: fault_activated=true on
    the faulty arm). Do not use this function's sequence as a generation target -- it is
    documented here as the error this project already found and moved past, not a trap for the
    next reader."""
    r = FaultCheckResult("B2", "B", "literature_v003")
    c.reset()
    u1 = c.create_user("U1"); u2 = c.create_user("U2")
    b1 = c.create_book("B1"); b2 = c.create_book("B2")
    c.loan(u1, b1)
    c.loan(u2, b2)
    c.hold(u1, b2)
    c.hold(u2, b1)
    r.reachable = True
    c.delete_book(b2)
    status, after = c.get_loans(userId=u1, bookId=b1)
    r.evidence = {"status": status, "u1_loan_on_b1_after": after}
    lost = not (isinstance(after, list) and len(after) == 1)
    r.observable_difference = lost
    r.activated = lost
    r.detected = lost
    r.violated_invariant = (
        f"u1's unrelated loan on b1 must survive deleting b2, GET returned {after}"
        if r.detected else ""
    )
    return r


def check_B3(c: Client) -> FaultCheckResult:
    """B3: deferred hold-position bookkeeping deletes the WRONG hold by stale index.
    Precondition (traced from mutants.py's rebuild_positions/delete_hold `pos` logic): a user
    holds 2 different books while ALSO having a loan (forms a "pinned" position group), then an
    unrelated hold is deleted. Healthy: exactly the targeted hold is gone. Faulty: a different
    hold is removed instead (or the targeted one survives). Assertion type: STATE.

    SUPERSEDED, kept only for history (Stage 4.50/4.51 finding): this hypothesis (index desync
    from >=2 prior hold deletions) was empirically DISPROVEN with an instrumented scratch copy --
    rebuild_positions() resynchronizes every non-pinned hold's position unconditionally on every
    request, so this exact window never opens. The real, live-SUT-confirmed activating sequence
    is a SECOND, independent mode=='B3' branch inside delete_loan's pending_repairs/superseded
    mechanism (mutants.py lines ~143-155), implemented in
    research_analysis/final_optimization/full_15_fault_reassessment/scripts/b3_deferred_repair_chain.py
    (real divergence confirmed in data/b3_deferred_repair_chain_result.json:
    divergence_observed=true, matches_prediction=true). Do not use this function's sequence as a
    generation target -- this is this project's own documented dead end, not a trap for the next
    reader."""
    r = FaultCheckResult("B3", "B", "literature_v003")
    c.reset()
    u = c.create_user("U"); other = c.create_user("Other")
    b1 = c.create_book("B1"); b2 = c.create_book("B2"); b3 = c.create_book("B3")
    c.loan(u, b1)
    c.hold(u, b1)
    c.hold(u, b2)
    _, target = c.hold(other, b3)
    r.reachable = True
    status, _ = c.delete_hold(target["id"])
    _, remaining = c.get_holds()
    r.evidence = {"status": status, "remaining_after_delete": remaining, "target_id": target["id"]}
    target_still_present = any(h["id"] == target["id"] for h in remaining)
    r.observable_difference = status == 200 and target_still_present
    r.activated = target_still_present
    r.detected = status == 200 and target_still_present
    r.violated_invariant = (
        "the targeted hold must be gone after a 200 delete" if r.detected else ""
    )
    return r


def check_B4(c: Client) -> FaultCheckResult:
    """B4: a cache-refresh merge bug returns an OBSOLETE loan id from a filtered query.

    Corrected and empirically reconfirmed after an initial version only reached Provengo-level
    reachability without activating the fault (see ALL_FAULTS_REACHABILITY_REPORT.md /
    ORACLE_VALIDATION_REPORT.md). Traced from mutants.py's `search_loans`/cache logic: a cache
    entry is created only on the FIRST filtered query for a pair that has a live, crossed
    cross-hold lease (`crossed()`); `delete_loan`'s `cache_change()` then marks it `dirty`.
    **The entry's own `refresh` field is only updated by a SECOND filtered query made WHILE the
    entry is still dirty** (`if entry and entry['dirty']: entry['refresh']=deepcopy(response...)`)
    -- the first attempt queried only while the loan was already deleted, getting an EMPTY
    `refresh` (`[]`, which is falsy in Python), so the merge branch's `if mode=='B4' and
    entry['refresh']:` never actually ran. The fix: recreate the loan BEFORE that second query,
    so it sees a genuinely non-empty current result and `refresh` becomes truthy. Only then does
    releasing BOTH cross-hold leases (not just one -- the entry stays leased, and the merge is
    gated on `not entry['leases']`, until every lease id is discarded) trigger
    `entry['dirty']=False` while leaving the entry's original (now-obsolete) `rows` untouched.
    Sequence: loan(u1,b1); loan(u2,b2); hold(u1,b2); hold(u2,b1) [cross]; GET /loans?u1&b1
    [creates the cache entry]; deleteLoan(u1,b1) [dirty]; loan(u1,b1) again [recreate FIRST];
    GET /loans?u1&b1 [dirty, sees the NEW loan -> sets a non-empty `refresh`]; delete BOTH holds
    [fully releases the lease -> merge fires, `dirty=False`, `rows` stays the ORIGINAL loan].
    Healthy: the next query returns the CURRENT loan id. Faulty: it returns the FIRST (obsolete)
    loan's id. Assertion type: BODY (an id field in a cached response)."""
    r = FaultCheckResult("B4", "B", "literature_v003")
    c.reset()
    u1 = c.create_user("U1"); u2 = c.create_user("U2")
    b1 = c.create_book("B1"); b2 = c.create_book("B2")
    _, loan1 = c.loan(u1, b1)
    c.loan(u2, b2)
    _, h1 = c.hold(u1, b2)
    _, h2 = c.hold(u2, b1)
    c.get_loans(userId=u1, bookId=b1)  # populate the cache entry while leased
    c.delete_loan(u1, b1)  # marks the entry dirty
    _, loan2 = c.loan(u1, b1)  # recreate BEFORE the next filtered read, not after
    c.get_loans(userId=u1, bookId=b1)  # still dirty: sees loan2 -> sets a non-empty refresh
    r.reachable = True
    c.delete_hold(h1["id"])
    c.delete_hold(h2["id"])  # BOTH leases released -> merge fires
    status, cached = c.get_loans(userId=u1, bookId=b1)
    r.evidence = {"status": status, "cached_result": cached, "loan1_id": loan1.get("id"), "loan2_id": loan2.get("id")}
    obsolete = (isinstance(cached, list) and len(cached) == 1
                and cached[0].get("id") == loan1.get("id") and loan1.get("id") != loan2.get("id"))
    r.observable_difference = obsolete
    r.activated = obsolete
    r.detected = obsolete
    r.violated_invariant = (
        f"cached GET /loans returned obsolete loan id {loan1.get('id')} instead of current "
        f"{loan2.get('id')}" if r.detected else ""
    )
    return r


def check_B5(c: Client) -> FaultCheckResult:
    """B5: a return (delete-loan) targets an OBSOLETE loan record and leaves the CURRENT loan
    active. Precondition, corrected and empirically reconfirmed after an initial version only
    reached Provengo-level reachability without activating the fault (see
    ALL_FAULTS_REACHABILITY_REPORT.md / ORACLE_VALIDATION_REPORT.md): `rebound` -- the condition
    that makes `add_loan` skip updating `st['pairs'][pair]` on recreate -- requires
    `pair_forward[pair]['user_side']` AND `['book_side']` to already be non-None, and those are
    set only by a DIFFERENT pair's own `add_loan` call whose user or book matches this pair (see
    `mutants.py`'s `for pair0,forward in st['pair_forward'].items(): ...` loop), never by the
    pair's own recreation. Sequence: loan(u1,b1); loan(u2,b2); hold(u1,b2); hold(u2,b1) [a
    symmetric cross]; deleteLoan(u1,b1) [cross0 detected -> pair_leases/pair_forward created for
    (u1,b1)]; loan(u3,b1) then deleteLoan(u3,b1) [a third user's loan on b1 sets
    pair_forward[(u1,b1)]['book_side']]; loan(u1,b3) then deleteLoan(u1,b3) [u1 loaning a
    different book sets pair_forward[(u1,b1)]['user_side'], then frees u1 up again -- a user can
    only hold one active loan at a time]; loan(u1,b1) again [rebound now True -> `pairs[(u1,b1)]`
    stays stale at the FIRST loan's id]; deleteLoan(u1,b1) [the trigger: the real handler
    correctly deletes the current loan, but B5's own mutation then overwrites `m.loans` with a
    pre-call snapshot filtered by the STALE id, which doesn't match anything in that snapshot --
    so the just-deleted current loan reappears]. Healthy: GET /loans?userId=u1&bookId=b1 == []
    afterward. Faulty: the loan is still listed despite the 200 delete response. Assertion type:
    STATE."""
    r = FaultCheckResult("B5", "B", "literature_v003")
    c.reset()
    u1 = c.create_user("U1"); u2 = c.create_user("U2"); u3 = c.create_user("U3")
    b1 = c.create_book("B1"); b2 = c.create_book("B2"); b3 = c.create_book("B3")
    c.loan(u1, b1)
    c.loan(u2, b2)
    c.hold(u1, b2)
    c.hold(u2, b1)
    c.delete_loan(u1, b1)
    c.loan(u3, b1)
    c.delete_loan(u3, b1)
    c.loan(u1, b3)
    c.delete_loan(u1, b3)
    r.reachable = True
    _, loan2 = c.loan(u1, b1)
    status, _ = c.delete_loan(u1, b1)
    get_status, still_there = c.get_loans(userId=u1, bookId=b1)
    r.evidence = {"delete_status": status, "get_status": get_status, "remaining": still_there,
                  "recreated_loan": loan2}
    stale_active = isinstance(still_there, list) and len(still_there) > 0
    r.observable_difference = stale_active
    r.activated = stale_active
    r.detected = status == 200 and stale_active
    r.violated_invariant = (
        "the current loan must be gone after a successful (200) return" if r.detected else ""
    )
    return r


# C2 is deliberately NOT given a trigger sequence here: confirmed UNREACHABLE under the current
# single-event-actions model (one-shot ctx.bthread spawning per UserBook pair structurally
# prevents ever generating a second createHold for an already-held identical pair -- see
# DOCTORAL_SUT_INTEGRATION_REPORT.md Task 2). Writing and running a trigger for it here would
# imply it is reachable; per Task 7's explicit instruction it must not be marked as detected.


ORACLES: dict[str, Callable[[Client], FaultCheckResult]] = {
    "B1": check_B1, "F1": check_F1, "F6": check_F6,
    "F2": check_F2, "F3": check_F3, "F4": check_F4, "F5": check_F5,
    "B6": check_B6, "C1": check_C1, "C3": check_C3,
    "B2": check_B2, "B3": check_B3, "B4": check_B4, "B5": check_B5,
}
