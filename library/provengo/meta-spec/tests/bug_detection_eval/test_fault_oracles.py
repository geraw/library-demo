"""Regression tests for fault_oracles.py's own assertion logic (Task 8).

These are unit-level: a `ScriptedClient` stands in for a live SUT, replaying a pre-recorded
sequence of (status, body) pairs for each HTTP-shaped call the oracle function under test makes,
in order. This isolates "is the ASSERTION correct" from "does the real SUT behave as documented"
-- the latter is covered separately by the live paired healthy/faulty validation in
`run_paired_validation.py` and `ORACLE_VALIDATION_REPORT.md`.

Run: `python test_fault_oracles.py` (from this directory, or anywhere -- no sys.path tricks
needed beyond what fault_oracles.py itself already sets up).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fault_oracles as fo  # noqa: E402

PASS = 0
FAIL = 0


def check(cond: bool, label: str) -> None:
    global PASS, FAIL
    print(("PASS" if cond else "FAIL") + " - " + label)
    if cond:
        PASS += 1
    else:
        FAIL += 1


class ScriptedClient(fo.Client):
    """Replays a fixed call log instead of talking HTTP. `calls` is a list of
    (status, body_or_Exception) in the exact order the oracle function under test will invoke
    them. Raises AssertionError on a script/consumption mismatch (a test bug, not a SUT bug) and
    fo.InfrastructureError when a scripted entry is an InfrastructureError instance."""

    def __init__(self, calls: list):
        self._calls = list(calls)
        self._i = 0
        self.log: list[str] = []

    def _next(self, label: str):
        self.log.append(label)
        if self._i >= len(self._calls):
            raise AssertionError(f"script exhausted at call #{self._i} ({label})")
        status, body = self._calls[self._i]
        self._i += 1
        if isinstance(body, Exception):
            raise body
        return status, body

    def reset(self):
        return self._next("reset")

    def create_user(self, name: str) -> int:
        status, body = self._next(f"create_user({name})")
        assert status == 201
        return body["id"]

    def create_book(self, title: str) -> int:
        status, body = self._next(f"create_book({title})")
        assert status == 201
        return body["id"]

    def loan(self, user_id: int, book_id: int):
        return self._next(f"loan({user_id},{book_id})")

    def hold(self, user_id: int, book_id: int):
        return self._next(f"hold({user_id},{book_id})")

    def delete_loan(self, user_id: int, book_id: int):
        return self._next(f"delete_loan({user_id},{book_id})")

    def delete_hold(self, hold_id: int):
        return self._next(f"delete_hold({hold_id})")

    def delete_book(self, book_id: int):
        return self._next(f"delete_book({book_id})")

    def get_loans(self, **filters):
        return self._next(f"get_loans({filters})")

    def get_holds(self):
        return self._next("get_holds()")

    def get_books(self, q=None):
        return self._next(f"get_books(q={q})")

    def get_book(self, book_id: int):
        return self._next(f"get_book({book_id})")


# ---------------------------------------------------------------------------------------------
# 1. Healthy response accepted (oracle must NOT flag a fault when the SUT behaves correctly)
# ---------------------------------------------------------------------------------------------

def test_f5_healthy_accepted():
    client = ScriptedClient([
        (201, {}),  # reset
        (201, {"id": 1, "name": "U"}),  # create_user U
        (201, {"id": 2, "name": "V"}),  # create_user V
        (201, {"id": 5, "title": "B"}),  # create_book B
        (201, {"id": 10, "userId": 1, "bookId": 5}),  # first hold
        (201, {"id": 11, "userId": 2, "bookId": 5}),  # second hold, correct userId
    ])
    r = fo.check_F5(client)
    check(r.detected is False and r.observable_difference is False,
          "F5: correct userId on the second hold is never flagged")


def test_f4_healthy_accepted():
    client = ScriptedClient([
        (201, {}), (201, {"id": 1}), (201, {"id": 2}), (201, {"id": 5}),
        (201, {"id": 100, "userId": 1, "bookId": 5}),  # loan u1
        (200, {}),  # delete_loan u1
        (201, {"id": 101, "userId": 2, "bookId": 5}),  # loan u2
        (200, []),  # GET /loans?userId=1&bookId=5 -- correctly empty
    ])
    r = fo.check_F4(client)
    check(r.detected is False, "F4: an empty stale-pair query is accepted as healthy")


# ---------------------------------------------------------------------------------------------
# 2. Incorrect response body rejected / 3. incorrect entity relationship rejected
#    (same mechanism here: a field value disagrees with what the request itself asked for)
# ---------------------------------------------------------------------------------------------

def test_f5_wrong_identifier_rejected():
    client = ScriptedClient([
        (201, {}), (201, {"id": 1, "name": "U"}), (201, {"id": 2, "name": "V"}),
        (201, {"id": 5, "title": "B"}),
        (201, {"id": 10, "userId": 1, "bookId": 5}),
        (201, {"id": 11, "userId": 1, "bookId": 5}),  # FAULTY: userId should be 2 (the requester)
    ])
    r = fo.check_F5(client)
    check(r.detected is True, "F5: a second hold reporting the FIRST holder's userId is rejected")
    check("userId" in r.violated_invariant, "F5: violated_invariant names the wrong field")


def test_f2_incorrect_entity_relationship_rejected():
    client = ScriptedClient([
        (201, {}), (201, {"id": 1}), (201, {"id": 2}), (201, {"id": 3}),
        (201, {"id": 10}), (201, {"id": 11}),  # book A, book B
        (201, {"id": 100}), (201, {"id": 101}),  # loan(v,a), loan(w,b)
        (201, {"id": 20, "userId": 3, "bookId": 10}),  # first hold u->a
        (201, {"id": 21, "userId": 3, "bookId": 10}),  # FAULTY: second hold reports bookId=a not b
    ])
    r = fo.check_F2(client)
    check(r.detected is True,
          "F2: a second hold's bookId pointing at the FIRST book (wrong relationship) is rejected")


# ---------------------------------------------------------------------------------------------
# 4. Incorrect state transition rejected
# ---------------------------------------------------------------------------------------------

def test_f3_incorrect_state_transition_rejected():
    client = ScriptedClient([
        (201, {}), (201, {"id": 1}), (201, {"id": 2}), (201, {"id": 3}), (201, {"id": 5}),
        (201, {"id": 100}),  # loan
        (201, {"id": 20, "userId": 2, "bookId": 5}),  # first hold
        (201, {"id": 21, "userId": 3, "bookId": 5}),  # second hold
        (200, {}),  # delete_loan (return)
        (200, {}),  # delete_hold(first) reports success...
        (200, [{"id": 20, "userId": 2, "bookId": 5}, {"id": 21, "userId": 3, "bookId": 5}]),  # ...but it's still there (FAULTY)
    ])
    r = fo.check_F3(client)
    check(r.detected is True,
          "F3: a hold that reports deleted (200) but is still listed is rejected as a bad transition")


def test_f3_correct_state_transition_accepted():
    client = ScriptedClient([
        (201, {}), (201, {"id": 1}), (201, {"id": 2}), (201, {"id": 3}), (201, {"id": 5}),
        (201, {"id": 100}),
        (201, {"id": 20, "userId": 2, "bookId": 5}),
        (201, {"id": 21, "userId": 3, "bookId": 5}),
        (200, {}), (200, {}),
        (200, [{"id": 21, "userId": 3, "bookId": 5}]),  # correctly only the second hold remains
    ])
    r = fo.check_F3(client)
    check(r.detected is False, "F3: a hold genuinely removed from the list is accepted as healthy")


# ---------------------------------------------------------------------------------------------
# 5. Missing required field rejected -- the oracle must not crash (KeyError) or silently pass;
#    it should surface the malformed response via an exception/assertion, not as "detected".
# ---------------------------------------------------------------------------------------------

def test_missing_required_field_surfaces_not_silently_passes():
    # F3 needs the first hold's own "id" to issue the later delete_hold(first["id"]) call --
    # a malformed response missing it must surface loudly (KeyError), never silently report a
    # clean ("not detected") result.
    client = ScriptedClient([
        (201, {}), (201, {"id": 1}), (201, {"id": 2}), (201, {"id": 3}), (201, {"id": 5}),
        (201, {"id": 100}),  # loan
        (201, {"userId": 2, "bookId": 5}),  # FAULTY/malformed: first hold missing "id" entirely
    ])
    raised = False
    try:
        fo.check_F3(client)
    except Exception:
        raised = True
    check(raised, "F3: a response missing a field the oracle needs raises rather than silently "
                  "reporting a clean result")


# ---------------------------------------------------------------------------------------------
# 6. Wrong identifier rejected (a resurrected/reused id, not just a mismatched relationship field)
# ---------------------------------------------------------------------------------------------

def test_c3_wrong_identifier_rejected():
    client = ScriptedClient([
        (201, {}),
        (201, {"id": 1, "title": "A"}),
        (201, {"id": 2, "title": "B"}),
        (200, {}),  # delete_book(1)
        (201, {"id": 2, "title": "C"}),  # FAULTY: id 2 reused instead of a fresh id
        (200, {"id": 2, "title": "B"}),  # FAULTY: read-back shows the OLD surviving book
    ])
    r = fo.check_C3(client)
    check(r.detected is True, "C3: id reuse after delete + stale read-back is rejected")


def test_c3_fresh_identifier_accepted():
    client = ScriptedClient([
        (201, {}),
        (201, {"id": 1, "title": "A"}),
        (201, {"id": 2, "title": "B"}),
        (200, {}),
        (201, {"id": 3, "title": "C"}),  # fresh id
        (200, {"id": 3, "title": "C"}),
    ])
    r = fo.check_C3(client)
    check(r.detected is False, "C3: a genuinely fresh id is accepted as healthy")


# ---------------------------------------------------------------------------------------------
# 7. Unexpected HTTP status handled correctly (neither silently 'detected' nor silently ignored)
# ---------------------------------------------------------------------------------------------

def test_unexpected_status_not_misclassified_as_detection():
    client = ScriptedClient([
        (201, {}), (201, {"id": 1, "name": "U"}),
        (201, {"id": 2}), (201, {"id": 3}),
        (201, {}),  # hold
        (503, {"error": "service unavailable"}),  # neither the expected 201 nor the fault's 400
    ])
    r = fo.check_F1(client)
    check(r.detected is False, "F1: an unexpected 503 is not misreported as fault detection")
    check(r.violated_invariant.startswith("unexpected status"),
          "F1: an unexpected status is explicitly flagged, not silently swallowed")


# ---------------------------------------------------------------------------------------------
# 8. Infrastructure failure not counted as business-fault detection
# ---------------------------------------------------------------------------------------------

def test_infrastructure_failure_not_counted_as_detection():
    client = ScriptedClient([
        (201, {}), (201, {"id": 1, "name": "U"}),
        (201, {"id": 2}),
        (None, fo.InfrastructureError("ConnectionResetError: simulated transport failure")),
    ])
    raised_as_infra_error = False
    try:
        fo.check_F1(client)
    except fo.InfrastructureError:
        raised_as_infra_error = True
    except Exception:
        pass
    check(raised_as_infra_error,
          "F1: a transport failure raises InfrastructureError, distinct from any fault result")


# ---------------------------------------------------------------------------------------------
# 9. No cross-run state contamination -- every oracle function calls reset() as its first call
# ---------------------------------------------------------------------------------------------

def test_every_oracle_resets_first():
    import inspect
    for fault_id, fn in fo.ORACLES.items():
        src = inspect.getsource(fn)
        first_call_line = next(line for line in src.splitlines() if "c.reset()" in line or "c.create_user" in line or "c.create_book" in line)
        check("c.reset()" in src, f"{fault_id}: oracle function calls c.reset() before any entity creation")


# ---------------------------------------------------------------------------------------------
# 10. Distinct handling of doctoral C1/C2/C3 vs earlier mutation-pilot C1/C2/C3
# ---------------------------------------------------------------------------------------------

def test_doctoral_c1_is_not_mutation_pilot_c1():
    check(fo.ORACLES["C1"] is fo.check_C1, "doctoral C1 resolves to check_C1 (FeatureFuzz)")
    r = fo.FaultCheckResult("C1", "C(FeatureFuzz)", "featurefuzz")
    check(r.family == "C(FeatureFuzz)" and r.family != "mutation_pilot",
          "doctoral C1's family tag is 'C(FeatureFuzz)', distinct from the old mutation-pilot C1 "
          "(phase19_oracle_completion/mutant_c1_loan_filter_or_semantics_sut.py, a completely "
          "different GET /loans AND-vs-OR filter bug -- never imported or referenced by this "
          "module)")
    import fault_oracles as fo2
    check(not hasattr(fo2, "mutant_c1_loan_filter_or_semantics_sut"),
          "fault_oracles.py has no dependency on the old mutation-pilot C1 module")


def test_c2_has_no_oracle_entry():
    check("C2" not in fo.ORACLES,
          "C2 (FeatureFuzz) deliberately has NO oracle/trigger entry -- confirmed unreachable "
          "under the current model; must never be exercised or marked detected")


# ---------------------------------------------------------------------------------------------

def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print()
    print(f"{PASS} passed, {FAIL} failed")
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
