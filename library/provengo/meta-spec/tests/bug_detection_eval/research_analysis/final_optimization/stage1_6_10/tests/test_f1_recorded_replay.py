"""Offline replay of historical HTTP statuses and actually issued IDs."""

import ast
import json
import re
import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch

FO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FO / "full_15_fault_reassessment/scripts"))

import evaluate_selected_ensemble_v4 as v4
import evaluate_selected_ensemble as generic
from replay_diagnostics import ReplayObservation
from replay_protocol import summarize_counts

DRIVER = v4.sfa.rd
LOGS = FO.parents[1] / "reliability_logs"
REQUEST = re.compile(r'"(GET|POST|DELETE) (\S+) HTTP/1\.1" (\d+)')
CREATED = re.compile(r"_archive_library:Added new (\w+): (\{.*\})")


@dataclass
class RecordedRequest:
    method: str
    target: str
    status: int
    created: dict | None


def read_requests(name):
    text = (LOGS / name).read_text(encoding="utf-8").rsplit(" * Serving Flask app ", 1)[-1]
    created = None
    requests = []
    for line in re.sub(r"\x1b\[[0-9;]*m", "", text).splitlines():
        if match := CREATED.search(line):
            assert created is None
            created = ast.literal_eval(match[2])
        if match := REQUEST.search(line):
            status = int(match[3])
            assert (created is not None) == (match[1] == "POST" and status == 201)
            requests.append(RecordedRequest(match[1], match[2], status, created))
            created = None
    assert [(r.method, r.target, r.status) for r in requests[:3]] == [
        ("GET", "/users", 200), ("POST", "/reset", 200), ("GET", "/users", 200)
    ]
    return requests[3:]


def read_trace(pool, slot):
    path = FO / f"stage1_5_fresh_populations/data/pools_fresh/pool_{pool}.json"
    return json.loads(path.read_text(encoding="utf-8"))[slot]


