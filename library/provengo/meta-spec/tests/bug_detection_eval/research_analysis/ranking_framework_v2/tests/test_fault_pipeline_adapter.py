"""Unit tests for find_precondition_pairs -- pure logic, no SUT/replay involved. Run with:
  python test_fault_pipeline_adapter.py

Uses plain-integer parameters.{userId,bookId} values, matching the REAL encoding confirmed by
inspecting real_fault_detection_sprint/data/fresh_pool.json directly (data.parameters carries
plain model-local integers for CTD classification; "@{TYPE<n>}" RTV placeholders appear only in
data.body, never in data.parameters). An earlier draft of this test file and of
fault_pipeline_adapter.py itself assumed placeholder-formatted parameters and silently found zero
precondition pairs in every real pool checked -- caught before any live SUT replay by comparing
against real trace JSON, not by assumption.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fault_pipeline_adapter import find_precondition_pairs, FAULT_SPECS, NONEXISTENT_ID_THRESHOLD  # noqa: E402


def _rest_event(method, path, params, codes=None):
    d = {"lib": "REST", "method": method, "url": f"http://x{path}", "parameters": params}
    if codes is not None:
        d["expectedResponseCodes"] = codes
    return {"data": d}


def test_f5_pair_found_different_users_same_book():
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[201]),
    ]
    pairs = find_precondition_pairs(events, FAULT_SPECS["F5"])
    assert pairs == [(0, 1)], pairs


def test_f5_no_pair_same_user():
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 2}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_f5_no_pair_different_book():
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 2}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_f5_ignores_non_hold_posts():
    events = [
        _rest_event("POST", "/loans", {"userId": 1, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_f5_three_holds_same_book_yields_all_pairs():
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 3, "bookId": 1}, codes=[201]),
    ]
    pairs = find_precondition_pairs(events, FAULT_SPECS["F5"])
    assert set(pairs) == {(0, 1), (0, 2), (1, 2)}, pairs


def test_f5_no_pair_when_second_hold_is_a_rejected_negative_test():
    # Stage 4.41 regression: find_precondition_pairs_legacy's hold-hold shape matched this (no
    # success-gating at all), but neither hold ever really existed in the mutant's own `existing`
    # table -- a rejected negative test (e.g. "...is rejected because the reader no longer
    # exists") references the same user/book keys without ever creating a real hold. Confirmed as
    # the dominant real-world cause (27 of a 47-pair audited sample from the overnight_research_
    # campaign pools) of the Finder's historical over-generation for F5.
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[400]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_f5_no_pair_when_first_hold_is_a_rejected_negative_test():
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[400]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_f5_no_pair_when_first_hold_deleted_before_second_fires():
    # Stage 4.41 regression: the real mutant's `prior` search only considers holds still present
    # in `existing` (the LIVE holds table) at the instant the second hold-create fires. If the
    # first hold was genuinely deleted first, there is nothing left for `prior` to match.
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),              # i
        _rest_event("DELETE", "/holds/1/1", {"userId": 1, "bookId": 1}, codes=[200]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[201]),              # j
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_f5_pair_found_when_first_hold_deleted_after_second_fires():
    # The first hold's eventual deletion is irrelevant if it happens AFTER the second hold --
    # the mutant's `existing` check already fired by then.
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),              # i
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[201]),              # j
        _rest_event("DELETE", "/holds/1/1", {"userId": 1, "bookId": 1}, codes=[200]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == [(0, 1)]


def test_f2_pair_found_when_both_books_already_loaned_by_others():
    events = [
        _rest_event("POST", "/loans", {"userId": 9, "bookId": 1}),   # book 1 loaned by user 9
        _rest_event("POST", "/loans", {"userId": 8, "bookId": 2}),   # book 2 loaned by user 8
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 2}),
    ]
    pairs = find_precondition_pairs(events, FAULT_SPECS["F2"])
    assert pairs == [(2, 3)], pairs


def test_f2_no_pair_when_loans_missing_full_precondition_not_just_hold_shape():
    # Same hold-hold shape as F5's test, but check_F2's actual precondition (both books already
    # loaned by someone else) is NOT satisfied -- must NOT be reported as applicable.
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 2}),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F2"]) == []


def test_f2_no_pair_when_book_loaned_by_the_same_holding_user():
    # The loan must be by an OTHER user, not the holder themselves.
    events = [
        _rest_event("POST", "/loans", {"userId": 1, "bookId": 1}),  # holder loaned it themselves
        _rest_event("POST", "/loans", {"userId": 8, "bookId": 2}),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 2}),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F2"]) == []


def test_f2_no_pair_same_book():
    events = [
        _rest_event("POST", "/loans", {"userId": 9, "bookId": 1}),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F2"]) == []


def test_handles_missing_or_malformed_params_without_crashing():
    events = [
        _rest_event("POST", "/holds", {"userId": 1}, codes=[201]),  # missing bookId
        _rest_event("POST", "/holds", {"userId": "not-a-number", "bookId": 1}, codes=[201]),  # malformed userId
        _rest_event("POST", "/holds", {"userId": 2, "bookId": 1}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_nonexistent_marker_ids_excluded_from_pairing():
    # VALID_NONEXISTENT-range ids (>= threshold) are deliberately-nonexistent refs, never a real
    # precondition actor -- confirmed against ensemble-code.js's CTD_NONEXISTENT_ID_THRESHOLD.
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": NONEXISTENT_ID_THRESHOLD + 2}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": NONEXISTENT_ID_THRESHOLD + 2}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == []


def test_real_valid_ids_below_threshold_pair_normally():
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": NONEXISTENT_ID_THRESHOLD - 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 2, "bookId": NONEXISTENT_ID_THRESHOLD - 1}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F5"]) == [(0, 1)]


def test_f2_no_pair_when_first_books_loan_ends_before_second_hold():
    # Stage 4.38 regression: actor_i's (first hold's book) loan-active check must use the SECOND
    # hold's index (j), matching the real mutant's has_loan() call, which fires at the instant the
    # second hold is processed -- not the first hold's own creation instant (i). Book 1 is loaned
    # when hold i is created, but that loan ends before hold j fires, so the real mutant's guard
    # never sees book 1 as loaned and the fault cannot manifest -- this must NOT be a candidate.
    events = [
        _rest_event("POST", "/loans", {"userId": 9, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),   # i
        _rest_event("DELETE", "/loans/9/1", {"userId": 9, "bookId": 1}, codes=[200]),
        _rest_event("POST", "/loans", {"userId": 8, "bookId": 2}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 2}, codes=[201]),   # j
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F2"]) == []


def test_f2_pair_found_when_first_books_loan_starts_after_first_hold():
    # Mirror image of the above: book 1 is NOT yet loaned when hold i is created, but becomes
    # loaned before hold j fires and stays loaned through j -- the real mutant's has_loan() call
    # (evaluated at j) DOES see book 1 as loaned, so this is a genuine candidate even though it
    # wasn't loaned at i. A before_idx=i check would wrongly miss this.
    events = [
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),   # i
        _rest_event("POST", "/loans", {"userId": 9, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/loans", {"userId": 8, "bookId": 2}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 2}, codes=[201]),   # j
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F2"]) == [(0, 3)]


def test_f2_pair_found_when_both_books_already_loaned_by_others_with_codes():
    # Same scenario as test_f2_pair_found_when_both_books_already_loaned_by_others, with
    # expectedResponseCodes actually set so the success-gating checks fire as intended.
    events = [
        _rest_event("POST", "/loans", {"userId": 9, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/loans", {"userId": 8, "bookId": 2}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 1}, codes=[201]),
        _rest_event("POST", "/holds", {"userId": 1, "bookId": 2}, codes=[201]),
    ]
    assert find_precondition_pairs(events, FAULT_SPECS["F2"]) == [(2, 3)]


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
