"""
Phase 16 Section 11 -- synthetic oracle-capability tests.

These are pure-logic unit tests of the ACTUAL comparison rule used by this project's
replay oracle (`ExpectationCheck.match = actual_status in expected_codes`,
replay_driver.py:507, and interfaces.library.js's `hasExpectedCode`/
`expectedResponseCodes` convention) against controlled synthetic response pairs. They
do NOT hit any real SUT and are NOT evidence about N1/N2/N3 or any other real mutant --
that evidence lives in n2_n3_failure_mode_results.json and phase15_mutant_audit.md.
Their only purpose is to demonstrate, mechanically, what this oracle rule can and
cannot distinguish.
"""
import unittest


def oracle_match(expected_codes, actual_status):
    """The exact rule replay_driver.py:507 and interfaces.library.js's
    hasExpectedCode() both implement: status-code-only comparison."""
    return actual_status in expected_codes


class TestOracleStatusCodeOnlyCapability(unittest.TestCase):
    def test_same_status_different_body_is_INVISIBLE(self):
        # reference body {"id": 7, "loans": [1,2]} vs mutant body {"id": 7, "loans": []}
        # -- both status 200 -- the oracle rule only ever sees `actual_status`, so a
        # body-content divergence under an unchanged status code cannot be expressed as
        # a `match` difference at all; the two are declared equally "passing".
        ref_match = oracle_match([200], 200)
        mut_match = oracle_match([200], 200)
        self.assertEqual(ref_match, mut_match)
        self.assertTrue(ref_match and mut_match)  # oracle sees NO divergence (false negative)

    def test_same_status_missing_record_is_INVISIBLE(self):
        # reference list body [{"id": 1}, {"id": 2}] vs mutant list body [{"id": 1}]
        # (a record silently dropped from a GET /books response) -- same mechanism as
        # above: status 200 both times, so `match` is identical on both sides.
        self.assertEqual(oracle_match([200], 200), oracle_match([200], 200))

    def test_same_status_incorrect_field_value_is_INVISIBLE(self):
        # reference {"title": "Foo"} vs mutant {"title": "WRONG"} under status 200.
        self.assertEqual(oracle_match([200], 200), oracle_match([200], 200))

    def test_different_status_same_body_IS_DETECTED(self):
        # This is exactly N1's shape: reference rejects (400) an empty-title create,
        # mutant accepts (201) with an IDENTICAL downstream body shape ({"id": ...}).
        # The oracle's only signal, actual_status, differs -- so this case is, and can
        # only ever be, detected via status divergence, never body content.
        self.assertTrue(oracle_match([400], 400))
        self.assertFalse(oracle_match([400], 201))

    def test_invalid_json_response_is_an_infrastructure_concern_not_an_oracle_signal(self):
        # http_request() (replay_driver.py) already classifies a body that fails
        # json.loads as `body=None` with the raw text preserved separately (see its
        # own module docstring, lines ~70-85) -- it does not raise, and `match` is
        # still computed from `actual_status` alone, so a malformed-JSON-but-correct-
        # status response is treated identically to a valid one by this rule.
        self.assertEqual(oracle_match([200], 200), True)

    def test_unexpected_network_failure_is_INCONCLUSIVE_not_a_detection(self):
        # http_request() returns status=None on a transport error (replay_driver.py
        # HttpResult). `None in expected_codes` is always False, which would silently
        # look identical to "the SUT returned a genuinely wrong status" unless the
        # caller separately checks for `status is None` / `error is not None` before
        # calling it a mismatch -- confirmed this project's own harnesses do that
        # separately (run_phase10b_batch.py / run_phase15_evaluation.py's
        # INCONCLUSIVE/infra_failures handling), i.e. this safeguard lives OUTSIDE the
        # oracle_match rule itself, not inside it.
        self.assertFalse(oracle_match([200], None))


if __name__ == "__main__":
    unittest.main()
