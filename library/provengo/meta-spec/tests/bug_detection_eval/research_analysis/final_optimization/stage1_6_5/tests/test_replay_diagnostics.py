"""Offline regressions based on the Stage 1.6.3 replay logs."""

import json
import re
import sys
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

FO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FO / "full_15_fault_reassessment/scripts"))

import evaluate_selected_ensemble_v4 as v4
import evaluate_selected_ensemble as generic
from replay_diagnostics import ReplayObservation
from replay_protocol import EVIDENCE_SCHEMA_VERSION, FAULT_IDS, valid_diagnostics, valid_result

DRIVER = v4.sfa.rd
LOGS = FO.parents[1] / "reliability_logs"


def load_trace(pool, slot):
    path = FO / f"stage1_5_fresh_populations/data/pools_fresh/pool_{pool}.json"
    return json.loads(path.read_text(encoding="utf-8"))[slot]


def statuses(filename):
    text = (LOGS / filename).read_text(encoding="utf-8").split(" * Serving Flask app ")[-1]
    clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
    return [int(status) for status in re.findall(r'HTTP/1\.1" (\d+)', clean)][3:]


def responses(files, bodies=None):
    """Use recorded HTTP statuses and explicit synthetic response bodies."""
    data = [(index, status, (bodies or {}).get((arm, index), {"id": index + 1000}))
            for arm, file in enumerate(files) for index, status in enumerate(statuses(file))]
    remaining = iter(data)

    def request(*args):
        index, status, body = next(remaining)
        return DRIVER.HttpResult(status, body, json.dumps(body))

    return request, remaining


def starter(*args):
    return nullcontext(SimpleNamespace(base_url="http://offline.invalid", pid=1,
                                       startup_seconds=0, lines_drained=0))


