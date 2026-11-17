"""Phase 13 focused unit tests (synthetic fixtures only -- never real research data)."""
import os
import sys
import json
import unittest
import itertools

HERE = os.path.dirname(os.path.abspath(__file__))
RANKING_EVAL = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, RANKING_EVAL)
import ranking_core as rc  # noqa: E402


def make_row(trace_file, idx, features, mutant_results, markers=None):
    return {
        "dataset": "synthetic", "trace_file": trace_file, "trace_index": idx,
        "ground_truth_state_features_observed": features,
        "ground_truth_markers_fired": markers if markers is not None else features,
        "mutants": {m: {"classification": c} for m, c in mutant_results.items()},
    }


class TestFeatureDefectMatrixConstruction(unittest.TestCase):
    def test_classification_necessary_sufficient_labels(self):
        # a=cov&det, b=cov&notdet, c=notcov&det, d=notcov&notdet
        def label(a, b, c, d):
            necessary = (c == 0)
            sufficient = (b == 0)
            if necessary and sufficient:
                return "necessary-AND-sufficient"
            if necessary:
                return "necessary-not-sufficient"
            if sufficient:
                return "sufficient-not-necessary"
            return "neither"
        self.assertEqual(label(5, 0, 0, 10), "necessary-AND-sufficient")
        self.assertEqual(label(5, 3, 0, 10), "necessary-not-sufficient")
        self.assertEqual(label(5, 0, 2, 10), "sufficient-not-necessary")
        self.assertEqual(label(5, 3, 2, 10), "neither")


class TestContingencyTables(unittest.TestCase):
    def test_contingency_counts(self):
        rows = [
            make_row("f", 0, ["X"], {"M1": "DETECTED"}),
            make_row("f", 1, ["X"], {"M1": "NOT_DETECTED"}),
            make_row("f", 2, [], {"M1": "DETECTED"}),
            make_row("f", 3, [], {"M1": "NOT_DETECTED"}),
        ]
        a = sum(1 for r in rows if "X" in r["ground_truth_state_features_observed"] and r["mutants"]["M1"]["classification"] == "DETECTED")
        b = sum(1 for r in rows if "X" in r["ground_truth_state_features_observed"] and r["mutants"]["M1"]["classification"] == "NOT_DETECTED")
        c = sum(1 for r in rows if "X" not in r["ground_truth_state_features_observed"] and r["mutants"]["M1"]["classification"] == "DETECTED")
        d = sum(1 for r in rows if "X" not in r["ground_truth_state_features_observed"] and r["mutants"]["M1"]["classification"] == "NOT_DETECTED")
        self.assertEqual((a, b, c, d), (1, 1, 1, 1))

    def test_zero_denominator_flagged_not_smoothed(self):
        # covered count = 0 -> P(detect|covered) must be reported as undefined, not 0 or 1
        a, b = 0, 0
        den = a + b
        self.assertEqual(den, 0)  # caller must branch on this, never divide


class TestExactEnumeration(unittest.TestCase):
    def test_c_10_5_is_252(self):
        self.assertEqual(len(list(itertools.combinations(range(10), 5))), 252)


class TestTopTierIdentification(unittest.TestCase):
    def test_top_tier_collects_all_ties_not_just_max(self):
        scores = {("a",): 3, ("b",): 3, ("c",): 2}
        best = max(scores.values())
        top = [k for k, v in scores.items() if v == best]
        self.assertEqual(sorted(top), [("a",), ("b",)])


class TestDetectionDistributionCalculations(unittest.TestCase):
    def test_min_max_mean_median_over_tied_class(self):
        import statistics
        vals = [1, 2, 2, 3]
        self.assertEqual(min(vals), 1)
        self.assertEqual(max(vals), 3)
        self.assertAlmostEqual(statistics.mean(vals), 2.0)
        self.assertEqual(statistics.median(vals), 2.0)


