"""
Phase 19 regression/validity tests. Live-server tests (require reference on 23250,
C1 mutant on 23261, C2 mutant on 23262) are grouped separately, mirroring
`phase18_readiness/test_phase18_readiness.py`'s pattern exactly.
"""
import json
import os
import sys
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "phase17_sensitivity"))
sys.path.insert(0, os.path.join(HERE, "..", "phase18_readiness"))

from feasibility_gate import classify  # noqa: E402

REF = "http://127.0.0.1:23250"
MUT_C1 = "http://127.0.0.1:23261"
MUT_C2 = "http://127.0.0.1:23262"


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


@unittest.skipUnless(_server_up(REF), "reference SUT not running on 23250")
class TestC1MutantLiveSmokeTest(unittest.TestCase):
    """Live validation: a combined userId+bookId filter on the reference returns the
    AND-correct (possibly empty) intersection; the C1 mutant returns a strict superset
    whenever a loan matches only one of the two filters; both agree when only one
    filter is given."""

    @classmethod
    def setUpClass(cls):
        if not _server_up(MUT_C1):
            raise unittest.SkipTest("C1 mutant not running on 23261")
        _post(REF, "/reset", {})
        _post(MUT_C1, "/reset", {})

    def _seed(self, base):
        _, u1 = _post(base, "/users", {"name": "Alice"})
        _, u2 = _post(base, "/users", {"name": "Bob"})
        _, b1 = _post(base, "/books", {"title": "Book1"})
        _, b2 = _post(base, "/books", {"title": "Book2"})
        _post(base, "/loans", {"userId": u1["id"], "bookId": b2["id"]})
        _post(base, "/loans", {"userId": u2["id"], "bookId": b1["id"]})
        return u1["id"], b1["id"]

    def test_reference_returns_and_intersection(self):
        uid, bid = self._seed(REF)
        status, body = _get(REF, f"/loans?userId={uid}&bookId={bid}")
        self.assertEqual(status, 200)
        self.assertEqual(body, [])  # no loan matches BOTH userId=uid and bookId=bid
        _post(REF, "/reset", {})

    def test_mutant_returns_or_superset(self):
        uid, bid = self._seed(MUT_C1)
        status, body = _get(MUT_C1, f"/loans?userId={uid}&bookId={bid}")
        self.assertEqual(status, 200)
        self.assertEqual(len(body), 2)  # OR-mutant wrongly includes both partial matches
        _post(MUT_C1, "/reset", {})

    def test_both_agree_on_single_filter(self):
        uid, _ = self._seed(REF)
        rs, rb = _get(REF, f"/loans?userId={uid}")
        _post(REF, "/reset", {})
        uid2, _ = self._seed(MUT_C1)
        ms, mb = _get(MUT_C1, f"/loans?userId={uid2}")
        _post(MUT_C1, "/reset", {})
        self.assertEqual(rs, ms)
        self.assertEqual(len(rb), len(mb))

    def test_reset_is_repeatable(self):
        for _ in range(3):
            status, _ = _post(MUT_C1, "/reset", {})
            self.assertEqual(status, 200)


