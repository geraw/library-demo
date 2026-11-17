import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ranking_eval"))

from phase14b_verifier import (
    Phase14bState, replay_trace, SUSPICIOUS_FEATURES, BASIC_FEATURES, ALL_FEATURES,
    NUMBER_OF_BOOKS,
)
import common_selection as cs


def mk_state(users=(), books=(), loans=(), holds=()):
    """holds: list of (holdId, userId, bookId)."""
    st = Phase14bState()
    st.users = set(users)
    st.books = set(books)
    st.active_loans = set(loans)
    st.active_holds = {h[0]: (h[1], h[2]) for h in holds}
    return st


# ---------------------------------------------------------------------------
# Section 10 / 17.1-17.2: positive, negative, boundary, unrelated-entity cases
# for each of the 13 new/retained-and-reverified suspicious predicates.
# ---------------------------------------------------------------------------
class TestSuspiciousPredicates(unittest.TestCase):

    def test_user_two_books_via_holds_only_positive(self):
        st = mk_state(users={1}, books={1, 2}, holds=[(10, 1, 1), (11, 1, 2)])
        self.assertTrue(st.user_two_books_via_holds_only())

    def test_user_two_books_via_holds_only_negative_single_hold(self):
        st = mk_state(users={1}, books={1}, holds=[(10, 1, 1)])
        self.assertFalse(st.user_two_books_via_holds_only())

    def test_user_two_books_via_holds_only_negative_same_book_twice(self):
        # Boundary: two holds on the SAME book must not count (not "two distinct books").
        st = mk_state(users={1}, books={1}, holds=[(10, 1, 1), (11, 1, 1)])
        self.assertFalse(st.user_two_books_via_holds_only())

    def test_user_two_books_via_holds_only_unrelated_user(self):
        # Holds belong to two DIFFERENT users, each on a different book - must not count.
        st = mk_state(users={1, 2}, books={1, 2}, holds=[(10, 1, 1), (11, 2, 2)])
        self.assertFalse(st.user_two_books_via_holds_only())

    def test_user_loan_plus_hold_different_books_positive(self):
        st = mk_state(users={1}, books={1, 2}, loans={(1, 1)}, holds=[(10, 1, 2)])
        self.assertTrue(st.user_loan_plus_hold_different_books())

    def test_user_loan_plus_hold_different_books_negative_same_book(self):
        st = mk_state(users={1}, books={1}, loans={(1, 1)}, holds=[(10, 1, 1)])
        self.assertFalse(st.user_loan_plus_hold_different_books())

    def test_user_loan_plus_hold_different_books_unrelated_user(self):
        st = mk_state(users={1, 2}, books={1, 2}, loans={(1, 1)}, holds=[(10, 2, 2)])
        self.assertFalse(st.user_loan_plus_hold_different_books())

    def test_split_features_not_mutually_exclusive(self):
        """Documented counterexample (canonical_feature_specs.json dependency_matrix): one loan
        + two holds on two further distinct books makes BOTH split features true at once."""
        st = mk_state(users={1}, books={1, 2, 3}, loans={(1, 1)}, holds=[(10, 1, 2), (11, 1, 3)])
        self.assertTrue(st.user_two_books_via_holds_only())
        self.assertTrue(st.user_loan_plus_hold_different_books())

    def test_split_features_or_equivalent_to_original_two_relation_case(self):
        """OR-equivalence check against the original USER_WITH_TWO_BOOKS logic for the simple
        2-relation cases (hold+hold and loan+hold)."""
        hold_hold = mk_state(users={1}, books={1, 2}, holds=[(10, 1, 1), (11, 1, 2)])
        loan_hold = mk_state(users={1}, books={1, 2}, loans={(1, 1)}, holds=[(10, 1, 2)])
        self.assertTrue(hold_hold.user_two_books_via_holds_only() or hold_hold.user_loan_plus_hold_different_books())
        self.assertTrue(loan_hold.user_two_books_via_holds_only() or loan_hold.user_loan_plus_hold_different_books())

    def test_book_delete_blocked_by_hold_only_positive(self):
        st = mk_state(books={1}, holds=[(10, 1, 1)])
        self.assertTrue(st.book_delete_blocked_by_hold_only())

    def test_book_delete_blocked_by_hold_only_negative_also_loaned(self):
        st = mk_state(books={1}, loans={(1, 1)}, holds=[(10, 1, 1)])
        self.assertFalse(st.book_delete_blocked_by_hold_only())

    def test_book_delete_blocked_by_hold_only_unrelated_book(self):
        # A hold on book 2 must not make book 1 count.
        st = mk_state(books={1, 2}, holds=[(10, 1, 2)])
        self.assertFalse(st.book_has_hold(1))

    def test_book_delete_blocked_by_loan_only_positive(self):
        st = mk_state(books={1}, loans={(1, 1)})
        self.assertTrue(st.book_delete_blocked_by_loan_only())

    def test_book_delete_blocked_by_loan_only_negative_also_held(self):
        st = mk_state(books={1}, loans={(1, 1)}, holds=[(10, 1, 1)])
        self.assertFalse(st.book_delete_blocked_by_loan_only())

    def test_book_deletion_states_mutually_exclusive_per_book(self):
        """Section 5: for a single book, exactly one of {hold-only, loan-only, both, neither} can
        be true - never two simultaneously."""
        for loans, holds in [
            (set(), []), ({(1, 1)}, []), (set(), [(10, 1, 1)]), ({(1, 1)}, [(10, 1, 1)]),
        ]:
            st = mk_state(books={1}, loans=loans, holds=holds)
            hold_only = st.book_delete_blocked_by_hold_only()
            loan_only = st.book_delete_blocked_by_loan_only()
            both_book = st.book_has_loan(1) and st.book_has_hold(1)
            flags = [hold_only, loan_only, both_book]
            self.assertLessEqual(sum(1 for f in flags if f), 1,
                                  f"more than one category true for loans={loans} holds={holds}")

    def test_user_delete_blocked_by_hold_only_positive(self):
        st = mk_state(users={1}, holds=[(10, 1, 1)])
        self.assertTrue(st.user_delete_blocked_by_hold_only())

    def test_user_delete_blocked_by_hold_only_unrelated_user(self):
        st = mk_state(users={1, 2}, holds=[(10, 2, 1)])
        self.assertFalse(st.user_has_hold(1))

    def test_user_delete_blocked_by_loan_only_positive(self):
        st = mk_state(users={1}, loans={(1, 1)})
        self.assertTrue(st.user_delete_blocked_by_loan_only())

    def test_user_delete_blocked_by_loan_only_negative_also_held(self):
        st = mk_state(users={1}, loans={(1, 1)}, holds=[(10, 1, 2)])
        self.assertFalse(st.user_delete_blocked_by_loan_only())

    def test_loan_and_hold_same_pair_positive(self):
        st = mk_state(users={1}, books={1}, loans={(1, 1)}, holds=[(10, 1, 1)])
        self.assertTrue(st.loan_and_hold_same_pair())

    def test_loan_and_hold_same_pair_negative_different_book(self):
        st = mk_state(users={1}, books={1, 2}, loans={(1, 1)}, holds=[(10, 1, 2)])
        self.assertFalse(st.loan_and_hold_same_pair())

    def test_all_books_on_loan_positive(self):
        st = mk_state(users={1, 2, 3, 4}, books={1, 2, 3, 4},
                      loans={(1, 1), (2, 2), (3, 3), (4, 4)})
        self.assertTrue(st.all_books_on_loan())

    def test_all_books_on_loan_negative_one_book_free(self):
        st = mk_state(users={1, 2, 3}, books={1, 2, 3, 4}, loans={(1, 1), (2, 2), (3, 3)})
        self.assertFalse(st.all_books_on_loan())

    def test_all_books_on_loan_boundary_degenerate_after_deletion_excluded(self):
        """A book was deleted, shrinking the population below NUMBER_OF_BOOKS; even if every
        REMAINING book is loaned, this must NOT count as genuine full-catalog saturation."""
        st = mk_state(users={1, 2, 3}, books={1, 2, 3}, loans={(1, 1), (2, 2), (3, 3)})
        st.books_ever_deleted = True
        self.assertEqual(len(st.books), NUMBER_OF_BOOKS - 1)
        self.assertFalse(st.all_books_on_loan())


