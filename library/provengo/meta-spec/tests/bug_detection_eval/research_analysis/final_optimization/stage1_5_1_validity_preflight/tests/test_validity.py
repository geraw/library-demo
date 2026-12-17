import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

FO = Path(__file__).resolve().parents[2]
for stage in ("stage1_4_1_operational_readiness", "stage1_4_cache_infrastructure",
              "full_15_fault_reassessment"):
    sys.path.insert(0, str(FO / stage / "scripts"))

import batch_runner
import cached_evaluate_v4 as wrapper
import evaluate_selected_ensemble_v4 as evaluator
import replay_cache
from replay_protocol import EVALUATOR_VERSION, EVIDENCE_SCHEMA_VERSION, FAULT_IDS, summarize_counts, valid_result
from timeout_runner import TimeoutRunResult


def record(indices=(0, 1), **changes):
    statuses = {}
    evidence = {}
    for fault in FAULT_IDS:
        counts = changes.get(fault, {"NOT_APPLICABLE": len(indices)})
        statuses[fault], evidence[fault] = summarize_counts(counts)
    return {"indices": list(indices), "fault_inventory_version": EVALUATOR_VERSION,
            "status_by_fault": statuses, "fault_evidence": evidence}


def evaluator_output(result, selection):
    indices = selection["selected_indices"]
    faults = {}
    for fault in ("F1", "C3"):
        counts = result["fault_evidence"][fault]["trace_status_counts"]
        statuses = [status for status, count in counts.items() for _ in range(count)]
        faults[fault] = [
            {"fault_id": fault, "pool_slot": slot, "ensemble_position": pos,
             "trace_hash": "synthetic", "status": status, "healthy": {}, "mutant": {}}
            for pos, (slot, status) in enumerate(zip(indices, statuses, strict=True))
        ]
    return result | {
        "evidence_schema_version": EVIDENCE_SCHEMA_VERSION,
        "replay_diagnostics": {"pool_id": selection["pool_id"],
                               "ensemble_indices": indices, "faults": faults},
    }


class ValidityTests(unittest.TestCase):
    def test_exact_15_ids_and_c2(self):
        result = record()
        self.assertEqual(set(result["status_by_fault"]),
                         {"B1", "B2", "B3", "B4", "B5", "B6", "F1", "F2", "F3",
                          "F4", "F5", "F6", "C1", "C2", "C3"})
        self.assertTrue(valid_result(result, [1, 0], reusable=True))
        self.assertFalse(valid_result(record(C2={"NOT_DETECTED": 2}), [0, 1]))

    def test_missing_extra_and_malformed_evidence(self):
        for modification in ("missing", "extra", "unknown", "missing_trace", "inconsistent"):
            with self.subTest(modification=modification):
                result = record()
                if modification == "missing":
                    del result["status_by_fault"]["B1"]
                elif modification == "extra":
                    result["status_by_fault"]["B7"] = "NOT_APPLICABLE"
                elif modification == "unknown":
                    result["fault_evidence"]["B1"]["trace_status_counts"] = {"UNKNOWN": 2}
                elif modification == "missing_trace":
                    result["fault_evidence"]["B1"]["trace_status_counts"] = {"NOT_APPLICABLE": 1}
                else:
                    result["status_by_fault"]["B1"] = "NOT_DETECTED"
                self.assertFalse(valid_result(result, [0, 1]))

    def test_all_six_statuses_and_reuse_policy(self):
        for status in ("DETECTED", "NOT_DETECTED", "NOT_APPLICABLE",
                       "REPLAY_ERROR", "ORACLE_ERROR", "NOT_EVALUATED"):
            with self.subTest(status=status):
                result = record(B1={status: 2})
                self.assertTrue(valid_result(result, [0, 1]))
                self.assertEqual(valid_result(result, [0, 1], reusable=True),
                                 status in ("DETECTED", "NOT_DETECTED", "NOT_APPLICABLE"))

    def test_live_rollup_paths_with_synthetic_trace_evidence(self):
        direct = {
            "B1": {"ensemble_status": "NOT_DETECTED", "per_trace": [
                {"trace": 0, "classification": "NOT_DETECTED"},
                {"trace": 1, "classification": "REPLAY_ERROR"}]},
            "F1": {"per_trace": [{"trace": 0, "classification": "DETECTED"},
                                 {"trace": 1, "classification": "REPLAY_ERROR"}]},
        }
        adapted = {"per_trace": [
            {"trace_index": 0, "faults": {
                "F2": {"classification": "NOT_DETECTED"}, "F5": {"classification": "REPLAY_INCOMPLETE"}}},
            {"trace_index": 1, "faults": {
                "F2": {"classification": "NOT_APPLICABLE"}, "F5": {"classification": "REPLAY_INCOMPLETE"}}},
        ]}
        state = {"per_trace": [
            {"trace_index": index, "faults": {
                "B2": {"classification": ("NOT_DETECTED", "REPLAY_INCOMPLETE")[index]},
                "F3": {"classification": "NOT_APPLICABLE"}}}
            for index in range(2)
        ]}
        with (patch.object(evaluator, "evaluate_3fault_ensemble", return_value=direct),
              patch.object(evaluator, "evaluate_candidate_body_faults", return_value=adapted),
              patch.object(evaluator, "evaluate_candidate_state_faults_v4", return_value=state),
              patch.object(evaluator.b456, "evaluate_candidate_b456_faults", side_effect=ValueError("fixture"))):
            result = evaluator.evaluate_ensemble_full_v4([None, None], [0, 1], "synthetic")
        statuses = result["status_by_fault"]
        self.assertEqual({fault: statuses[fault] for fault in ("B1", "B2", "F1", "F2", "F5", "F6", "B4", "F3", "C2")}, {
            "B1": "REPLAY_ERROR", "B2": "REPLAY_ERROR", "F1": "DETECTED", "F2": "NOT_DETECTED",
            "F5": "REPLAY_ERROR", "F6": "NOT_EVALUATED", "B4": "ORACLE_ERROR",
            "F3": "NOT_APPLICABLE", "C2": "NOT_APPLICABLE",
        })
        for fault in ("B1", "B2", "F1"):
            self.assertEqual(result["fault_evidence"][fault]["replay_failure"], "partial")
        self.assertEqual(result["fault_evidence"]["F5"]["replay_failure"], "complete")
        self.assertEqual(result["detected"], ["F1"])
        self.assertEqual(result["applicable_evaluated"], ["F1", "F2"])
        self.assertTrue(valid_result(result, [0, 1]))
        self.assertFalse(valid_result(result, [0, 1], reusable=True))


class CacheTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.multiple(
            replay_cache, DATA_DIR=root, LOCK_DIR=root / "locks", PREFLIGHT_DIR=root / "records",
            INDEX_PATH=root / "archive.json", LEGACY_CACHE_PATH=root / "legacy.json", LATER_CAMPAIGN_DIRS=[],
        ))
        self.enterContext(patch.multiple(wrapper, RUNS_DIR=root / "runs", HITMISS_LOG_PATH=root / "log.jsonl"))
        self.pool = root / "fixture.json"
        self.pool.write_text("[]", encoding="utf-8")
        self.cache = replay_cache.ReplayCache()
        self.checkpoint = root / "checkpoint.jsonl"
        self.request = {"pool_path": str(self.pool), "pool_id": "fixture", "indices": [0, 1]}

    def fake_process(self, result):
        def run(cmd, timeout_s):
            self.assertEqual(timeout_s, 600)
            selection = json.loads(Path(cmd[3]).read_text(encoding="utf-8"))
            Path(cmd[-1]).write_text(json.dumps(evaluator_output(result, selection)), encoding="utf-8")
            return TimeoutRunResult("COMPLETED", 0, 0.0)
        return run

    def test_miss_then_hit_from_new_cache_instance(self):
        with patch.object(wrapper, "run_with_timeout", side_effect=self.fake_process(record())) as launch:
            miss = wrapper.evaluate_with_cache(self.cache, **self.request)
            hit = wrapper.evaluate_with_cache(replay_cache.ReplayCache(), **self.request)
        self.assertEqual(launch.call_count, 1)
        self.assertEqual(miss["outcome"], "COMPLETED")
        self.assertTrue(hit["cache_hit"])
        self.assertEqual(hit["fault_evidence"], miss["fault_evidence"])
        self.assertEqual(hit["status_by_fault"], miss["status_by_fault"])

    def test_wrong_pool_hash_and_version_are_misses(self):
        h = wrapper.pool_content_hash(self.pool)
        key = replay_cache.canonical_key("fixture", [0, 1], EVALUATOR_VERSION)
        self.assertTrue(self.cache.put("fixture", [0, 1], EVALUATOR_VERSION, record(), "test", h))
        self.assertIsNone(self.cache.get("fixture", [0, 1], "v4_14fault_plus_b3", pool_content_hash=h))
        self.assertIsNone(self.cache.get("fixture", [0, 1], EVALUATOR_VERSION, pool_content_hash="wrong"))
        path = self.cache._record_path(key, h)
        original = json.loads(path.read_text(encoding="utf-8"))
        for fields in ({"pool_content_hash": "wrong"}, {"fault_inventory_version": "v4_14fault_plus_b3"},
                       {"status_by_fault": {"C2": "NOT_APPLICABLE"}},
                       {"evidence_schema_version": "unknown"}):
            with self.subTest(fields=fields):
                path.write_text(json.dumps(original | fields), encoding="utf-8")
                self.assertIsNone(self.cache.get("fixture", [0, 1], EVALUATOR_VERSION, pool_content_hash=h))

    def test_incomplete_output_never_becomes_hit(self):
        partial = record(B1={"DETECTED": 1, "REPLAY_ERROR": 1})
        with patch.object(wrapper, "run_with_timeout", side_effect=self.fake_process(partial)) as launch:
            for _ in range(2):
                result = wrapper.evaluate_with_cache(self.cache, **self.request)
                self.assertEqual(result["outcome"], "UNRESOLVED")
                self.assertEqual(result["status_by_fault"]["B1"], "DETECTED")
        self.assertEqual(launch.call_count, 2)

    def test_resume_validates_cache_and_pool_contents(self):
        manifest = [self.request]
        with patch.object(wrapper, "run_with_timeout", side_effect=self.fake_process(record())) as launch:
            self.assertEqual(batch_runner.run_batch(manifest, self.checkpoint, self.cache)["processed_this_run"], 1)
            self.assertEqual(batch_runner.run_batch(manifest, self.checkpoint, self.cache)["skipped_already_done"], 1)
            self.pool.write_text("[ ]", encoding="utf-8")
            self.assertEqual(batch_runner.run_batch(manifest, self.checkpoint, self.cache)["processed_this_run"], 1)
        self.assertEqual(launch.call_count, 2)

    def test_wrong_version_subprocess_output_is_rejected(self):
        legacy = record() | {"fault_inventory_version": "v4_14fault_plus_b3"}
        with patch.object(wrapper, "run_with_timeout", side_effect=self.fake_process(legacy)):
            result = wrapper.evaluate_with_cache(self.cache, **self.request)
        self.assertEqual(result["outcome"], "INCOMPLETE_RECORD")

    def test_new_output_missing_diagnostics_is_rejected(self):
        def run(cmd, timeout_s):
            Path(cmd[-1]).write_text(json.dumps(record()), encoding="utf-8")
            return TimeoutRunResult("COMPLETED", 0, 0.0)

        with patch.object(wrapper, "run_with_timeout", side_effect=run):
            result = wrapper.evaluate_with_cache(self.cache, **self.request)
        self.assertEqual(result["outcome"], "INCOMPLETE_RECORD")
        self.assertEqual(result["raw"], record())

    def test_legacy_complete_cache_hit_keeps_original_evidence(self):
        digest = wrapper.pool_content_hash(self.pool)
        self.assertTrue(self.cache.put("fixture", [0, 1], EVALUATOR_VERSION, record(), "legacy", digest))
        with patch.object(wrapper, "run_with_timeout") as run:
            hit = wrapper.evaluate_with_cache(self.cache, **self.request)
        run.assert_not_called()
        self.assertTrue(hit["cache_hit"])
        self.assertNotIn("evidence_schema_version", hit)

    def test_resume_with_missing_cache_record_replays(self):
        manifest = [self.request]
        with patch.object(wrapper, "run_with_timeout", side_effect=self.fake_process(record())) as launch:
            batch_runner.run_batch(manifest, self.checkpoint, self.cache)
            key = replay_cache.canonical_key("fixture", [0, 1], EVALUATOR_VERSION)
            self.cache._record_path(key, wrapper.pool_content_hash(self.pool)).unlink()
            resumed = batch_runner.run_batch(manifest, self.checkpoint, self.cache)
        self.assertEqual(resumed["processed_this_run"], 1)
        self.assertEqual(launch.call_count, 2)

    def test_real_subprocess_with_synthetic_output(self):
        from timeout_runner import run_with_timeout

        def run(cmd, timeout_s):
            return run_with_timeout([cmd[0], "-B", *cmd[1:]], timeout_s=timeout_s)

        with (patch.object(wrapper, "EVALUATOR_SCRIPT", str(Path(__file__).resolve())),
              patch.object(wrapper, "PYTHON_EXE", sys.executable),
              patch.object(wrapper, "run_with_timeout", side_effect=run) as launch):
            miss = wrapper.evaluate_with_cache(self.cache, **self.request, label="synthetic-fixture")
            hit = wrapper.evaluate_with_cache(self.cache, **self.request, label="synthetic-fixture")
        self.assertEqual(miss["outcome"], "COMPLETED")
        self.assertTrue(hit["cache_hit"])
        self.assertEqual(launch.call_count, 1)


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[3] == "synthetic-fixture":
        selection = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        Path(sys.argv[4]).write_text(
            json.dumps(evaluator_output(record(selection["selected_indices"]), selection)), encoding="utf-8"
        )
    else:
        unittest.main(verbosity=2)
