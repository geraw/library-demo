"""Offline tests against the original Stage 2.7 archived ledgers."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

from c3_prefix_evidence import confirmed_c3_prefixes


JOURNAL = Path(__file__).resolve().parents[2] / "stage2_7_real_replay/data/attempts.jsonl"


class PrefixEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {}
        for line in JOURNAL.read_text(encoding="utf-8").splitlines():
            attempt = json.loads(line)
            if attempt["phase"] != "end" or attempt["j"] not in (1, 3):
                continue
            for row in attempt["result"]["replay_diagnostics"]["faults"]["C3"]:
                if row["status"] == "REPLAY_ERROR":
                    cls.rows[attempt["j"], row["pool_slot"]] = row

    def test_three_archived_positives(self):
        for key, expected in {(1, 0): (25, 40, 41), (3, 1): (19, 26, 32),
                              (3, 3): (10, 11, 13)}.items():
            with self.subTest(trace=key):
                row = self.rows[key]
                witnesses = confirmed_c3_prefixes(row)
                self.assertEqual(len(witnesses), 1)
                witness = witnesses[0]
                self.assertEqual(tuple(witness[k] for k in
                                       ("prior_create_idx", "create_idx", "read_idx")), expected)

    def test_missing_body_does_not_create_evidence(self):
        row = deepcopy(self.rows[1, 0])
        row["mutant"]["events"][41]["actual_body"] = None
        self.assertEqual(confirmed_c3_prefixes(row), [])

    def test_wrong_request_binding_does_not_create_evidence(self):
        row = deepcopy(self.rows[1, 0])
        row["mutant"]["events"][41]["url"] = "http://127.0.0.1/books/123"
        self.assertEqual(confirmed_c3_prefixes(row), [])

    def test_free_id_reuse_does_not_create_evidence(self):
        row = deepcopy(self.rows[1, 0])
        row["mutant"]["events"][36]["actual_status"] = 200
        self.assertEqual(confirmed_c3_prefixes(row), [])

    def test_projection_rows_do_not_duplicate_evidence_or_change_outcome(self):
        row = deepcopy(self.rows[1, 0])
        row["candidates"] *= 2
        original = deepcopy(row)
        self.assertEqual(len(confirmed_c3_prefixes(row)), 1)
        self.assertEqual(row, original)


if __name__ == "__main__":
    unittest.main()
