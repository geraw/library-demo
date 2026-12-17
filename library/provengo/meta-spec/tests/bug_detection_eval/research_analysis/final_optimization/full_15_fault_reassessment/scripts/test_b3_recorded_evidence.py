"""Offline B3 regression with the archived live positive and explicit negative controls."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from b3_deferred_repair_adapter import (
    TraceObserver, _b3_deferred_repair_detected, find_b3_deferred_repair_candidates,
)
from evaluate_selected_ensemble_v4 import evaluate_candidate_state_faults_v4
from unittest.mock import patch

DATA = Path(__file__).resolve().parents[1] / "data"


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class RecordedB3Tests(unittest.TestCase):
    def setUp(self):
        trace = read("b3_deferred_repair_candidate_trace.json")
        self.events = [e for e in trace if e["data"].get("lib") == "REST"]
        archive = read("b3_deferred_repair_chain_result.json")
        self.candidates = find_b3_deferred_repair_candidates(TraceObserver(self.events))
        self.assertEqual(len(self.candidates), 1)
        self.candidate = self.candidates[0]
        self.healthy = self.arm(archive["healthy"])
        self.mutant = self.arm(archive["faulty_B3"])

    def arm(self, data):
        self.assertEqual(len(data["log"]), len(self.events))
        result = []
        for index, entry in enumerate(data["log"]):
            value = entry["result"]
            if isinstance(value, int):
                status, body = 201, {"id": value}
            else:
                status, body = value
            result.append(SimpleNamespace(index=index, classification="replayed",
                                          detail={"actual_status": status, "actual_body": body}))
        bindings = {self.candidate["target"]: data["h1a_id"],
                    self.candidate["wrong_victim_if_faulty"]: data["h1b_id"]}
        return {"ok": True, "log": result, "id_map": bindings, "infra_error": None}

    def classify(self, healthy, faulty):
        module = "evaluate_selected_ensemble_v4.sfa._replay_with_log"
        with patch(module, side_effect=(healthy, faulty)):
            result = evaluate_candidate_state_faults_v4([self.events], fault_ids=("B3",))
        return result["per_trace"][0]["faults"]["B3"]["classification"]

    def test_archived_live_positive(self):
        self.assertEqual(self.classify(self.healthy, self.mutant), "DETECTED")

    def test_healthy_vs_healthy_negative(self):
        self.assertEqual(self.classify(self.healthy, self.healthy), "NOT_DETECTED")

    def test_failed_write_invalidates_evidence(self):
        self.mutant["log"][2].detail["actual_status"] = 400
        self.assertEqual(self.classify(self.healthy, self.mutant), "ORACLE_ERROR")

    def test_missing_binding_is_not_a_negative(self):
        self.mutant["id_map"].pop(self.candidate["target"])
        self.assertEqual(self.classify(self.healthy, self.mutant), "ORACLE_ERROR")

    def test_filtered_read_is_not_an_observation(self):
        events = deepcopy(self.events)
        events[-1]["data"]["parameters"] = {"q": "@{HOLD2}"}
        candidates = find_b3_deferred_repair_candidates(TraceObserver(events))
        self.assertIsNone(candidates[0]["read_idx"])
        with patch("evaluate_selected_ensemble_v4.sfa._replay_with_log") as replay:
            result = evaluate_candidate_state_faults_v4([events], fault_ids=("B3",))
        replay.assert_not_called()
        self.assertEqual(result["per_trace"][0]["faults"]["B3"]["classification"], "NOT_EVALUATED")

    def test_rejected_repin_does_not_exist_in_graph(self):
        events = deepcopy(self.events)
        events[19]["data"]["expectedResponseCodes"] = [400]
        self.assertEqual(find_b3_deferred_repair_candidates(TraceObserver(events)), [])

    def test_failed_replay_is_not_a_negative(self):
        self.mutant["ok"] = False
        self.assertEqual(self.classify(self.healthy, self.mutant), "REPLAY_INCOMPLETE")

    def test_unexplained_final_list_is_unresolved(self):
        self.mutant["log"][-1].detail["actual_body"] = []
        self.assertEqual(self.classify(self.healthy, self.mutant), "ORACLE_ERROR")

    def test_previous_protocol_result_is_not_reusable(self):
        from replay_protocol import EVALUATOR_VERSION, FAULT_IDS, summarize_counts, valid_result

        record = {"indices": [0], "fault_inventory_version": EVALUATOR_VERSION,
                  "status_by_fault": {}, "fault_evidence": {}}
        for fault in FAULT_IDS:
            record["status_by_fault"][fault], record["fault_evidence"][fault] = summarize_counts(
                {"NOT_APPLICABLE": 1})
        self.assertTrue(valid_result(record, [0], reusable=True))
        record["fault_inventory_version"] = "v4_14fault_plus_b3_preflight_1"
        self.assertFalse(valid_result(record, [0], reusable=True))

    def test_missing_read_body_is_not_a_negative(self):
        self.mutant["log"][-1].detail["actual_body"] = None
        self.assertIsNone(_b3_deferred_repair_detected(
            self.events, self.healthy, self.mutant, self.candidate))


if __name__ == "__main__":
    unittest.main()
