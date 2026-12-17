"""Pure-logic unit tests for state_fault_adapters.py's FINDERS -- synthetic traces, no SUT/replay.
Only tests applicability detection (does the finder locate the right precondition shape, and
correctly NOT fire when the shape is missing/incomplete); DETECTED/NOT_DETECTED verdict logic
(the _xN_detected functions) needs real healthy/faulty replay log entries and is exercised
separately in the small-sample real-SUT validation documented in FAULT_PIPELINE_INTEGRATION.md,
mirroring how Phase 2 split its own unit tests (pure precondition logic) from its real-SUT
validation runs.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from trace_observer import TraceObserver  # noqa: E402
from state_fault_adapters import (  # noqa: E402
    find_f3_candidates, find_f3_candidates_legacy, find_f4_candidates, find_c1_candidates,
    find_c3_candidates, find_b2_candidates,
)


def ev(method, path, params=None, codes=None):
    d = {"lib": "REST", "method": method, "url": f"http://x/{path.lstrip('/')}", "parameters": params or {}}
    if codes is not None:
        d["expectedResponseCodes"] = codes
    return {"data": d}


# ---------------------------------------------------------------- F3
# NOTE: these fixtures set expectedResponseCodes explicitly (real production traces always carry
# this field -- confirmed directly against real pool JSON in Stage 4.28) because the Stage 4.28
# corrected find_f3_candidates success-gates every write, exactly like the already-corrected
# find_f4_candidates. Fixtures without this field exercise find_f3_candidates_legacy instead,
# which never gates on it (see the legacy-vs-corrected tests below).
def test_f3_positive_unfiltered_read():
    events = [
        ev("POST", "books", {"id": 1}, [201]),                       # 0 book B1
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),      # 1 loan u10,B1
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),  # 2 hold1 H100
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [201]),  # 3 hold2 H101
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),          # 4 return
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),                  # 5 delete hold1
        ev("GET", "holds", {}, [200]),                                # 6 unfiltered read
    ]
    cands = find_f3_candidates(TraceObserver(events))
    assert len(cands) >= 1, "expected at least one F3 candidate"
    assert any(c["read_idx"] == 6 and c["deleted_hold"] == "HOLD100" for c in cands)


def test_f3_positive_hold_created_before_loan():
    # Stage 4.28 fix: the mutant's own guard (library_sut_netbox_gitea.py:102-115) never requires
    # holds to be created AFTER the loan -- only that, at hold-delete time, the book has had a
    # successful return, has no active loan, and another hold survives. hold1 here is created
    # BEFORE the loan even exists; the legacy finder (ordering-restricted) must miss this entirely,
    # the corrected one must find it.
    events = [
        ev("POST", "books", {"id": 1}, [201]),                        # 0
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),  # 1 hold1, BEFORE loan
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),      # 2 loan
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [201]),  # 3 hold2, after loan
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),          # 4 return
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),                  # 5 delete hold1 (the target)
        ev("GET", "holds", {}, [200]),                                # 6 unfiltered read
    ]
    obs = TraceObserver(events)
    assert find_f3_candidates_legacy(obs) == [], "legacy finder is expected to MISS this (regression anchor)"
    cands = find_f3_candidates(obs)
    assert any(c["read_idx"] == 6 and c["deleted_hold"] == "HOLD100" for c in cands), \
        "corrected finder must find the candidate the legacy finder misses"


def test_f3_negative_only_one_hold():
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),
        ev("GET", "holds", {}, [200]),
    ]
    assert find_f3_candidates(TraceObserver(events)) == []


def test_f3_negative_delete_before_return():
    # hold deleted BEFORE the loan is returned -- not F3's precondition order
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [201]),
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),
        ev("GET", "holds", {}, [200]),
    ]
    assert find_f3_candidates(TraceObserver(events)) == []


def test_f3_negative_reloaned_before_cancellation():
    # book is reloaned (and that loan is still active) at the moment the hold is cancelled --
    # the mutant's own "not has_loan(book_id=book)" guard condition is false here.
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [201]),
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),           # return
        ev("POST", "loans", {"userId": 40, "bookId": 1}, [201]),       # reloaned by a new user
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),                   # cancel while re-loaned
        ev("GET", "holds", {}, [200]),
    ]
    assert find_f3_candidates(TraceObserver(events)) == []


def test_f3_negative_no_surviving_sibling():
    # HOLD100 is deleted FIRST (while HOLD101 is still alive -- a valid candidate in its own
    # right), then HOLD101 is deleted SECOND, by which time no sibling remains for IT. A read
    # filtered specifically to HOLD101 must never be proposed as an F3 candidate, since the
    # mutant's own "another hold on the same book exists" guard condition is false for HOLD101's
    # own cancellation.
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [201]),
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),                   # hold100 deleted first
        ev("DELETE", "holds/@{HOLD101}", {}, [200]),                   # hold101 deleted second -- no sibling left
        ev("GET", "holds", {"q": "@{HOLD101}"}, [200]),                # filtered specifically to HOLD101
    ]
    cands = find_f3_candidates(TraceObserver(events))
    assert not any(c["deleted_hold"] == "HOLD101" for c in cands)


def test_f3_negative_rejected_return_not_counted():
    # the "return" is a deliberately-rejected negative test (expected 400) -- must not establish
    # "book has had a successful return" (the fix made for C1/F2/F4's success-gating in
    # Stages 4.13/4.14, applied here).
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [201]),
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [400]),            # rejected, not a real return
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),
        ev("GET", "holds", {}, [200]),
    ]
    assert find_f3_candidates(TraceObserver(events)) == []


def test_f3_negative_rejected_hold_create_not_counted():
    # the "sibling" hold-create is a deliberately-rejected negative test (expected 400) -- must
    # not count as a surviving hold.
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [400]),  # rejected
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),
        ev("GET", "holds", {}, [200]),
    ]
    assert find_f3_candidates(TraceObserver(events)) == []


def test_f3_legacy_preserved_and_distinct():
    # Stage 4.28 regression anchor: the legacy function must still exist, still be callable, and
    # still exhibit its OLD (ordering-restricted) behavior -- distinct from the corrected one --
    # exactly mirroring the find_f4_candidates_legacy / find_c1_candidates_legacy pattern already
    # established in Stages 4.13/4.11.
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "holds", {"id": 100, "userId": 20, "bookId": 1}, [201]),  # BEFORE loan
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),
        ev("POST", "holds", {"id": 101, "userId": 30, "bookId": 1}, [201]),
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),
        ev("DELETE", "holds/@{HOLD100}", {}, [200]),
        ev("GET", "holds", {}, [200]),
    ]
    obs = TraceObserver(events)
    legacy_result = find_f3_candidates_legacy(obs)
    corrected_result = find_f3_candidates(obs)
    assert legacy_result != corrected_result
    assert legacy_result == []
    assert len(corrected_result) >= 1


# ---------------------------------------------------------------- F4
def test_f4_positive():
    # Stage 4.30: added expectedResponseCodes to each write (missing entirely in the original
    # fixture). Stage 4.13's corrected find_f4_candidates success-gates every write exactly like
    # the already-corrected find_f3_candidates now does -- real production traces always carry
    # this field (confirmed against real pool JSON). Same expected behavior as before (one
    # candidate, old_user=USER10/new_user=USER20): fixture-data-only fix, no behavior change.
    events = [
        ev("POST", "books", {"id": 1}, [201]),
        ev("POST", "loans", {"userId": 10, "bookId": 1}, [201]),  # u1 loans b
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}, [200]),      # u1 returns
        ev("POST", "loans", {"userId": 20, "bookId": 1}, [201]),  # u2 loans b
        ev("GET", "loans", {"userId": "@{USER10}", "bookId": "@{BOOK1}"}),  # stale filtered read
    ]
    cands = find_f4_candidates(TraceObserver(events))
    assert len(cands) == 1
    assert cands[0]["old_user"] == "USER10" and cands[0]["new_user"] == "USER20"


def test_f4_negative_no_reassignment_read():
    events = [
        ev("POST", "books", {"id": 1}),
        ev("POST", "loans", {"userId": 10, "bookId": 1}),
        ev("DELETE", "loans/@{USER10}/@{BOOK1}", {}),
        ev("POST", "loans", {"userId": 20, "bookId": 1}),
        ev("GET", "loans", {"userId": "@{USER20}"}),  # reads the NEW pair, not the old one
    ]
    assert find_f4_candidates(TraceObserver(events)) == []


# ---------------------------------------------------------------- C1
def test_c1_positive():
    events = [
        ev("POST", "loans", {"userId": 1, "bookId": 1}),
        ev("POST", "loans", {"userId": 2, "bookId": 2}),
        ev("GET", "loans", {"userId": "@{USER1}"}),  # filtered
        ev("GET", "loans", {}),                      # unfiltered afterward
    ]
    cands = find_c1_candidates(TraceObserver(events))
    # Stage 4.30: updated to the Stage 4.11 4-category candidate schema (trigger_idx/obs_idx/
    # category) -- the legacy "unfiltered_read" field no longer exists. Same expected behavior
    # as before (exactly one candidate, observation at event index 3): schema-only fix.
    assert len(cands) == 1 and cands[0]["obs_idx"] == 3 and cands[0]["category"] == "B"


def test_c1_negative_only_one_loan():
    events = [
        ev("POST", "loans", {"userId": 1, "bookId": 1}),
        ev("GET", "loans", {"userId": "@{USER1}"}),
        ev("GET", "loans", {}),
    ]
    assert find_c1_candidates(TraceObserver(events)) == []


# Stage 4.30: KNOWN FAILING, left unfixed deliberately. This test's premise (a second
# differently-filtered read after the trigger means "no unfiltered read exists, so no
# candidate") predates the Stage 4.11 promotion to the 4-category schema, under which a later
# filtered read is itself a legitimate category-A structural candidate (the detector, not the
# finder, later checks whether that read's response violates its own stated filter). Making
# this assertion pass would mean changing what behavior the test expects the finder to produce,
# not just updating stale fixture/field data -- out of scope for a fixture-only fix per Stage
# 4.30's instructions. Left failing and documented rather than forced to pass.
def test_c1_negative_no_unfiltered_after():
    events = [
        ev("POST", "loans", {"userId": 1, "bookId": 1}),
        ev("POST", "loans", {"userId": 2, "bookId": 2}),
        ev("GET", "loans", {"userId": "@{USER1}"}),
        ev("GET", "loans", {"userId": "@{USER2}"}),  # still filtered, never unfiltered
    ]
    assert find_c1_candidates(TraceObserver(events)) == []


# ---------------------------------------------------------------- C3
def test_c3_positive():
    events = [
        ev("POST", "books", {"id": 1}),              # first
        ev("POST", "books", {"id": 2}),               # second (survives)
        ev("DELETE", "books/@{BOOK1}", {}),            # delete first
        ev("POST", "books", {"id": 3}),                # third
        ev("GET", "books/@{BOOK3}", {"id": 3}),        # read third by id
    ]
    cands = find_c3_candidates(TraceObserver(events))
    assert len(cands) == 1
    assert cands[0]["deleted_book"] == "BOOK1" and cands[0]["third_book"] == "BOOK3"


def test_c3_negative_no_readback():
    events = [
        ev("POST", "books", {"id": 1}),
        ev("POST", "books", {"id": 2}),
        ev("DELETE", "books/@{BOOK1}", {}),
        ev("POST", "books", {"id": 3}),
    ]
    assert find_c3_candidates(TraceObserver(events)) == []


# ---------------------------------------------------------------- B2
def test_b2_positive():
    events = [
        ev("POST", "loans", {"userId": 1, "bookId": 1}),   # u1 loans b1
        ev("POST", "loans", {"userId": 2, "bookId": 2}),   # u2 loans b2
        ev("POST", "holds", {"id": 100, "userId": 1, "bookId": 2}),  # u1 holds b2
        ev("POST", "holds", {"id": 101, "userId": 2, "bookId": 1}),  # u2 holds b1 (cross complete)
        ev("DELETE", "books/@{BOOK2}", {}),                  # delete b2
        ev("GET", "loans", {"userId": "@{USER1}", "bookId": "@{BOOK1}"}),  # untouched pair read
    ]
    cands = find_b2_candidates(TraceObserver(events))
    assert len(cands) == 1
    assert cands[0]["u1"] == "USER1" and cands[0]["b1"] == "BOOK1"


def test_b2_negative_not_crossed():
    # same user holds both books -- not the crossed shape
    events = [
        ev("POST", "loans", {"userId": 1, "bookId": 1}),
        ev("POST", "loans", {"userId": 2, "bookId": 2}),
        ev("POST", "holds", {"id": 100, "userId": 1, "bookId": 2}),
        ev("DELETE", "books/@{BOOK2}", {}),
        ev("GET", "loans", {"userId": "@{USER1}", "bookId": "@{BOOK1}"}),
    ]
    assert find_b2_candidates(TraceObserver(events)) == []


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    sys.exit(1 if failures else 0)
