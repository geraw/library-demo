"""
Phase 18 regression/validity tests. Live-server tests (require reference on 23250 and
the C3 mutant on 23260) are grouped separately from pure-logic tests so a missing
server produces an obvious, isolated failure rather than masking unrelated bugs.
"""
import json
import os
import sys
import unittest
import urllib.error
import urllib.request
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "phase17_sensitivity"))
sys.path.insert(0, os.path.join(HERE, "..", "phase14b_features"))
sys.path.insert(0, os.path.join(HERE, "..", "mutation_pilot"))

from feasibility_gate import p_ensemble_detects, classify, feasibility_gate  # noqa: E402
from common_selection import generic_L_vector, all_ensembles  # noqa: E402
from selector_scaling_benchmark import make_pool, brute_force_select  # noqa: E402

REF = "http://127.0.0.1:23250"
MUT_C3 = "http://127.0.0.1:23260"


def _post(url, path, body):
    req = urllib.request.Request(
        f"{url}{path}", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        r = urllib.request.urlopen(req, timeout=5)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def _get(url, path):
    try:
        r = urllib.request.urlopen(f"{url}{path}", timeout=5)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def _server_up(url):
    try:
        req = urllib.request.Request(f"{url}/reset", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=1)
        return True
    except Exception:
        return False


class TestFeasibilityGateFormula(unittest.TestCase):
    """Pure-logic: the task's own formula, convention C(n,r)=0 for n<r."""

    def test_formula_matches_task_example(self):
        # task's own worked example: n=10, m=5
        self.assertAlmostEqual(p_ensemble_detects(10, 0, 5), 0.0)
        self.assertAlmostEqual(p_ensemble_detects(10, 10, 5), 1.0)

    def test_binomial_zero_convention(self):
        # k=9 of n=10: non_detecting=1 < m=5 -> comb(1,5)=0 -> p=1.0
        self.assertAlmostEqual(p_ensemble_detects(10, 9, 5), 1.0)

    def test_classify_bands_are_predeclared_and_symmetric(self):
        self.assertEqual(classify("x", 10, 0).band, "ALMOST_IMPOSSIBLE")
        self.assertEqual(classify("x", 10, 10).band, "ALMOST_GUARANTEED")

    def test_gate_requires_at_least_two_sensitive_families(self):
        one_sensitive = [classify("A", 10, 3), classify("B", 10, 0), classify("C", 10, 10)]
        self.assertFalse(feasibility_gate(one_sensitive))
        two_sensitive = [classify("A", 10, 3), classify("B", 10, 2), classify("C", 10, 10)]
        self.assertTrue(feasibility_gate(two_sensitive))


class TestC3RealMeasuredFeasibility(unittest.TestCase):
    """Regression-locks THIS phase's real, measured outcome: at n=10 (the actual
    frozen Phase 15 config), the gate still fails even with C3 accepted, because no
    second family reaches SENSITIVE_TO_SELECTION with real (not precondition-rate)
    detection data. If this ever flips, it must be because of new real evidence, not a
    silent change to the formula or thresholds."""

    @classmethod
    def setUpClass(cls):
        path = os.path.join(HERE, "phase18_feasibility_gate_output.txt")
        with open(path) as f:
            cls.output = f.read()

    def test_n2_and_n3_are_almost_impossible_with_real_detected_data(self):
        # every real-data group in the output must show k=0 for N2 and N3
        for line in self.output.splitlines():
            if "fam=N2" in line or "fam=N3" in line:
                self.assertIn("k=0", line)
                self.assertIn("ALMOST_IMPOSSIBLE", line)

    def test_n1_is_always_almost_guaranteed(self):
        for line in self.output.splitlines():
            if "fam=N1" in line:
                self.assertIn("ALMOST_GUARANTEED", line)

    def test_gate_fails_for_every_real_grouping(self):
        for line in self.output.splitlines():
            if "gate (" in line:
                self.assertIn("False", line)


class TestSelectorScalingValidity(unittest.TestCase):
    """The frozen exhaustive selector's objective must not have been altered: re-derive
    it independently here (not by importing the benchmark's own cached numbers) and
    confirm C(n,5) counts match the standard combinatorial identity."""

    def test_c_n_5_matches_task_quoted_values(self):
        self.assertEqual(comb(10, 5), 252)
        self.assertEqual(comb(30, 5), 142506)
        self.assertEqual(comb(50, 5), 2118760)
        self.assertEqual(comb(100, 5), 75287520)

    def test_brute_force_selector_is_deterministic_and_reproducible(self):
        pool, features = make_pool(10, seed=99)
        s1 = brute_force_select(pool, features)
        s2 = brute_force_select(pool, features)
        self.assertEqual(s1, s2)

    def test_brute_force_selector_matches_manual_exhaustive_scoring(self):
        pool, features = make_pool(10, seed=123)
        expected_best = max(generic_L_vector(c, features) for c in all_ensembles(pool, 5))
        self.assertEqual(brute_force_select(pool, features), expected_best)


@unittest.skipUnless(_server_up(REF), "reference SUT not running on 23250")
class TestC3MutantLiveSmokeTest(unittest.TestCase):
    """Live validation (Section 4): reference rejects malformed filters with 400; C3
    mutant accepts them with 200 []; both agree on the ordinary valid case."""

    @classmethod
    def setUpClass(cls):
        if not _server_up(MUT_C3):
            raise unittest.SkipTest("C3 mutant not running on 23260")
        _post(REF, "/reset", {})
        _post(MUT_C3, "/reset", {})

    def test_reference_rejects_zero_user_id(self):
        status, _ = _get(REF, "/loans?userId=0")
        self.assertEqual(status, 400)

    def test_mutant_accepts_zero_user_id(self):
        status, body = _get(MUT_C3, "/loans?userId=0")
        self.assertEqual(status, 200)
        self.assertEqual(body, [])

    def test_reference_rejects_negative_book_id(self):
        status, _ = _get(REF, "/loans?bookId=-1")
        self.assertEqual(status, 400)

    def test_mutant_accepts_negative_book_id(self):
        status, body = _get(MUT_C3, "/loans?bookId=-1")
        self.assertEqual(status, 200)
        self.assertEqual(body, [])

    def test_both_agree_on_valid_filter(self):
        rs, rb = _get(REF, "/loans?userId=1")
        ms, mb = _get(MUT_C3, "/loans?userId=1")
        self.assertEqual(rs, ms)
        self.assertEqual(rb, mb)

    def test_reset_is_repeatable(self):
        for _ in range(3):
            status, _ = _post(MUT_C3, "/reset", {})
            self.assertEqual(status, 200)


class TestC3RealCorpusResultsConsistentWithStructuralScan(unittest.TestCase):
    def test_c3_full_corpus_results_match_known_totals(self):
        path = os.path.join(HERE, "c3_full_corpus_diagnosis_results.json")
        if not os.path.exists(path):
            self.skipTest("c3_full_corpus_diagnosis_results.json not generated yet")
        with open(path) as f:
            data = json.load(f)
        self.assertEqual(data["total_traces"], 100)
        self.assertEqual(data["summary"]["C3"]["DETECTED"], 37)
        self.assertEqual(data["summary"]["C3"]["STATE_NOT_REACHED"], 63)


if __name__ == "__main__":
    unittest.main()
