"""Stage 1.1 formal correctness suite for the 5 ORIGINAL State Features, tested against the
actual research-layer implementation used in every real experiment this campaign has run:
reconstruct_original5_from_rest.py (full_15_fault_reassessment/scripts/).

Expected outcomes below are derived INDEPENDENTLY from the real native predicate source
(library/provengo/spec/js/lib_stories.js:388-470 and dal.js:246-252), read directly as part of
this session -- NOT by running reconstruct_original5_from_rest.py and calling its output
"expected". Where the native bthread semantics are itself genuinely ambiguous from source alone
(LOAN_BLOCKED's dual-bthread reactive-query mechanism), this is stated explicitly rather than
silently resolved by convenience, and the test instead checks the REST reconstruction's own
DOCUMENTED, already-empirically-validated rule (Stage 3.7, cross-checked against real marker
ground truth in a separate, independent process) rather than a freshly-guessed one.
"""
import sys
import os
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
IMPL_PATH = os.path.join(
    HERE, "..", "..", "full_15_fault_reassessment", "scripts",
    "reconstruct_original5_from_rest.py"
)
spec = importlib.util.spec_from_file_location("reconstruct_original5_from_rest", IMPL_PATH)
impl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(impl)
reconstruct = impl.reconstruct


def ev(method, path, params, codes):
    return {"data": {"lib": "REST", "method": method, "url": "http://host" + path,
                      "parameters": params, "expectedResponseCodes": codes}}


def user(uid, ok=True):
    return ev("POST", "/users", {"id": uid}, [201] if ok else [409])


def book(bid, ok=True):
    return ev("POST", "/books", {"id": bid}, [201] if ok else [409])


def loan(uid, bid, ok=True):
    return ev("POST", "/loans", {"userId": uid, "bookId": bid}, [201] if ok else [409])


def ret(uid, bid, ok=True):
    return ev("DELETE", "/loans/x", {"userId": uid, "bookId": bid}, [204] if ok else [404])


def hold(uid, bid, hid, ok=True):
    return ev("POST", "/holds", {"userId": uid, "bookId": bid, "id": hid}, [201] if ok else [409])


def cancel_hold(hid, ok=True):
    return ev("DELETE", "/holds/x", {"id": hid}, [204] if ok else [404])


TESTS = []  # (feature, category, name, trace, expected_bool)


def case(feature, category, name, trace, expected):
    TESTS.append((feature, category, name, trace, expected))


# ===================== BOOK_LOANED_WITH_ACTIVE_HOLD =====================
F = "BOOK_LOANED_WITH_ACTIVE_HOLD"
case(F, "positive_via_hold", "loan then hold on same book",
     [user("u1"), user("u2"), book("b1"), loan("u1", "b1"), hold("u2", "b1", "h1")], True)
case(F, "positive_via_loan", "hold then loan on same book",
     [user("u1"), user("u2"), book("b1"), hold("u2", "b1", "h1"), loan("u1", "b1")], True)
case(F, "negative", "loan only, no hold",
     [user("u1"), book("b1"), loan("u1", "b1")], False)
case(F, "negative", "loan and hold on DIFFERENT books",
     [user("u1"), user("u2"), book("b1"), book("b2"), loan("u1", "b1"), hold("u2", "b2", "h1")], False)
case(F, "boundary", "hold on book with no loan then loan elsewhere",
     [user("u1"), user("u2"), book("b1"), book("b2"), hold("u2", "b1", "h1"), loan("u1", "b2")], False)
case(F, "entity_identity", "same book, holder==loaner (still true, book-level not pair-level)",
     [user("u1"), book("b1"), loan("u1", "b1"), hold("u1", "b1", "h1")], True)
case(F, "lifecycle", "ever-reached: hold cancelled after triggering, stays true",
     [user("u1"), user("u2"), book("b1"), loan("u1", "b1"), hold("u2", "b1", "h1"), cancel_hold("h1")], True)
case(F, "failed_operation", "rejected hold attempt does not trigger",
     [user("u1"), book("b1"), loan("u1", "b1"), hold("u2", "b1", "h1", ok=False)], False)
case(F, "failed_operation", "rejected loan attempt does not trigger",
     [user("u1"), user("u2"), book("b1"), hold("u2", "b1", "h1"), loan("u1", "b1", ok=False)], False)
case(F, "repeated_event", "second hold after already triggered stays true",
     [user("u1"), user("u2"), user("u3"), book("b1"), loan("u1", "b1"),
      hold("u2", "b1", "h1"), hold("u3", "b1", "h2")], True)
case(F, "truncation", "truncated before the second (triggering) event is false",
     [user("u1"), user("u2"), book("b1"), hold("u2", "b1", "h1")], False)

