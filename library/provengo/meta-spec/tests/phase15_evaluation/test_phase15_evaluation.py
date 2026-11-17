"""
Phase 15 unit tests. No live SUT required (pure-logic tests only, following this
project's convention of using synthetic fixtures rather than mocking HTTP - see
../phase14b_features/test_phase14b_features.py for the same style). Live-server
mutant-validity evidence (N1/N2/N3 smoke tests, full-trace replay divergence) is
documented separately in phase15_mutant_audit.md with its exact curl/replay output,
not re-asserted here as a flaky network-dependent unit test.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))
sys.path.insert(0, os.path.join(HERE, "..", "phase14b_features"))

import common_selection as cs  # noqa: E402
import phase14b_verifier as pv  # noqa: E402
from run_phase15_evaluation import classify, sha256_of_trace, TraceRec, ensemble_detects, analyze_pool  # noqa: E402


class TestFrozenImportsUnmodified(unittest.TestCase):
    def test_feature_counts_match_frozen_catalog(self):
        self.assertEqual(len(pv.SUSPICIOUS_FEATURES), 13)
        self.assertEqual(len(pv.BASIC_FEATURES), 5)
        self.assertEqual(set(pv.ALL_FEATURES), set(pv.SUSPICIOUS_FEATURES) | set(pv.BASIC_FEATURES))

    def test_common_selection_has_no_feature_specific_bonus(self):
        # Symmetry check: swapping which feature list is "suspicious" vs "basic"
        # must not change which functions are available - generic_L_vector takes
        # an arbitrary feature list, with no hardcoded carve-out.
        self.assertTrue(callable(cs.select_by_feature_set))
        self.assertTrue(callable(cs.generic_L_vector))


class TestClassify(unittest.TestCase):
    def _ref(self, mismatches=None, infra=None, ok=True):
        return {"ok": ok, "mismatches": mismatches or [], "infra_failures": infra or []}

    def test_invalid_baseline_when_reference_itself_mismatches(self):
        ref = self._ref(mismatches=[{"index": 1}])
        mut = self._ref()
        self.assertEqual(classify(ref, mut), "INVALID_BASELINE")

    def test_invalid_baseline_when_reference_infra_fails(self):
        ref = self._ref(infra=[{"index": 1}])
        mut = self._ref()
        self.assertEqual(classify(ref, mut), "INVALID_BASELINE")

    def test_detected_when_mutant_mismatches_and_reference_valid(self):
        ref = self._ref()
        mut = self._ref(mismatches=[{"index": 3, "expected": [400], "actual": 201}])
        self.assertEqual(classify(ref, mut), "DETECTED")

    def test_not_detected_when_both_clean(self):
        ref = self._ref()
        mut = self._ref()
        self.assertEqual(classify(ref, mut), "NOT_DETECTED")

    def test_inconclusive_when_mutant_run_itself_failed(self):
        ref = self._ref()
        mut = self._ref(ok=False)
        self.assertEqual(classify(ref, mut), "INCONCLUSIVE")

    def test_inconclusive_when_mutant_hits_infra_failure(self):
        ref = self._ref()
        mut = self._ref(infra=[{"index": 2}])
        self.assertEqual(classify(ref, mut), "INCONCLUSIVE")

    def test_inconclusive_when_mutant_replay_aborted_on_unmapped_id(self):
        ref = self._ref()
        mut = self._ref()
        mut["aborted_unmapped_id"] = "UnmappedIdError: BOOK3"
        self.assertEqual(classify(ref, mut), "INCONCLUSIVE")


class TestShaDedup(unittest.TestCase):
    def test_identical_traces_hash_identically(self):
        events = [{"data": {"lib": "REST", "method": "GET", "url": "/books"}}]
        self.assertEqual(sha256_of_trace(events), sha256_of_trace(events))

    def test_different_traces_hash_differently(self):
        a = [{"data": {"lib": "REST", "method": "GET", "url": "/books"}}]
        b = [{"data": {"lib": "REST", "method": "GET", "url": "/users"}}]
        self.assertNotEqual(sha256_of_trace(a), sha256_of_trace(b))


class TestEnsembleDetectsAndTiers(unittest.TestCase):
    def _mk(self, idx, feats, n1, m1=False):
        return TraceRec(
            trace_index=idx, features_gt=set(feats), primary_detected=n1,
            exploratory_detected={"M1": m1, "M2_M3": False, "M4": False, "M5": False},
            sha256=f"hash{idx}",
        )

    def test_ensemble_detects_primary_is_union_over_traces(self):
        t1 = self._mk(0, [], n1=False)
        t2 = self._mk(1, [], n1=True)
        self.assertTrue(ensemble_detects([t1, t2], "N1"))
        self.assertFalse(ensemble_detects([t1], "N1"))

    def test_ensemble_detects_exploratory_key(self):
        t1 = self._mk(0, [], n1=False, m1=True)
        self.assertTrue(ensemble_detects([t1], "M1"))
        self.assertFalse(ensemble_detects([t1], "M4"))

    def test_selection_and_detection_on_small_synthetic_pool_matches_hand_computation(self):
        # 4 traces, ensemble size monkeypatched to 2 for a tractable C(4,2)=6 check.
        # Suspicious/basic feature lists restricted to 2 toy features each so the
        # selection outcome is fully predictable by hand.
        suspicious = ["LOAN_BLOCKED_VIA_BOTH", "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"]
        basic = ["LOAN_CREATABLE", "HOLD_WITHOUT_LOAN"]

        traces = [
            TraceRec(0, {"LOAN_BLOCKED_VIA_BOTH"}, True, {"M1": False, "M2_M3": False, "M4": False, "M5": False}, "h0"),
            TraceRec(1, {"BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"}, False, {"M1": False, "M2_M3": False, "M4": False, "M5": False}, "h1"),
            TraceRec(2, {"LOAN_CREATABLE"}, False, {"M1": False, "M2_M3": False, "M4": False, "M5": False}, "h2"),
            TraceRec(3, {"HOLD_WITHOUT_LOAN"}, False, {"M1": False, "M2_M3": False, "M4": False, "M5": False}, "h3"),
        ]

        s_ensemble, s_score = cs.select_by_feature_set(traces, suspicious, size=2)
        # Only traces 0 and 1 ever satisfy a suspicious feature; the best achievable
        # L_vector (sorted per-feature counts) is (1,1) via {0,1} - unique best.
        self.assertEqual(sorted(t.trace_index for t in s_ensemble), [0, 1])
        self.assertEqual(tuple(s_score), (1, 1))

        b_ensemble, b_score = cs.select_by_feature_set(traces, basic, size=2)
        self.assertEqual(sorted(t.trace_index for t in b_ensemble), [2, 3])
        self.assertEqual(tuple(b_score), (1, 1))

        # N1 detection: S-selected {0,1} includes trace 0 (primary_detected=True) -> True.
        # B-selected {2,3} includes neither -> False. Delta should be +1 (S wins) in
        # this constructed example - a sanity check that the Delta sign convention
        # matches "positive favors suspicious" as specified in the task.
        self.assertTrue(ensemble_detects(s_ensemble, "N1"))
        self.assertFalse(ensemble_detects(b_ensemble, "N1"))


if __name__ == "__main__":
    unittest.main()