# ---------------------------------------------------------------------------
# Section 11: logical dependencies.
# ---------------------------------------------------------------------------
class TestDependencies(unittest.TestCase):

    def test_hold_without_loan_implies_book_delete_blocked_by_hold_only(self):
        st = mk_state(users={1}, books={1}, holds=[(10, 1, 1)])
        self.assertTrue(st.hold_without_loan())
        self.assertTrue(st.book_delete_blocked_by_hold_only())

    def test_converse_does_not_hold(self):
        """BOOK_DELETE_BLOCKED_BY_HOLD_ONLY true, HOLD_WITHOUT_LOAN false: the hold's user has a
        loan on a DIFFERENT book, so the book itself has no loan but the hold's own user-side
        condition fails HOLD_WITHOUT_LOAN's per-hold check."""
        st = mk_state(users={1}, books={1, 2}, loans={(1, 2)}, holds=[(10, 1, 1)])
        self.assertTrue(st.book_delete_blocked_by_hold_only())
        self.assertFalse(st.hold_without_loan())

    def test_book_delete_blocked_both_equivalent_to_book_loaned_with_active_hold(self):
        for loans, holds, expect in [
            ({(1, 1)}, [(10, 2, 1)], True),
            ({(1, 1)}, [], False),
            (set(), [(10, 2, 1)], False),
        ]:
            st = mk_state(users={1, 2}, books={1}, loans=loans, holds=holds)
            book_both = st.book_has_loan(1) and st.book_has_hold(1)
            self.assertEqual(book_both, st.book_loaned_with_active_hold())
            self.assertEqual(book_both, expect)

    def test_user_delete_blocked_both_equivalent_to_or_of_two_features(self):
        same_pair = mk_state(users={1}, books={1}, loans={(1, 1)}, holds=[(10, 1, 1)])
        diff_book = mk_state(users={1}, books={1, 2}, loans={(1, 1)}, holds=[(10, 1, 2)])
        neither = mk_state(users={1}, books={1}, loans={(1, 1)})
        for st, expect in [(same_pair, True), (diff_book, True), (neither, False)]:
            user_both = st.user_has_loan(1) and st.user_has_hold(1)
            or_value = st.loan_and_hold_same_pair() or st.user_loan_plus_hold_different_books()
            self.assertEqual(user_both, or_value)
            self.assertEqual(user_both, expect)