class RecordedFailureTests(unittest.TestCase):
    def test_rejected_hold_creation_and_missing_binding_reconstruct_original_exception(self):
        trace = load_trace(2, 9)
        events = [event for event in trace if event["data"]["lib"] == "REST"]
        request, remaining = responses(["netbox_gitea_F1_pid17288_port60947.log"])
        observation = ReplayObservation()
        with patch.object(DRIVER, "http_request", side_effect=request):
            with self.assertRaisesRegex(DRIVER.UnmappedIdError, r"^Unmapped placeholder referenced: HOLD1$"):
                observation.capture(DRIVER, events, "http://offline.invalid")
        self.assertEqual(list(remaining), [])
        data = observation.data
        self.assertEqual(data["producer_event_indices"], [61])
        self.assertEqual(data["events"][61]["actual_status"], 400)
        self.assertEqual(data["consumer_event_index"], 74)
        self.assertEqual(data["last_completed_rest_index"], 73)
        self.assertEqual(data["missing_binding"], "HOLD1")
        self.assertEqual(data["exception_text"], "Unmapped placeholder referenced: HOLD1")

    def test_f1_positive_survives_later_trace_failure_without_cache_reuse(self):
        files = [
            "netbox_gitea_healthy_pid12800_port60430.log", "netbox_gitea_F1_pid17104_port63159.log",
            "netbox_gitea_healthy_pid12500_port64298.log", "netbox_gitea_F1_pid17288_port60947.log",
        ]
        request, remaining = responses(files)
        with (patch.object(DRIVER, "http_request", side_effect=request),
              patch.object(DRIVER, "reset_sut"),
              patch.object(generic, "FAULTS", {"F1": ("netbox_gitea", "F1")}),
              patch.dict(generic.H3, {"netbox_gitea": starter}),
              patch.dict(generic.F3S, {"netbox_gitea": starter}),
              patch.object(v4, "evaluate_candidate_body_faults", return_value={"per_trace": []}),
              patch.object(v4, "evaluate_candidate_state_faults_v4", return_value={"per_trace": []}),
              patch.object(v4.b456, "evaluate_candidate_b456_faults", return_value={"per_trace": []})):
            result = v4.evaluate_ensemble_full_v4([load_trace(2, 2), load_trace(2, 9)], [0, 1],
                                                  pool_id="offline-P2")
        self.assertEqual(list(remaining), [])
        self.assertEqual(result["evidence_schema_version"], EVIDENCE_SCHEMA_VERSION)
        diagnostic = result["replay_diagnostics"]
        self.assertEqual(diagnostic["pool_id"], "offline-P2")
        self.assertEqual(diagnostic["ensemble_indices"], [0, 1])
        positive, failed = diagnostic["faults"]["F1"]
        self.assertEqual(positive["trace_hash"], "8aefc7fd25115207")
        self.assertTrue(positive["independently_detected"])
        self.assertEqual(positive["confirmed_mismatch_indices"], [35, 55])
        self.assertEqual(failed["trace_hash"], "5225bd75a5b5fb4b")
        self.assertEqual(failed["healthy"]["outcome"], "COMPLETED")
        self.assertEqual(failed["mutant"]["outcome"], "REPLAY_ERROR")
        self.assertEqual(failed["status"], "REPLAY_ERROR")
        self.assertFalse(failed["independently_detected"])
        self.assertTrue(failed["ensemble_has_confirmed_detection"])
        self.assertEqual(result["status_by_fault"]["F1"], "DETECTED")
        self.assertEqual(set(result["status_by_fault"]), FAULT_IDS)
        self.assertEqual(result["status_by_fault"]["C2"], "NOT_APPLICABLE")
        self.assertTrue(valid_result(result, [0, 1]))
        self.assertTrue(valid_diagnostics(result, "offline-P2", [0, 1]))
        self.assertFalse(valid_result(result, [0, 1], reusable=True))

    def test_c3_preserves_creation_deletion_and_read_back_without_invoking_detector(self):
        files = ["featurefuzz_healthy_pid7556_port58504.log", "featurefuzz_C3_pid19476_port58587.log"]
        request, remaining = responses(files, {
            (1, 28): {"id": 515346, "title": "Earlier book"},
            (1, 36): {"id": 515346, "title": "Created book"},
            (0, 41): {"id": 1036, "title": "Created book"},
            (1, 41): {"id": 515346, "title": "Earlier book"},
        })
        original = v4.evaluate_candidate_state_faults_v4
        with (patch.object(DRIVER, "http_request", side_effect=request),
              patch.object(DRIVER, "reset_sut"),
              patch.dict(v4.sfa.HEALTHY_STARTERS, {"featurefuzz": starter}),
              patch.dict(v4.sfa.FAULTY_STARTERS, {"featurefuzz": starter}),
              patch.dict(v4.DETECTORS_V4, {"C3": unittest.mock.Mock()}),
              patch.object(v4, "evaluate_3fault_ensemble", return_value={}),
              patch.object(v4, "evaluate_candidate_body_faults", return_value={"per_trace": []}),
              patch.object(v4.b456, "evaluate_candidate_b456_faults", return_value={"per_trace": []}),
              patch.object(v4, "evaluate_candidate_state_faults_v4",
                           side_effect=lambda traces, **kwargs: original(traces, ("C3",), **kwargs))):
            result = v4.evaluate_ensemble_full_v4([load_trace(5, 5)], [0], pool_id="offline-P5")
            v4.DETECTORS_V4["C3"].assert_not_called()
        self.assertEqual(list(remaining), [])
        self.assertEqual(result["status_by_fault"]["C3"], "REPLAY_ERROR")
        self.assertTrue(valid_diagnostics(result, "offline-P5", [0]))
        self.assertFalse(valid_result(result, [0], reusable=True))
        diagnostic, = result["replay_diagnostics"]["faults"]["C3"]
        self.assertEqual(diagnostic["trace_hash"], "c3aa44d82f825fa0")
        self.assertEqual(diagnostic["mutant"]["missing_binding"], "HOLD15")
        self.assertEqual(diagnostic["mutant"]["producer_event_indices"], [53])
        self.assertEqual(diagnostic["mutant"]["consumer_event_index"], 62)
        pair = next(candidate for candidate in diagnostic["candidates"] if candidate["read_idx"] == 41)
        self.assertTrue(pair["healthy"]["earlier_creations"])
        self.assertTrue(pair["healthy"]["deletions"])
        self.assertEqual(pair["healthy"]["read_back"]["actual_body"]["title"], "Created book")
        self.assertEqual(pair["mutant"]["read_back"]["actual_status"], 200)
        self.assertEqual(pair["mutant"]["read_back"]["actual_body"]["title"], "Earlier book")
        self.assertEqual(pair["mutant"]["issued_id"], 515346)
        self.assertEqual(pair["mutant"]["prior_book_creations_with_same_id"], [28])
        diagnostic["status"] = "NOT_DETECTED"
        self.assertFalse(valid_diagnostics(result, "offline-P5", [0]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