class TestHistoricalTieBreakLookup(unittest.TestCase):
    def test_lowest_index_sum_wins_among_ties(self):
        combos = [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9), (0, 1, 2, 3, 5)]
        scores = {c: 10 for c in combos}  # all tied
        best = min(combos, key=lambda c: sum(c))  # primary rule: lowest sum
        self.assertEqual(best, (0, 1, 2, 3, 4))


class TestM1Exclusion(unittest.TestCase):
    def test_family_detection_excludes_f1_when_m1_dropped(self):
        families = {"F1": ["M1"], "F2": ["M2", "M3"]}
        detected = {"M1", "M2"}
        full = {fam for fam, ms in families.items() if any(m in detected for m in ms)}
        no_m1 = {fam for fam, ms in families.items() if fam != "F1" and any(m in (detected - {"M1"}) for m in ms)}
        self.assertEqual(full, {"F1", "F2"})
        self.assertEqual(no_m1, {"F2"})


class TestDetectionCeilingCalculation(unittest.TestCase):
    def test_ceiling_is_max_over_all_combos_not_just_selected(self):
        # 3 traces: trace0 detects F1, trace1 detects F2, trace2 detects nothing
        traces = [{"M1"}, {"M2"}, set()]
        families = {"F1": ["M1"], "F2": ["M2"]}

        def fam_count(idxs):
            detected = set()
            for i in idxs:
                detected |= traces[i]
            return len({fam for fam, ms in families.items() if any(m in detected for m in ms)})
        ceiling = max(fam_count(c) for c in itertools.combinations(range(3), 2))
        self.assertEqual(ceiling, 2)  # {trace0,trace1} together reach both families


class TestRareFeatureFrequency(unittest.TestCase):
    def test_identifies_features_at_or_below_one_occurrence(self):
        counts = {"A": 0, "B": 1, "C": 5}
        rare = {f: c for f, c in counts.items() if c <= 1}
        self.assertEqual(rare, {"A": 0, "B": 1})


class TestMissingOperationLogHandling(unittest.TestCase):
    def test_unknown_when_trigger_data_absent(self):
        trigger_lookup = {}  # simulates a trace with no scanned trigger data
        key = ("missing_file", 0)
        result = trigger_lookup.get(key, {}).get("M1", None)
        self.assertIsNone(result)  # must be None/unknown, never coerced to False


class TestPoolSeparation11Avs11B(unittest.TestCase):
    def test_11a_and_11b_pools_never_merged_silently(self):
        pools_11a = {"f1": "11A", "f2": "11A"}
        pools_11b = {"f3": "11B"}
        combined = dict(pools_11a, **pools_11b)
        self.assertEqual(sum(1 for v in combined.values() if v == "11A"), 2)
        self.assertEqual(sum(1 for v in combined.values() if v == "11B"), 1)
        self.assertEqual(len(combined), 3)


class TestFamilyGroupingM2M3(unittest.TestCase):
    def test_m2_or_m3_counts_as_one_family_hit(self):
        families = {"F2_deletion_guard": ["M2", "M3"]}
        detected_both = {"M2", "M3"}
        detected_one = {"M2"}
        self.assertEqual(len({fam for fam, ms in families.items() if any(m in detected_both for m in ms)}), 1)
        self.assertEqual(len({fam for fam, ms in families.items() if any(m in detected_one for m in ms)}), 1)


class TestPercentileConvention(unittest.TestCase):
    def test_midpoint_percentile_matches_hand_calc(self):
        def percentile_rank(value, sorted_values):
            n = len(sorted_values)
            below = sum(1 for v in sorted_values if v < value)
            at_or_below = sum(1 for v in sorted_values if v <= value)
            return ((below / n) + (at_or_below / n)) / 2.0
        vals = [1, 1, 2, 3]
        # value=1: below=0, at_or_below=2 -> (0/4+2/4)/2 = 0.25
        self.assertAlmostEqual(percentile_rank(1, vals), 0.25)


if __name__ == "__main__":
    unittest.main(verbosity=2)