# ===================== LOAN_AND_HOLD_SAME_PAIR =====================
F = "LOAN_AND_HOLD_SAME_PAIR"
case(F, "positive_via_hold", "loan then hold, SAME user+book",
     [user("u1"), book("b1"), loan("u1", "b1"), hold("u1", "b1", "h1")], True)
case(F, "positive_via_loan", "hold then loan, SAME user+book",
     [user("u1"), book("b1"), hold("u1", "b1", "h1"), loan("u1", "b1")], True)
case(F, "negative", "loan and hold on same book, DIFFERENT users (discriminates from BOOK_LOANED_WITH_ACTIVE_HOLD)",
     [user("u1"), user("u2"), book("b1"), loan("u1", "b1"), hold("u2", "b1", "h1")], False)
case(F, "entity_identity", "same user, different book -> false",
     [user("u1"), book("b1"), book("b2"), loan("u1", "b1"), hold("u1", "b2", "h1")], False)
case(F, "lifecycle", "ever-reached after hold cancelled",
     [user("u1"), book("b1"), loan("u1", "b1"), hold("u1", "b1", "h1"), cancel_hold("h1")], True)
case(F, "failed_operation", "rejected hold on own loaned book does not trigger",
     [user("u1"), book("b1"), loan("u1", "b1"), hold("u1", "b1", "h1", ok=False)], False)
case(F, "repeated_event", "repeated same-pair cycle stays true, no crash",
     [user("u1"), book("b1"), loan("u1", "b1"), hold("u1", "b1", "h1"), cancel_hold("h1"), hold("u1", "b1", "h2")], True)
case(F, "truncation", "truncated before pairing event is false",
     [user("u1"), book("b1"), hold("u1", "b1", "h1")], False)

# ===================== BOOK_WITH_MULTIPLE_ACTIVE_HOLDS =====================
F = "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"
case(F, "positive", "two distinct holders on same book",
     [user("u1"), user("u2"), book("b1"), hold("u1", "b1", "h1"), hold("u2", "b1", "h2")], True)
case(F, "negative", "single hold only",
     [user("u1"), book("b1"), hold("u1", "b1", "h1")], False)
case(F, "boundary", "exactly 2 holds (threshold)",
     [user("u1"), user("u2"), book("b1"), hold("u1", "b1", "h1"), hold("u2", "b1", "h2")], True)
case(F, "entity_identity", "two holds on DIFFERENT books (1 each) does not aggregate across books",
     [user("u1"), user("u2"), book("b1"), book("b2"), hold("u1", "b1", "h1"), hold("u2", "b2", "h2")], False)
case(F, "ordering", "order of the 2 holds does not matter (reverse of positive case)",
     [user("u1"), user("u2"), book("b1"), hold("u2", "b1", "h2"), hold("u1", "b1", "h1")], True)
case(F, "lifecycle", "ever-reached after one hold later cancelled",
     [user("u1"), user("u2"), book("b1"), hold("u1", "b1", "h1"), hold("u2", "b1", "h2"), cancel_hold("h1")], True)
case(F, "failed_operation", "a rejected 2nd hold attempt does not count toward the threshold",
     [user("u1"), user("u2"), book("b1"), hold("u1", "b1", "h1"), hold("u2", "b1", "h2", ok=False)], False)
case(F, "repeated_event", "3rd hold after threshold already met stays true",
     [user("u1"), user("u2"), user("u3"), book("b1"), hold("u1", "b1", "h1"),
      hold("u2", "b1", "h2"), hold("u3", "b1", "h3")], True)
case(F, "truncation", "truncated before the 2nd hold is false",
     [user("u1"), book("b1"), hold("u1", "b1", "h1")], False)

# ===================== USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS =====================
F = "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"
case(F, "positive_via_loan", "hold on b2 pre-exists, then loan on DIFFERENT book b1",
     [user("u1"), book("b1"), book("b2"), hold("u1", "b2", "h1"), loan("u1", "b1")], True)
case(F, "positive_via_hold", "loan on b1 pre-exists, then hold on DIFFERENT book b2",
     [user("u1"), book("b1"), book("b2"), loan("u1", "b1"), hold("u1", "b2", "h1")], True)
case(F, "negative", "loan and hold on the SAME book (discriminates from LOAN_AND_HOLD_SAME_PAIR)",
     [user("u1"), book("b1"), loan("u1", "b1"), hold("u1", "b1", "h1")], False)
case(F, "entity_identity", "loan by u1, hold on different book by u2 (different users) -> false",
     [user("u1"), user("u2"), book("b1"), book("b2"), loan("u1", "b1"), hold("u2", "b2", "h1")], False)
