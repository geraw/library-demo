"""
Phase 17 Section 7 -- synthetic oracle tests. These are controlled, non-network unit
tests of `contract_aware_oracle.check_event_contract`'s OWN comparison logic, using
hand-built response pairs. They are clearly NOT evidence about any real SUT mutant --
no live HTTP call is made anywhere in this file. Real-SUT mutation evidence lives in
`mutation_pilot/` (M1-M5) and `phase15_evaluation/` (N1-N3); this file never touches
either.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from contract_aware_oracle import check_event_contract, OracleMode  # noqa: E402


class TestHistoricalModeUnaffected(unittest.TestCase):
    """HISTORICAL_STATUS_ONLY must behave EXACTLY like the pre-existing
    replay_driver.ExpectationCheck.match rule, regardless of body content -- switching
    modes must never change a historical result."""

    def test_1_same_status_identical_valid_response(self):
        r = check_event_contract("GET", "/books/100", [200], 200, {"id": 100, "title": "X"}, OracleMode.HISTORICAL_STATUS_ONLY)
        self.assertTrue(r.passed)

    def test_2_same_status_incorrect_required_field_ignored_in_historical_mode(self):
        r = check_event_contract("GET", "/books/100", [200], 200, {"id": 100, "title": 12345}, OracleMode.HISTORICAL_STATUS_ONLY)
        self.assertTrue(r.passed, "historical mode must ignore body content entirely")

    def test_3_same_status_missing_expected_entity_ignored_in_historical_mode(self):
        r = check_event_contract("GET", "/books", [200], 200, [], OracleMode.HISTORICAL_STATUS_ONLY)
        self.assertTrue(r.passed)

    def test_4_different_status_fails_in_both_modes(self):
        for mode in (OracleMode.HISTORICAL_STATUS_ONLY, OracleMode.CONTRACT_AWARE):
            r = check_event_contract("POST", "/books", [201], 400, {"error": "x"}, mode)
            self.assertFalse(r.passed)


class TestContractAwareModeCatchesBodyDefects(unittest.TestCase):
    """CONTRACT_AWARE must detect body-content contract violations the historical mode
    structurally cannot see, demonstrating K1's 'dormant capability' claim concretely."""

    def test_5_same_status_incorrect_required_field_type_detected(self):
        hist = check_event_contract("GET", "/books/100", [200], 200, {"id": 100, "title": 42}, OracleMode.HISTORICAL_STATUS_ONLY)
        aware = check_event_contract("GET", "/books/100", [200], 200, {"id": 100, "title": 42}, OracleMode.CONTRACT_AWARE)
        self.assertTrue(hist.passed, "sanity: historical mode is blind to this")
        self.assertFalse(aware.passed, "contract-aware mode must catch the wrong-typed field")
        self.assertIn("title", aware.body_contract_violations[0])

    def test_6_same_status_missing_required_field_detected(self):
        r = check_event_contract("GET", "/books/100", [200], 200, {"id": 100}, OracleMode.CONTRACT_AWARE)
        self.assertFalse(r.passed)
        self.assertTrue(any("title" in v for v in r.body_contract_violations))

    def test_7_same_status_missing_expected_entity_in_list_is_undetectable_even_here(self):
        # A list simply OMITTING a record it should contain (e.g. a ghost-delete defect
        # like N2's underlying invariant) cannot be caught by a per-item SHAPE check --
        # every item present is still shaped correctly. This is an honest limitation of
        # the per-event contract check, not a claim that CONTRACT_AWARE solves every
        # body-content defect class; Section 10's catalogued "missing record" scenario
        # would need trace-level (not per-event) context, out of scope here.
        r = check_event_contract("GET", "/books", [200], 200, [{"id": 100, "title": "A"}], OracleMode.CONTRACT_AWARE)
        self.assertTrue(r.passed, "per-item shape check alone cannot see an omitted record -- documented limitation")

    def test_8_list_item_with_bad_shape_detected(self):
        r = check_event_contract("GET", "/holds", [200], 200, [{"id": 1, "userId": 2, "bookId": "not-an-int"}], OracleMode.CONTRACT_AWARE)
        self.assertFalse(r.passed)

    def test_9_delete_2xx_non_object_body_detected(self):
        r = check_event_contract("DELETE", "/loans/1/2", [200], 200, "ok", OracleMode.CONTRACT_AWARE)
        self.assertFalse(r.passed)

    def test_10_error_response_body_not_contract_checked(self):
        # A 400/404 error body ({"error": "..."}) must never be checked against the
        # SUCCESS entity contract -- check_event_contract only applies body rules to
        # 2xx responses (confirmed by the `200 <= actual_status < 300` guard).
        r = check_event_contract("GET", "/books/999999", [404], 404, {"error": "Book not found"}, OracleMode.CONTRACT_AWARE)
        self.assertTrue(r.passed)


class TestInfrastructureAndMalformedCases(unittest.TestCase):
    def test_11_invalid_json_response_represented_as_none_body(self):
        # replay_driver.http_request already converts an undecodable body to `None`
        # (json.JSONDecodeError -> parsed=None) rather than raising -- CONTRACT_AWARE
        # must handle a None body for a 2xx status gracefully (reported as a violation,
        # not a crash).
        r = check_event_contract("GET", "/books/100", [200], 200, None, OracleMode.CONTRACT_AWARE)
        self.assertFalse(r.passed)

    def test_12_network_failure_represented_as_none_status(self):
        r = check_event_contract("GET", "/books/100", [200], None, None, OracleMode.HISTORICAL_STATUS_ONLY)
        self.assertFalse(r.passed)

    def test_13_unrelated_path_never_body_checked(self):
        r = check_event_contract("POST", "/reset", [200], 200, {"message": "Database reset", "status": {}}, OracleMode.CONTRACT_AWARE)
        self.assertTrue(r.passed, "/reset is not one of the 4 entity contracts; must pass through unchecked")


if __name__ == "__main__":
    unittest.main()
