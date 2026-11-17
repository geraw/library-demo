"""
Phase 19 Section 1/2 -- independently designed positive and negative tests for the two
new contract checks (`contract_checks_c1_c2.py`). These are SYNTHETIC unit tests of the
oracle logic itself, against hand-built response pairs -- NOT replays against any real
or mutant SUT, and NOT a substitute for the live mutant validation in
`test_c1_c2_live_validation.py`. Mirrors the separation Phase 17's own
`test_contract_aware_oracle.py` established between synthetic oracle tests and real SUT
mutation evidence.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from contract_checks_c1_c2 import (  # noqa: E402
    check_combined_loan_filter_subset,
    check_echo_consistency,
    combined_contract_violations,
)


class TestCombinedLoanFilterSubset(unittest.TestCase):
    def test_positive_and_correct_response_passes(self):
        # Reference-like: every item satisfies both filters.
        body = [{"id": 1, "userId": 10, "bookId": 20}]
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10&bookId=20", 200, body
        )
        self.assertEqual(v, [])

    def test_empty_intersection_passes(self):
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10&bookId=20", 200, []
        )
        self.assertEqual(v, [])

    def test_negative_or_mutant_superset_flagged(self):
        # OR-mutant-like: an item matching only userId is wrongly included.
        body = [
            {"id": 1, "userId": 10, "bookId": 20},
            {"id": 2, "userId": 10, "bookId": 999},  # matches userId only
        ]
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10&bookId=20", 200, body
        )
        self.assertEqual(len(v), 1)
        self.assertIn("2", v[0])

    def test_negative_bookid_only_match_flagged(self):
        body = [{"id": 3, "userId": 999, "bookId": 20}]  # matches bookId only
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10&bookId=20", 200, body
        )
        self.assertEqual(len(v), 1)

    def test_single_filter_request_not_applicable(self):
        # Only one of userId/bookId present -- out of this check's scope entirely.
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10", 200, [{"id": 1, "userId": 999, "bookId": 1}]
        )
        self.assertEqual(v, [])

    def test_wrong_path_not_applicable(self):
        v = check_combined_loan_filter_subset(
            "GET", "http://x/holds?userId=10&bookId=20", 200, [{"id": 1, "userId": 999, "bookId": 1}]
        )
        self.assertEqual(v, [])

    def test_post_method_not_applicable(self):
        v = check_combined_loan_filter_subset(
            "POST", "http://x/loans?userId=10&bookId=20", 200, [{"id": 1, "userId": 999, "bookId": 1}]
        )
        self.assertEqual(v, [])

    def test_non_2xx_not_applicable(self):
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10&bookId=20", 400, {"error": "bad"}
        )
        self.assertEqual(v, [])

    def test_malformed_filter_values_not_applicable(self):
        # Non-numeric filter values are C3's territory (status-only), not this check's.
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=abc&bookId=20", 200, []
        )
        self.assertEqual(v, [])

    def test_non_list_body_flagged_as_shape_violation(self):
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10&bookId=20", 200, {"not": "a list"}
        )
        self.assertEqual(len(v), 1)
        self.assertIn("expected a JSON list", v[0])

    def test_non_dict_item_silently_skipped(self):
        # Malformed item shape is Phase 17's _check_entity_shape's job, not this one's.
        v = check_combined_loan_filter_subset(
            "GET", "http://x/loans?userId=10&bookId=20", 200, ["not-a-dict"]
        )
        self.assertEqual(v, [])


class TestEchoConsistency(unittest.TestCase):
    def test_positive_exact_echo_passes(self):
        v = check_echo_consistency(
            "POST", "http://x/books", {"title": " Padded Title"}, 201, {"id": 1, "title": " Padded Title"}
        )
        self.assertEqual(v, [])

    def test_negative_stripped_echo_flagged(self):
        v = check_echo_consistency(
            "POST", "http://x/books", {"title": " Padded Title"}, 201, {"id": 1, "title": "Padded Title"}
        )
        self.assertEqual(len(v), 1)
        self.assertIn("echo-consistency", v[0])

    def test_users_name_field_checked_too(self):
        v = check_echo_consistency(
            "POST", "http://x/users", {"name": "Bob "}, 201, {"id": 1, "name": "Bob"}
        )
        self.assertEqual(len(v), 1)

    def test_no_padding_in_sent_value_still_checked_and_passes(self):
        v = check_echo_consistency(
            "POST", "http://x/books", {"title": "Clean"}, 201, {"id": 1, "title": "Clean"}
        )
        self.assertEqual(v, [])

    def test_wrong_method_not_applicable(self):
        v = check_echo_consistency(
            "GET", "http://x/books", {"title": " X"}, 200, {"id": 1, "title": "X"}
        )
        self.assertEqual(v, [])

    def test_wrong_path_not_applicable(self):
        v = check_echo_consistency(
            "POST", "http://x/loans", {"title": " X"}, 201, {"id": 1, "title": "X"}
        )
        self.assertEqual(v, [])

    def test_non_2xx_not_applicable(self):
        v = check_echo_consistency(
            "POST", "http://x/books", {"title": " X"}, 400, {"error": "bad"}
        )
        self.assertEqual(v, [])

    def test_missing_sent_field_not_applicable(self):
        v = check_echo_consistency(
            "POST", "http://x/books", {}, 201, {"id": 1, "title": "X"}
        )
        self.assertEqual(v, [])

    def test_missing_response_field_not_applicable_here(self):
        # Missing-field-in-response is a shape defect (Phase 17's job), not echo's.
        v = check_echo_consistency(
            "POST", "http://x/books", {"title": " X"}, 201, {"id": 1}
        )
        self.assertEqual(v, [])

    def test_non_string_sent_field_not_applicable(self):
        v = check_echo_consistency(
            "POST", "http://x/books", {"title": 123}, 201, {"id": 1, "title": 123}
        )
        self.assertEqual(v, [])


class TestCombinedViolations(unittest.TestCase):
    def test_composition_concatenates_both(self):
        # A loans GET never triggers echo-consistency; a books POST never triggers the
        # filter-subset check -- combined_contract_violations must behave identically to
        # each check alone on its own applicable input.
        v1 = combined_contract_violations(
            "GET", "http://x/loans?userId=1&bookId=2", None, 200,
            [{"id": 1, "userId": 1, "bookId": 999}],
        )
        self.assertEqual(len(v1), 1)

        v2 = combined_contract_violations(
            "POST", "http://x/books", {"title": " X"}, 201, {"id": 1, "title": "X"}
        )
        self.assertEqual(len(v2), 1)

        v3 = combined_contract_violations(
            "GET", "http://x/books", None, 200, [{"id": 1, "title": "X"}]
        )
        self.assertEqual(v3, [])


if __name__ == "__main__":
    unittest.main()