class RecordedF1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p2 = cls.fixture(2, 9, "12500_port64298", "17288_port60947")
        cls.p5 = cls.fixture(5, 8, "13704_port53161", "24100_port54160")
        cls.positive = cls.fixture(2, 2, "12800_port60430", "17104_port63159")
        cls.negative = cls.fixture(2, 0, "2024_port60353", "23816_port60392")

    @staticmethod
    def fixture(pool, slot, healthy, mutant):
        return (read_trace(pool, slot), read_requests(f"netbox_gitea_healthy_pid{healthy}.log"),
                read_requests(f"netbox_gitea_F1_pid{mutant}.log"))

    def run_arm(self, trace, requests):
        events = [event for event in trace if event.get("data", {}).get("lib") == "REST"]
        observation = ReplayObservation()
        cursor = iter(requests)

        def offline_request(method, url, body):
            request = next(cursor)
            path = urlsplit(url)
            target = path.path + ("?" + path.query if path.query else "")
            self.assertEqual((method, target), (request.method, request.target))
            if request.created and target in ("/loans", "/holds"):
                self.assertEqual(body, {key: request.created[key] for key in ("userId", "bookId")})
            # Only successful creation bodies are reconstructed from application
            # logs. Error/GET bodies were not available and remain absent.
            return DRIVER.HttpResult(request.status, request.created, "")

        error = None
        with patch.object(DRIVER, "http_request", side_effect=offline_request):
            try:
                _, bindings, checks = observation.capture(DRIVER, events, "http://offline.invalid")
            except DRIVER.UnmappedIdError as caught:
                error = caught
                bindings, checks = caught.partial_id_map, caught.partial_checks
        self.assertEqual(list(cursor), [])
        return ({"ok": error is None, "mismatch_indices": [c.index for c in checks if c.match is False]},
                observation.data, error, bindings)

    def test_p2_mutant_cascade_rejects_hold_before_consumer(self):
        trace, _, mutant = self.p2
        arm, data, error, bindings = self.run_arm(trace, mutant)
        self.assertFalse(arm["ok"])
        self.assertEqual([mutant[i].status for i in (25, 28, 61)], [400, 200, 400])
        self.assertEqual(mutant[28].target, "/books/838005")
        self.assertEqual(str(error), "Unmapped placeholder referenced: HOLD1")
        self.assertNotIn("HOLD1", bindings)
        self.assertEqual((data["producer_event_indices"], data["consumer_event_index"]), ([61], 74))
        self.assertEqual(data["last_completed_rest_index"], 73)

    def test_p5_mutant_cascade_rejects_hold_before_consumer(self):
        trace, _, mutant = self.p5
        arm, data, error, bindings = self.run_arm(trace, mutant)
        self.assertFalse(arm["ok"])
        self.assertEqual([mutant[i].status for i in (37, 46, 58)], [400, 200, 400])
        self.assertEqual(mutant[46].target, "/users/542132")
        self.assertEqual(str(error), "Unmapped placeholder referenced: HOLD3")
        self.assertNotIn("HOLD3", bindings)
        self.assertEqual((data["producer_event_indices"], data["consumer_event_index"]), ([58], 73))
        self.assertEqual(data["last_completed_rest_index"], 72)

    def test_both_healthy_arms_use_their_actual_issued_hold_ids(self):
        for fixture, key, issued, producer, consumer in (
            (self.p2, "HOLD1", 106002, 61, 74), (self.p5, "HOLD3", 826351, 58, 73)
        ):
            with self.subTest(key=key):
                trace, healthy, _ = fixture
                arm, data, error, bindings = self.run_arm(trace, healthy)
                self.assertTrue(arm["ok"])
                self.assertIsNone(error)
                self.assertEqual(bindings[key], issued)
                self.assertEqual(data["events"][producer]["captured_id_mapping"], {key: issued})
                self.assertEqual(data["events"][consumer]["url"], f"http://offline.invalid/holds?q={issued}")
                self.assertEqual(data["events"][consumer]["actual_status"], 200)

    def test_partial_400_is_a_logged_mismatch_and_preserves_exception(self):
        for fixture, producer, key in ((self.p2, 61, "HOLD1"), (self.p5, 58, "HOLD3")):
            with self.subTest(key=key):
                trace, _, mutant = fixture
                arm, data, error, _ = self.run_arm(trace, mutant)
                response = data["events"][producer]
                self.assertEqual(response["actual_status"], 400)
                self.assertIsNone(response["infra_error"])
                self.assertNotIn("captured_id_mapping", response)
                self.assertIn(producer, arm["mismatch_indices"])
                self.assertEqual(data["exception_type"], "UnmappedIdError")
                self.assertEqual(data["exception_text"], str(error))
                self.assertEqual(len(error.partial_log), len(mutant))
                self.assertEqual(len(error.partial_checks), len(mutant))

    def run_frozen_detector(self, fixtures):
        arms = [self.run_arm(trace, requests)[0]
                for trace, healthy, mutant in fixtures for requests in (healthy, mutant)]
        with (patch.object(generic, "FAULTS", {"F1": ("netbox_gitea", "F1")}),
              patch.object(generic, "replay_full", side_effect=arms)):
            return generic.evaluate_3fault_ensemble([fixture[0] for fixture in fixtures])["F1"]

    def test_aborted_arms_neither_detect_nor_count_as_negatives(self):
        out = self.run_frozen_detector([self.p2, self.p5])
        self.assertEqual([row["classification"] for row in out["per_trace"]], ["REPLAY_ERROR"] * 2)
        self.assertEqual(out["ensemble_status"], "REPLAY_ERROR")

    def test_complete_recorded_positive_and_negative_remain_distinct(self):
        out = self.run_frozen_detector([self.positive, self.negative])
        self.assertEqual([row["classification"] for row in out["per_trace"]], ["DETECTED", "NOT_DETECTED"])
        h, m = (self.run_arm(self.positive[0], requests)[0] for requests in self.positive[1:])
        self.assertEqual(set(m["mismatch_indices"]) - set(h["mismatch_indices"]), {35, 55})

    def test_positive_survives_partial_failure_but_negative_does_not_erase_it(self):
        for complete, expected in ((self.positive, "DETECTED"), (self.negative, "REPLAY_ERROR")):
            with self.subTest(expected=expected):
                raw = self.run_frozen_detector([complete, self.p2])
                counts = {}
                for row in raw["per_trace"]:
                    flag = row["classification"]
                    counts[flag] = counts.get(flag, 0) + 1
                status, evidence = summarize_counts(counts)
                self.assertEqual(status, expected)
                self.assertEqual(evidence["replay_failure"], "partial")


if __name__ == "__main__":
    unittest.main(verbosity=2)
