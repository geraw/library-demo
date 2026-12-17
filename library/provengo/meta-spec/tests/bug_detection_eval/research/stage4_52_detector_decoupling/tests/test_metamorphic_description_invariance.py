"""Automated regression wrapper for Stage 4.52.1 Part 2's metamorphic description-invariance
proof. Running this module asserts (not just reports) that the production B2/B3 Finder+Detector
give an equivalent verdict whether or not generator-authored description text is present, and
that negative/incomplete controls never flip to a false positive."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import metamorphic_description_invariance as m  # noqa: E402


class MetamorphicDescriptionInvarianceTests(unittest.TestCase):
    def setUp(self):
        self.b2 = m.b2_metamorphic_suite()
        self.b3 = m.b3_metamorphic_suite()

    def test_b2_description_modification_is_equivalent(self):
        eq = self.b2["2_equivalence_check"]
        self.assertTrue(eq["same_candidate_identity"])
        self.assertTrue(eq["same_candidate_count"])
        self.assertTrue(eq["same_detector_verdict"])
        self.assertIs(self.b2["1_original_positive"]["detector"], True)

    def test_b2_negative_and_incomplete_controls_stay_non_positive(self):
        for key in ("3_missing_entity_identity", "4_incorrect_target_entity",
                    "6_missing_final_observation", "7_incomplete_replay"):
            self.assertEqual(self.b2[key]["n_candidates"], 0, key)

    def test_b3_description_modification_is_equivalent(self):
        eq = self.b3["2_equivalence_check"]
        self.assertTrue(eq["same_candidate_identity"])
        self.assertTrue(eq["same_candidate_count"])
        self.assertTrue(eq["same_detector_verdict"])
        self.assertIs(self.b3["1_original_positive"]["detector"], True)

    def test_b3_negative_and_incomplete_controls_stay_non_positive(self):
        for key in ("3_missing_entity_identity", "4_incorrect_target_entity",
                    "5_wrong_event_order", "7_incomplete_replay"):
            self.assertEqual(self.b3[key]["n_candidates"], 0, key)

    def test_b3_missing_observation_is_unresolved_not_negative(self):
        case = self.b3["6_missing_final_observation"]
        self.assertEqual(case["n_candidates"], 1)
        self.assertIsNone(case["candidate"]["read_idx"])


if __name__ == "__main__":
    unittest.main()
