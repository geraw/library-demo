"""Stage 3.2 offline regressions on archived observations and temporary cache files."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from f1_prefix_evidence import F1Evidence, assess_f1_prefix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "stage1_4_cache_infrastructure/scripts"))
import replay_cache
import replay_protocol
from replay_protocol import EVALUATOR_VERSION, FAULT_IDS, SIX_STATUSES, summarize_counts, valid_result


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def identity(trace):
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()[:16]


class PrefixEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stage = ROOT / "stage3_0_replication/data"
        journal = stage / "approved_matched_replays.jsonl"
        results = [row["result"] for line in journal.read_text(encoding="utf-8").splitlines()
                   if (row := json.loads(line))["phase"] == "result"]
        pool = read(stage / "stage3_0_batch_03_d120.json")
        cls.asserted_hashes = [identity(pool[slot]) for slot in (3, 0)]
        cls.causal = [next(x for x in r["replay_diagnostics"]["faults"]["F1"] if x["pool_slot"] == 3)
                      for r in results]
        cls.positive = next(x for x in results[0]["replay_diagnostics"]["faults"]["F1"]
                            if x["pool_slot"] == 0)
        cls.incomplete = results[0]
        stage29 = ROOT / "stage2_9/data/approved_replay.jsonl"
        cls.complete = next(row["result"] for line in stage29.read_text(encoding="utf-8").splitlines()
                            if (row := json.loads(line))["phase"] == "result")
        cls.negative_archive = read(ROOT / "stage1_6_recovery/data/pilot_2.json")
        old_pool = read(ROOT / "stage1_5_fresh_populations/data/pools_fresh/pool_7.json")
        cls.negative_hash = identity(old_pool[5])

    def test_causal_f1_prefix_survives_downstream_missing_binding(self):
        self.assertEqual(self.asserted_hashes[0], "139a6b18fcf77592")
        for row in self.causal:
            self.assertEqual(row["trace_hash"], self.asserted_hashes[0])
            self.assertEqual(row["status"], "REPLAY_ERROR")
            self.assertEqual(assess_f1_prefix(row["healthy"], row["mutant"]),
                             F1Evidence((70,), False, "candidate_dependent", (70, 92, 95, 98)))

    def test_independent_positive_on_completed_replay(self):
        self.assertEqual(self.asserted_hashes[1], "054758af14803e03")
        self.assertEqual(self.positive["trace_hash"], self.asserted_hashes[1])
        result = assess_f1_prefix(self.positive["healthy"], self.positive["mutant"])
        self.assertTrue(result.confirmed_indices)
        self.assertTrue(result.replay_complete)
        self.assertEqual(result.failure_kind, "none")

    def test_recorded_shared_failure_is_not_an_f1_positive(self):
        self.assertEqual(self.negative_archive["trace_hash"], self.negative_hash)
        self.assertEqual(self.negative_hash, "6331c8e92d137905")
        observed = self.negative_archive["fault_evidence"]["F1"]
        self.assertEqual(observed["status"], "REPLAY_ERROR")
        arms = []
        for key in ("healthy", "faulty"):
            arm = observed["arms"][key]
            failure = arm["failure"]
            self.assertEqual((failure["index"], failure["placeholder"]), (59, "BOOK4"))
            self.assertEqual(failure["prior_creations"], [])
            self.assertEqual(arm["last_completed_index"], 58)
            events = [{**e, "modeled_request": {"expectedResponseCodes": e["expected_status"]}}
                      for e in arm["events"]]
            arms.append({"events": events, "outcome": "REPLAY_ERROR",
                         "failure_signature": (failure["kind"], failure["index"], failure["placeholder"])})
        self.assertEqual(assess_f1_prefix(*arms), F1Evidence((), False, "independent_replay_failure"))

    def test_http_error_alone_and_unproven_dependency_stay_unresolved(self):
        row = deepcopy(self.causal[0])
        row["mutant"]["events"][70]["actual_body"] = {"error": "unrelated rejection"}
        self.assertEqual(assess_f1_prefix(row["healthy"], row["mutant"]),
                         F1Evidence((), False, "unresolved"))
        row = deepcopy(self.causal[0])
        row["mutant"]["producer_event_indices"] = []
        self.assertEqual(assess_f1_prefix(row["healthy"], row["mutant"]),
                         F1Evidence((70,), False, "unresolved"))

    def test_repeated_assessment_does_not_mutate_archive(self):
        row = deepcopy(self.causal[0])
        a = assess_f1_prefix(row["healthy"], row["mutant"])
        self.assertEqual(a, assess_f1_prefix(row["healthy"], row["mutant"]))
        self.assertEqual(row, self.causal[0])

    def test_positive_and_unresolved_checks_coexist(self):
        # Stage 4.52.1 Part 6: `self.incomplete` is a FROZEN historical replay result (archived in
        # stage3_0_replication/data/approved_matched_replays.jsonl), stamped with whatever
        # EVALUATOR_VERSION was live when it was captured ("v4_14fault_plus_b3_evidence_2"). This
        # test's purpose is to validate `valid_result`'s LOGIC against that archived record, not to
        # assert the archive happens to match today's live production version -- which will drift
        # every time EVALUATOR_VERSION is legitimately bumped for any reason (as Part 4's B2
        # success-gate fix just did). Pin EVALUATOR_VERSION to the archive's own stamp for the
        # duration of this check instead of editing the frozen archive file itself.
        record = self.incomplete
        self.assertEqual(record["status_by_fault"]["F1"], "DETECTED")
        self.assertEqual(record["fault_evidence"]["F1"]["trace_status_counts"]["REPLAY_ERROR"], 1)
        self.assertEqual(record["status_by_fault"]["C3"], "DETECTED")
        with patch.object(replay_protocol, "EVALUATOR_VERSION", record["fault_inventory_version"]):
            self.assertTrue(valid_result(record, record["indices"]))
            self.assertFalse(valid_result(record, record["indices"], reusable=True))

    def test_strict_cache_rejects_incomplete_and_accepts_complete(self):
        # Same archived-version pinning as above, applied to both archives (they share the same
        # frozen stamp -- confirmed by direct read) so replay_cache's own version-gated put()/get()
        # logic is exercised exactly as it was when these records were captured.
        archived_version = self.incomplete["fault_inventory_version"]
        self.assertEqual(self.complete["fault_inventory_version"], archived_version)
        # A new temporary directory is used for both cache writes and locks.
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.multiple(replay_cache, DATA_DIR=root, LOCK_DIR=root / "locks",
                                PREFLIGHT_DIR=root / "records"), \
                 patch.object(replay_protocol, "EVALUATOR_VERSION", archived_version), \
                 patch.object(replay_cache, "EVALUATOR_VERSION", archived_version):
                cache = replay_cache.ReplayCache()
                for candidate, reusable in [(self.incomplete, False), (self.complete, True)]:
                    diagnostic = candidate["replay_diagnostics"]
                    pid, idx = diagnostic["pool_id"], candidate["indices"]
                    digest = candidate["pool_content_hash"]
                    self.assertEqual(cache.put(pid, idx, archived_version, candidate, "offline-test",
                                               pool_content_hash=digest), reusable)
                    result = cache.get(pid, idx, archived_version, pool_content_hash=digest)
                    self.assertEqual(result is not None, reusable)
                    if result:
                        self.assertEqual(result["status_by_fault"], candidate["status_by_fault"])
                self.assertEqual(len(list((root / "records").glob("*.json"))), 1)

    def test_six_statuses_and_c2_remain_supported(self):
        names = {"DETECTED", "NOT_DETECTED", "NOT_APPLICABLE",
                 "NOT_EVALUATED", "REPLAY_ERROR", "ORACLE_ERROR"}
        self.assertEqual(SIX_STATUSES, names)
        self.assertEqual(len(FAULT_IDS), 15)
        for status in names:
            self.assertEqual(summarize_counts({status: 1})[0], status)
        for result in (self.complete, self.incomplete):
            self.assertEqual(set(result["status_by_fault"]), FAULT_IDS)
            self.assertEqual(result["status_by_fault"]["C2"], "NOT_APPLICABLE")


if __name__ == "__main__":
    unittest.main()