# ---------------------------------------------------------------------------
# Section 17.8-17.9: trace-level distinct coverage, duplicate-marker handling,
# observation-only replay semantics.
# ---------------------------------------------------------------------------
class TestReplaySemantics(unittest.TestCase):

    def _rest_event(self, method, url, params):
        return {"data": {"lib": "REST", "method": method, "url": url, "parameters": params}}

    def _marker_event(self, name):
        return {"data": {"lib": "Ctrl", "verb": "marker", "value": name, "eventPriority": 1010}}

    def test_ever_true_semantics_survives_later_becoming_false(self):
        """A feature observed true at some point in the trace must stay True in the returned
        dict even if a later event would make the live predicate false again - matches the
        Set-based 'did this ever happen' scoring convention used throughout this project."""
        events = [
            self._rest_event("POST", "http://x/users", {"id": 1, "description": "Create: User 1"}),
            self._rest_event("POST", "http://x/books", {"id": 1, "description": "Create: Book 1"}),
            self._rest_event("POST", "http://x/loans", {"userId": 1, "bookId": 1, "description": "Create: Loan 1"}),
            self._rest_event("DELETE", "http://x/loans/1/1", {"userId": 1, "bookId": 1, "description": "Delete: Loan 1"}),
        ]
        observed, _ = replay_trace(events)
        self.assertTrue(observed["LOAN_CREATABLE"])  # was true before the loan existed

    def test_duplicate_marker_events_do_not_inflate_boolean(self):
        events = [self._marker_event("LOAN_AND_HOLD_SAME_PAIR")] * 5
        _, marker_fired = replay_trace(events)
        self.assertTrue(marker_fired["LOAN_AND_HOLD_SAME_PAIR"])
        # The dict value is a plain bool, not a count - repeated firings cannot be distinguished
        # from a single firing, by design (matches Set-based coverage scoring).
        self.assertIs(marker_fired["LOAN_AND_HOLD_SAME_PAIR"], True)

    def test_unknown_marker_name_ignored(self):
        events = [self._marker_event("NOT_A_REAL_FEATURE")]
        _, marker_fired = replay_trace(events)
        self.assertNotIn("NOT_A_REAL_FEATURE", marker_fired)


