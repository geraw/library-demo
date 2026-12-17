"""Stage 1.1, section 5's explicit "test both JS and Python implementations, agreement between
them is not sufficient if both share the same mistake" requirement, operationalized as: run the
SAME independently-derived test fixtures through Phase 8's Python reachability_scan.py
(evaluate_trace) -- the source `advanced_feature_evaluator.js` was ported from -- and check each
result against the SAME independently-derived expected values already used for the JS suite
(test_js_features.js), not against the JS implementation's own output. This is real
cross-implementation verification, not an agreement check between two outputs.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IMPL_PATH = os.path.join(HERE, "..", "..", "phase_8_reachability_triage", "scripts", "reachability_scan.py")
spec = importlib.util.spec_from_file_location("reachability_scan", IMPL_PATH)
impl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(impl)
evaluate_trace = impl.evaluate_trace


def ev(method, path, params, codes):
    return {"data": {"lib": "REST", "method": method, "url": "http://host" + path,
                      "parameters": params, "expectedResponseCodes": codes}}


def user(uid, ok=True):
    return ev("POST", "/users", {"id": uid}, [201] if ok else [409])


def book(bid, ok=True):
    return ev("POST", "/books", {"id": bid}, [201] if ok else [409])


def loan(uid, bid, ok=True):
    return ev("POST", "/loans", {"userId": uid, "bookId": bid}, [201] if ok else [409])


def hold(uid, bid, hid, ok=True):
    return ev("POST", "/holds", {"userId": uid, "bookId": bid, "id": hid}, [201] if ok else [409])


def del_book(bid, ok):
    return ev("DELETE", "/books/x", {"id": bid}, [204] if ok else [409])


def del_hold(hid, ok=True):
    return ev("DELETE", "/holds/x", {"id": hid}, [204] if ok else [404])


def del_loan(uid, bid, ok=True):
    return ev("DELETE", "/loans/x", {"userId": uid, "bookId": bid}, [204] if ok else [404])


TESTS = []


def case(feature, name, trace, expected):
    TESTS.append((feature, name, trace, expected))


# Identical scenarios to test_js_features.js's Part C, re-derived independently from the same
# source predicates (dal.js / advanced_feature_evaluator.js header comments), run here against
# the SEPARATE Python implementation to check for shared vs. independent correctness.
case("DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD", "positive: both loan+hold block a book delete",
     [user(1), user(2), book(1), loan(1, 1), hold(2, 1, 101), del_book(1, False)], True)
case("DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD", "negative: only a loan blocks (no hold present)",
     [user(1), book(1), loan(1, 1), del_book(1, False)], False)
case("USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS", "positive: same user holds 2 distinct books",
     [user(1), book(1), book(2), hold(1, 1, 101), hold(1, 2, 102)], True)
case("USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS", "negative: single hold only",
     [user(1), book(1), hold(1, 1, 101)], False)
case("HOLD_CREATED_WHILE_BOOK_ON_LOAN", "positive: different user holds an already-loaned book",
     [user(1), user(2), book(1), loan(1, 1), hold(2, 1, 101)], True)
case("HOLD_CREATED_WHILE_BOOK_ON_LOAN", "negative: same user holds their own loaned book",
     [user(1), book(1), loan(1, 1), hold(1, 1, 101)], False)
case("HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED", "positive: hold while free, different user later loans it",
     [user(1), user(2), book(1), hold(1, 1, 101), loan(2, 1)], True)
case("HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED", "negative: reverse order (loan before hold) does not trigger this sibling",
     [user(1), user(2), book(1), loan(1, 1), hold(2, 1, 101)], False)

full_strict_seq = [
    user(1), user(2), book(1),
    loan(1, 1), hold(2, 1, 101),
    del_book(1, False),
    del_hold(101),
    del_book(1, False),
    del_loan(1, 1),
    del_book(1, True),
]
case("ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT",
     "positive: full blocked->single->free sequence with witnessed intervening rejection", full_strict_seq, True)

loose_only_seq = [
    user(1), user(2), book(1),
    loan(1, 1), hold(2, 1, 101),
    del_book(1, False),
    del_hold(101),
    del_loan(1, 1),       # both removed WITHOUT an intervening single-blocked rejection
    del_book(1, True),
]
case("ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT",
     "negative: loose-only sequence (no witnessed intervening rejection) is NOT strict", loose_only_seq, False)
case("ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_LOOSE",
     "positive: that same loose-only sequence IS loose-true", loose_only_seq, True)


def run():
    results = []
    for feature, name, trace, expected in TESTS:
        hit, _evidence = evaluate_trace(trace)
        actual = hit[feature]
        results.append((feature, name, expected, actual, actual == expected))
    return results


if __name__ == "__main__":
    results = run()
    total = len(results)
    passed = sum(1 for r in results if r[4])
    failed = total - passed
    print(f"TOTAL={total} PASSED={passed} FAILED={failed}")
    for feature, name, expected, actual, ok in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {feature}: {name} (expected={expected}, actual={actual})")
    sys.exit(0 if failed == 0 else 1)