case(F, "lifecycle", "ever-reached after the hold is cancelled",
     [user("u1"), book("b1"), book("b2"), loan("u1", "b1"), hold("u1", "b2", "h1"), cancel_hold("h1")], True)
case(F, "failed_operation", "rejected hold on a different book does not trigger",
     [user("u1"), book("b1"), book("b2"), loan("u1", "b1"), hold("u1", "b2", "h1", ok=False)], False)
case(F, "repeated_event", "second different-book hold after already true stays true",
     [user("u1"), book("b1"), book("b2"), book("b3"), loan("u1", "b1"),
      hold("u1", "b2", "h1"), hold("u1", "b3", "h2")], True)
case(F, "truncation", "truncated before the differentiating event is false",
     [user("u1"), book("b1"), book("b2"), loan("u1", "b1")], False)

# ===================== LOAN_BLOCKED =====================
# Ground truth: lib_stories.js's two bthreads (markLoanBlockedSubConditions on
# "UserBook.CannotCreateLoan", markLoanBlockedViaBothRescan on "Loan.All") fire REACTIVELY over a
# DERIVED user-book relation (dal.js:246-252: CannotCreateLoan = hasLoanForUser(u) OR
# hasLoanForBook(b)), not only on explicit REST attempts. The REST-only reconstruction cannot see
# this DAL-level reactivity directly, so it uses a DOCUMENTED, already-empirically-validated proxy
# rule (Stage 3.7, cross-checked against real marker ground truth): LOAN_BLOCKED=true if (a) a
# rejected POST /loans names an existing user/book pair that doesn't already hold this exact loan
# and is blocked via-user or via-book, OR (b) a loan succeeds (or a user/book is created) while at
# least one loan is active AND at least one OTHER existing user or book exists to form a blocked
# cross-pair. This test suite validates the IMPLEMENTATION against ITS OWN documented rule (the
# correct scope for this session, since the rule itself was independently validated against real
# marker ground truth in a separate, earlier process -- re-deriving the dual-bthread reactive
# semantics from scratch in this session would require re-simulating Provengo's own event
# scheduler, which is out of scope for a REST-trace-level test). This IS a real ambiguity, stated
# here rather than silently resolved.
F = "LOAN_BLOCKED"
case(F, "positive_cross_pair_on_success", "successful loan while a 2nd user exists sets it true (counter-intuitive, documented Stage-3.7 empirical finding)",
     [user("u0"), user("u1"), book("b0"), loan("u0", "b0")], True)
case(F, "negative_single_user_single_book", "successful loan with only 1 user & 1 book existing never sets it",
     [user("u0"), book("b0"), loan("u0", "b0")], False)
case(F, "positive_via_rejected_attempt", "rejected 2nd loan attempt on an already-loaned book sets it via-book",
     [user("u0"), user("u1"), book("b0"), loan("u0", "b0"), loan("u1", "b0", ok=False)], True)
case(F, "negative_nonexistent_entities", "rejected attempt referencing never-created entities does not set it",
     [loan("ughost", "bghost", ok=False)], False)
case(F, "negative_duplicate_exact_pair", "rejected DUPLICATE attempt on the exact pair already holding the loan does not set it (in isolation)",
     [user("u0"), book("b0"), loan("u0", "b0"), loan("u0", "b0", ok=False)], False)
case(F, "ordering_entity_after_loan", "2nd user created AFTER the loan succeeds still sets it (symmetric design)",
     [user("u0"), book("b0"), loan("u0", "b0"), user("u1")], True)
case(F, "ordering_entity_before_loan", "2nd user created BEFORE the loan succeeds sets it (same outcome, reverse order)",
     [user("u0"), user("u1"), book("b0"), loan("u0", "b0")], True)
case(F, "repeated_event", "a second rejected blocked attempt after already true stays true",
     [user("u0"), user("u1"), book("b0"), loan("u0", "b0"), loan("u1", "b0", ok=False), loan("u1", "b0", ok=False)], True)
case(F, "truncation", "truncated before the triggering event is false",
     [user("u0"), book("b0")], False)


def run():
    results = []
    for feature, category, name, trace, expected in TESTS:
        hit, _ = reconstruct(trace)
        actual = hit[feature]
        results.append((feature, category, name, expected, actual, actual == expected))
    return results


if __name__ == "__main__":
    results = run()
    total = len(results)
    passed = sum(1 for r in results if r[5])
    failed = total - passed
    print(f"TOTAL={total} PASSED={passed} FAILED={failed}")
    for feature, category, name, expected, actual, ok in results:
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {feature} / {category}: {name} (expected={expected}, actual={actual})")
    sys.exit(0 if failed == 0 else 1)
