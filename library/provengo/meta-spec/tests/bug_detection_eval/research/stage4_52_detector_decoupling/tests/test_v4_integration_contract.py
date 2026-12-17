"""Stage 4.52.1 Part 5: focused, offline integration tests for the production V4 evaluation
path's six-status contract, cache-key versioning, and C2/fault-ID invariants. No real SUT is
launched here -- only `replay_protocol.py`'s and `replay_cache.py`'s own real functions, called
directly with constructed test-double records, per Part 5's "use existing fixtures and
controlled offline test doubles where possible."""
import sys
import tempfile
import unittest
from pathlib import Path

STAGE14 = Path(__file__).resolve().parents[3] / "research_analysis" / "final_optimization" / "stage1_4_cache_infrastructure" / "scripts"
sys.path.insert(0, str(STAGE14))

import replay_protocol as rp  # noqa: E402


def make_detail(counts):
    status, detail = rp.summarize_counts(counts)
    return status, detail


def make_record(indices, per_fault_counts, fault_inventory_version=None):
    fiv = fault_inventory_version or rp.EVALUATOR_VERSION
    statuses, evidence = {}, {}
    for fault in rp.FAULT_IDS:
        counts = per_fault_counts.get(fault, {"NOT_APPLICABLE": len(indices)})
        status, detail = make_detail(counts)
        statuses[fault] = status
        evidence[fault] = detail
    return {
        "fault_inventory_version": fiv,
        "evidence_schema_version": rp.EVIDENCE_SCHEMA_VERSION,
        "indices": sorted(indices),
        "status_by_fault": statuses,
        "fault_evidence": evidence,
    }


class SixStatusContractTests(unittest.TestCase):
    def test_all_six_statuses_individually_derivable(self):
        n = 3
        cases = {
            "DETECTED": {"DETECTED": 1, "NOT_DETECTED": 1, "NOT_APPLICABLE": 1},
            "ORACLE_ERROR": {"ORACLE_ERROR": 1, "NOT_APPLICABLE": 2},
            "REPLAY_ERROR": {"REPLAY_ERROR": 1, "NOT_APPLICABLE": 2},
            "NOT_EVALUATED": {"NOT_EVALUATED": 1, "NOT_APPLICABLE": 2},
            "NOT_DETECTED": {"NOT_DETECTED": 1, "NOT_APPLICABLE": 2},
            "NOT_APPLICABLE": {"NOT_APPLICABLE": n},
        }
        for expected_status, counts in cases.items():
            status, _ = make_detail(counts)
            self.assertEqual(status, expected_status, counts)

    def test_detected_beats_every_other_status(self):
        counts = {"DETECTED": 1, "ORACLE_ERROR": 1, "REPLAY_ERROR": 1, "NOT_EVALUATED": 1, "NOT_DETECTED": 1}
        status, _ = make_detail(counts)
        self.assertEqual(status, "DETECTED")

    def test_missing_evidence_never_silently_becomes_negative(self):
        # NOT_EVALUATED present, no DETECTED/ORACLE/REPLAY -- must not collapse to NOT_DETECTED.
        status, _ = make_detail({"NOT_EVALUATED": 1, "NOT_DETECTED": 1})
        self.assertEqual(status, "NOT_EVALUATED")


class FaultIdAndC2InvariantTests(unittest.TestCase):
    def test_all_15_fault_ids_required(self):
        record = make_record([0, 1], {})
        self.assertTrue(rp.valid_result(record, [0, 1]))
        incomplete = dict(record)
        incomplete["status_by_fault"] = {k: v for k, v in record["status_by_fault"].items() if k != "F6"}
        self.assertFalse(rp.valid_result(incomplete, [0, 1]))

    def test_c2_must_be_not_applicable(self):
        record = make_record([0, 1], {"C2": {"DETECTED": 1, "NOT_APPLICABLE": 1}})
        self.assertFalse(rp.valid_result(record, [0, 1]))

    def test_c2_not_applicable_accepted(self):
        record = make_record([0, 1], {})
        self.assertEqual(record["status_by_fault"]["C2"], "NOT_APPLICABLE")
        self.assertTrue(rp.valid_result(record, [0, 1]))


class ReusabilityGateTests(unittest.TestCase):
    def test_unresolved_status_blocks_reusable_caching(self):
        record = make_record([0, 1, 2], {"B2": {"REPLAY_ERROR": 1, "NOT_APPLICABLE": 2}})
        self.assertTrue(rp.valid_result(record, [0, 1, 2], reusable=False))
        self.assertFalse(rp.valid_result(record, [0, 1, 2], reusable=True))

    def test_fully_resolved_record_is_reusable(self):
        record = make_record([0, 1, 2], {"B2": {"DETECTED": 1, "NOT_DETECTED": 2}})
        self.assertTrue(rp.valid_result(record, [0, 1, 2], reusable=True))

    def test_wrong_evaluator_version_is_never_valid(self):
        record = make_record([0, 1], {}, fault_inventory_version="some_old_version")
        self.assertFalse(rp.valid_result(record, [0, 1]))


class CacheKeyVersioningTests(unittest.TestCase):
    def test_canonical_key_changes_with_evaluator_version(self):
        sys.path.insert(0, str(STAGE14))
        import replay_cache as rc
        old_key = rc.canonical_key("pool_x", [0, 1], "v4_14fault_plus_b3_evidence_2")
        new_key = rc.canonical_key("pool_x", [0, 1], rp.EVALUATOR_VERSION)
        self.assertNotEqual(old_key, new_key, "a legacy ungated-B2 key must never collide with the current key")

    def test_get_never_hits_for_mismatched_version(self):
        sys.path.insert(0, str(STAGE14))
        import replay_cache as rc
        with tempfile.TemporaryDirectory():
            cache = rc.ReplayCache()
            # No pool_content_hash supplied for a stale version -> get() must short-circuit to a miss
            # without even attempting a lookup (see replay_cache.py's `get()`: the on-disk record
            # path is only consulted `if fault_inventory_version == EVALUATOR_VERSION`).
            result = cache.get("pool_x", [0, 1], "v4_14fault_plus_b3_evidence_2", pool_content_hash="deadbeef")
            self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