# ---------------------------------------------------------------------------
# Section 13/17.11: common selection rule - symmetric, deterministic, feature-set-isolated.
# ---------------------------------------------------------------------------
class _FakeTrace:
    def __init__(self, trace_index, features_gt):
        self.trace_index = trace_index
        self.features_gt = set(features_gt)


class TestCommonSelection(unittest.TestCase):

    def test_generic_L_vector_symmetric_across_feature_sets(self):
        traces = [_FakeTrace(i, ["A"] * (i % 2) + ["B"]) for i in range(4)]
        # Same function, two different feature lists - must not special-case either.
        v1 = cs.generic_L_vector(traces, ["A", "B"])
        v2 = cs.generic_L_vector(traces, ["B", "A"])
        self.assertEqual(sorted(v1), sorted(v2))

    def test_feature_set_isolation(self):
        """Scoring over a feature list must ignore any ground-truth features not in that list."""
        traces = [_FakeTrace(0, ["X", "UNRELATED"]), _FakeTrace(1, ["UNRELATED"])]
        score_with_unrelated = cs.generic_L_vector(traces, ["X"])
        score_without = cs.generic_L_vector([_FakeTrace(0, ["X"]), _FakeTrace(1, [])], ["X"])
        self.assertEqual(score_with_unrelated, score_without)

    def test_tiebreak_deterministic(self):
        pool = [_FakeTrace(i, ["A"]) for i in range(6)]
        sel1, score1 = cs.select_by_feature_set(pool, ["A"], size=3)
        sel2, score2 = cs.select_by_feature_set(pool, ["A"], size=3)
        self.assertEqual([t.trace_index for t in sel1], [t.trace_index for t in sel2])
        self.assertEqual(score1, score2)

    def test_no_secondary_bonus_feature_advantage(self):
        """Two feature sets of equal size and equal per-feature coverage must score equally -
        there is no hidden bonus component favoring either, unlike the historical ranking's
        LOAN_BLOCKED_VIA_BOTH carve-out."""
        pool = [_FakeTrace(i, ["S1", "S2"]) for i in range(3)] + [_FakeTrace(i + 3, ["B1", "B2"]) for i in range(3)]
        suspicious_best, suspicious_score = cs.select_by_feature_set(pool, ["S1", "S2"], size=3)
        basic_best, basic_score = cs.select_by_feature_set(pool, ["B1", "B2"], size=3)
        self.assertEqual(suspicious_score, basic_score)


# ---------------------------------------------------------------------------
# Section 17.12: historical configuration preservation.
# ---------------------------------------------------------------------------
class TestHistoricalPreservation(unittest.TestCase):

    def test_ranking_core_core_features_unchanged(self):
        import ranking_core
        self.assertEqual(ranking_core.CORE_FEATURES, [
            "MULTI_USER_BOOK_RELATIONS", "USER_WITH_TWO_BOOKS", "HOLD_WITHOUT_LOAN",
            "LOAN_BLOCKED_VIA_USER_ONLY", "LOAN_BLOCKED_VIA_BOOK_ONLY",
            "BOOK_LOANED_WITH_ACTIVE_HOLD", "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS",
        ])
        self.assertEqual(ranking_core.SECONDARY_FEATURE, "LOAN_BLOCKED_VIA_BOTH")

    def test_production_features_unchanged(self):
        import ranking_core
        self.assertEqual(ranking_core.PRODUCTION_FEATURES, [
            "BOOK_DELETE_ELIGIBLE", "USER_DELETE_ELIGIBLE", "LOAN_CREATABLE",
            "HOLD_WITHOUT_LOAN", "MULTI_USER_BOOK_RELATIONS", "USER_WITH_TWO_BOOKS",
        ])

    def test_phase14b_feature_counts(self):
        self.assertEqual(len(SUSPICIOUS_FEATURES), 13)
        self.assertEqual(len(BASIC_FEATURES), 5)
        self.assertEqual(len(ALL_FEATURES), 18)


if __name__ == "__main__":
    unittest.main()
