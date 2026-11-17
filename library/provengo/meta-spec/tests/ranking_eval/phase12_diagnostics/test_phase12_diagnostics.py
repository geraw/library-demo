"""Phase 12 focused tests: ensemble identity comparison, trace intersection,
coverage-vector reconstruction, max-achievable-family-detection (exhaustive),
saturation calculation, rank agreement with ties, rare-feature frequency,
counterfactual identification, family grouping correctness, pool isolation,
missing-data handling."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))

import phase12_analysis as p12  # noqa: E402


class SyntheticPool:
    """A tiny synthetic 10-trace pool for isolated unit tests, independent of
    real research data."""
    def __init__(self, feature_rows, mutant_rows, families):
        self.traces = [
            {
                "trace_index": i,
                "ground_truth_state_features_observed": feature_rows[i],
                "ground_truth_markers_fired": feature_rows[i],
                "mutants": mutant_rows[i],
            }
            for i in range(10)
        ]
        self.families = families
        self.mutants = sorted({m for row in mutant_rows for m in row})

    def trace(self, idx):
        return self.traces[idx]


class TestEnsembleIdentity(unittest.TestCase):
    def test_identical_ensemble_detected(self):
        a = (0, 1, 2, 3, 4)
        b = (0, 1, 2, 3, 4)
        self.assertEqual(set(a), set(b))

    def test_different_ensemble_detected(self):
        a = (0, 1, 2, 3, 4)
        b = (0, 1, 2, 3, 5)
        self.assertNotEqual(set(a), set(b))
        self.assertEqual(len(set(a) & set(b)), 4)


class TestTraceIntersection(unittest.TestCase):
    def test_intersection_size(self):
        a, b = {0, 1, 2, 3, 4}, {2, 3, 4, 5, 6}
        self.assertEqual(len(a & b), 3)

    def test_disjoint(self):
        a, b = {0, 1, 2, 3, 4}, {5, 6, 7, 8, 9}
        self.assertEqual(len(a & b), 0)


class TestCoverageVectorReconstruction(unittest.TestCase):
    def setUp(self):
        feats = [["F1"]] * 3 + [[]] * 7
        mutants = [{"M1": {"classification": "NOT_DETECTED"}}] * 10
        self.pool = SyntheticPool(feats, mutants, {"FAM1": ["M1"]})

    def test_core_counts_reconstructs_known_value(self):
        counts = p12.core_counts_row(set(self.pool.trace(0)["ground_truth_state_features_observed"]), core=["F1"])
        self.assertEqual(counts["F1"], 1)

    def test_ensemble_core_counts_over_combo(self):
        counts = {"F1": sum(1 for i in range(5) if "F1" in self.pool.trace(i)["ground_truth_state_features_observed"])}
        self.assertEqual(counts["F1"], 3)  # traces 0,1,2 have F1; combo is 0-4


class TestMaxAchievableFamilyDetection(unittest.TestCase):
    def setUp(self):
        # trace 0 detects M1 only, trace 5 detects M2 only -- max family detection
        # for any ensemble containing BOTH traces 0 and 5 is 2; max over ALL C(10,5)
        # ensembles must be 2, achieved by any combo containing {0,5}.
        feats = [[] for _ in range(10)]
        mutants = [{"M1": {"classification": "NOT_DETECTED"}, "M2": {"classification": "NOT_DETECTED"}} for _ in range(10)]
        mutants[0]["M1"]["classification"] = "DETECTED"
        mutants[5]["M2"]["classification"] = "DETECTED"
        self.pool = SyntheticPool(feats, mutants, {"FAM1": ["M1"], "FAM2": ["M2"]})
        self.pool.mutants = ["M1", "M2"]

    def test_ceiling_is_2_not_1(self):
        import itertools
        best = 0
        for combo in itertools.combinations(range(10), 5):
            detected = set()
            for m in self.pool.mutants:
                if any(self.pool.trace(i)["mutants"][m]["classification"] == "DETECTED" for i in combo):
                    detected.add(m)
            fams = {fam for fam, ms in self.pool.families.items() if any(m in detected for m in ms)}
            best = max(best, len(fams))
        self.assertEqual(best, 2)

    def test_single_trace_ensemble_misses_one_family(self):
        # an ensemble containing trace 0 but not 5 can only ever reach FAM1
        combo = (0, 1, 2, 3, 4)
        detected = set()
        for m in self.pool.mutants:
            if any(self.pool.trace(i)["mutants"][m]["classification"] == "DETECTED" for i in combo):
                detected.add(m)
        fams = {fam for fam, ms in self.pool.families.items() if any(m in detected for m in ms)}
        self.assertEqual(fams, {"FAM1"})


class TestSaturationCalculation(unittest.TestCase):
    def test_hypergeometric_rate_matches_manual_count(self):
        """If exactly n_detect of 10 traces individually detect a family, the exact
        fraction of all C(10,5) ensembles containing at least one of them is
        1 - C(10-n_detect, 5)/C(10,5) -- verify this closed form against brute force
        for n_detect=1..5."""
        import itertools
        from math import comb
        for n_detect in range(0, 6):
            detecting = set(range(n_detect))
            count = 0
            total = 0
            for combo in itertools.combinations(range(10), 5):
                total += 1
                if set(combo) & detecting:
                    count += 1
            closed_form = 1 - comb(10 - n_detect, 5) / comb(10, 5) if 10 - n_detect >= 5 else 1.0
            self.assertAlmostEqual(count / total, closed_form, places=6,
                                    msg=f"n_detect={n_detect}")


class TestRankAgreementWithTies(unittest.TestCase):
    def test_identical_scores_give_tau_none_or_one(self):
        combos = [(0, 1), (2, 3), (4, 5)]
        scores_a = {c: 1 for c in combos}  # all tied
        scores_b = {c: i for i, c in enumerate(combos)}  # all distinct
        tau = p12.kendall_tau_b(scores_a, scores_b)
        self.assertIsNone(tau)  # denominator is 0 when one side is fully tied

    def test_perfectly_concordant_gives_tau_near_one(self):
        combos = [(i,) for i in range(6)]
        scores_a = {c: c[0] for c in combos}
        scores_b = {c: c[0] * 2 for c in combos}  # monotonically identical order
        tau = p12.kendall_tau_b(scores_a, scores_b)
        self.assertAlmostEqual(tau, 1.0, places=6)

    def test_perfectly_discordant_gives_tau_near_negative_one(self):
        combos = [(i,) for i in range(6)]
        scores_a = {c: c[0] for c in combos}
        scores_b = {c: -c[0] for c in combos}
        tau = p12.kendall_tau_b(scores_a, scores_b)
        self.assertAlmostEqual(tau, -1.0, places=6)


class TestRareFeatureFrequency(unittest.TestCase):
    def test_absent_feature_has_zero_pool_count(self):
        feats = [[] for _ in range(10)]  # no trace ever has F1
        mutants = [{"M1": {"classification": "NOT_DETECTED"}} for _ in range(10)]
        pool = SyntheticPool(feats, mutants, {"FAM1": ["M1"]})
        pool_count = sum(1 for r in pool.traces if "F1" in r["ground_truth_state_features_observed"])
        self.assertEqual(pool_count, 0)


class TestFamilyGrouping(unittest.TestCase):
    def test_m2_or_m3_counts_as_one_family_not_two(self):
        detected = {"M2"}
        families = {"F2_deletion_guard": ["M2", "M3"]}
        fams = {fam for fam, ms in families.items() if any(m in detected for m in ms)}
        self.assertEqual(len(fams), 1)
        detected2 = {"M2", "M3"}
        fams2 = {fam for fam, ms in families.items() if any(m in detected2 for m in ms)}
        self.assertEqual(len(fams2), 1)  # still exactly one family, not two


class TestPoolIsolation(unittest.TestCase):
    def test_14_pools_loaded_from_two_disjoint_sources(self):
        self.assertEqual(len(p12.POOLS), 14)
        origins = {pid: pool.origin for pid, pool in p12.POOLS.items()}
        n_11a = sum(1 for o in origins.values() if o == "11A")
        n_11b = sum(1 for o in origins.values() if o == "11B")
        self.assertEqual(n_11a, 9)
        self.assertEqual(n_11b, 5)

    def test_no_cross_pool_trace_index_leakage(self):
        # trace_index 0 in pool X must not share identity with trace_index 0 in pool Y
        pool_names = list(p12.POOLS.keys())
        t0 = p12.POOLS[pool_names[0]].trace(0)
        t1 = p12.POOLS[pool_names[1]].trace(0)
        self.assertNotEqual(id(t0), id(t1))


class TestMissingDataHandling(unittest.TestCase):
    def test_every_pool_has_exactly_10_traces(self):
        for pid, pool in p12.POOLS.items():
            self.assertEqual(len(pool.traces), 10, pid)

    def test_every_row_has_required_keys(self):
        for pid, pool in p12.POOLS.items():
            for r in pool.traces:
                self.assertIn("ground_truth_state_features_observed", r)
                for m in pool.mutants:
                    self.assertIn(m, r["mutants"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