@unittest.skipUnless(_server_up(REF), "reference SUT not running on 23250")
class TestC2MutantLiveSmokeTest(unittest.TestCase):
    """Live validation: the reference echoes a padded title/name byte-for-byte; the
    C2 mutant strips it. Both return 201 -- the divergence is body-only."""

    @classmethod
    def setUpClass(cls):
        if not _server_up(MUT_C2):
            raise unittest.SkipTest("C2 mutant not running on 23262")
        _post(REF, "/reset", {})
        _post(MUT_C2, "/reset", {})

    def test_reference_echoes_exact_padded_title(self):
        status, body = _post(REF, "/books", {"title": " Padded"})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], " Padded")
        _post(REF, "/reset", {})

    def test_mutant_strips_padded_title(self):
        status, body = _post(MUT_C2, "/books", {"title": " Padded"})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Padded")
        _post(MUT_C2, "/reset", {})

    def test_both_agree_on_unpadded_title(self):
        rs, rb = _post(REF, "/books", {"title": "Clean"})
        _post(REF, "/reset", {})
        ms, mb = _post(MUT_C2, "/books", {"title": "Clean"})
        _post(MUT_C2, "/reset", {})
        self.assertEqual(rs, ms)
        self.assertEqual(rb["title"], mb["title"])

    def test_mutant_strips_padded_name_too(self):
        status, body = _post(MUT_C2, "/users", {"name": "Bob "})
        self.assertEqual(status, 201)
        self.assertEqual(body["name"], "Bob")
        _post(MUT_C2, "/reset", {})

    def test_reset_is_repeatable(self):
        for _ in range(3):
            status, _ = _post(MUT_C2, "/reset", {})
            self.assertEqual(status, 200)


class TestC1C2RealCorpusResultsConsistent(unittest.TestCase):
    def test_c1_c2_full_corpus_results_match_known_totals(self):
        path = os.path.join(HERE, "c1_c2_full_corpus_diagnosis_results.json")
        if not os.path.exists(path):
            self.skipTest("c1_c2_full_corpus_diagnosis_results.json not generated yet")
        with open(path) as f:
            data = json.load(f)
        self.assertEqual(data["total_traces"], 100)
        self.assertEqual(data["summary"]["C1"].get("DETECTED", 0), 0)
        self.assertEqual(data["summary"]["C1"]["TRIGGER_EXECUTED_NO_DIVERGENCE"], 41)
        self.assertEqual(data["summary"]["C1"]["STATE_NOT_REACHED"], 59)
        self.assertEqual(data["summary"]["C2"]["DETECTED"], 87)
        self.assertEqual(data["summary"]["C2"]["STATE_NOT_REACHED"], 13)


class TestPhase19RealMeasuredFeasibility(unittest.TestCase):
    """Regression-locks this phase's real, measured outcome: C1 is ALMOST_IMPOSSIBLE
    in every real pool (k=0 always); C2 is ALMOST_GUARANTEED in every real pool
    (k>=7 always, same saturation mechanism as N1); only C3 reliably reaches
    SENSITIVE_TO_SELECTION. If this ever flips, it must be from new real evidence,
    not a silent change to the formula or thresholds (both imported unmodified from
    Phase 17's own `feasibility_gate.py`)."""

    @classmethod
    def setUpClass(cls):
        path = os.path.join(HERE, "c1_c2_full_corpus_diagnosis_results.json")
        if not os.path.exists(path):
            raise unittest.SkipTest("c1_c2_full_corpus_diagnosis_results.json not generated yet")
        with open(path) as f:
            cls.data = json.load(f)

    def _per_pool_k(self, family):
        from collections import defaultdict
        k = defaultdict(int)
        for row in self.data["per_trace"]:
            if row.get(family) == "DETECTED":
                k[row["pool"]] += 1
        return [k.get(f"pool{p:02d}", 0) for p in range(1, 11)]

    def test_c1_is_almost_impossible_in_every_pool(self):
        for k in self._per_pool_k("C1"):
            self.assertEqual(k, 0)
            self.assertEqual(classify("C1", n=10, k=k).band, "ALMOST_IMPOSSIBLE")

    def test_c2_is_almost_guaranteed_in_every_pool(self):
        for k in self._per_pool_k("C2"):
            self.assertGreaterEqual(k, 6)  # k>=6 at n=10,m=5 always forces p=1.0 exactly
            self.assertEqual(classify("C2", n=10, k=k).band, "ALMOST_GUARANTEED")

    def test_neither_c1_nor_c2_ever_reaches_sensitive_band(self):
        for k in self._per_pool_k("C1") + self._per_pool_k("C2"):
            self.assertNotEqual(classify("C1", n=10, k=k).band, "SENSITIVE_TO_SELECTION")


if __name__ == "__main__":
    unittest.main()
