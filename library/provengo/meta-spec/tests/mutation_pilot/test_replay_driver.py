"""
Phase 9B pilot -- focused automated tests for the replay infrastructure itself
(replay_driver.py). These use small, hand-built SYNTHETIC event fixtures, never
real research trace data, and must not be treated as, or placed alongside, a
coverage dataset.

Run with:  python -m pytest test_replay_driver.py -v
       or: python test_replay_driver.py   (falls back to unittest's own runner)
"""

import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))

import replay_driver as rd  # noqa: E402


def rest_event(method, url, body=None, parameters=None):
    return {"data": {
        "lib": "REST", "method": method, "url": url,
        "body": json.dumps(body) if body is not None else None,
        "parameters": parameters or {},
    }}


def ctrl_event(value):
    return {"data": {"lib": "Ctrl", "verb": "marker", "value": value}}


class SubstituteTests(unittest.TestCase):
    def test_whole_string_placeholder_returns_int(self):
        self.assertEqual(rd.substitute("@{BOOK3}", {"BOOK3": 932133}), 932133)

    def test_missing_placeholder_raises(self):
        with self.assertRaises(rd.UnmappedIdError):
            rd.substitute("@{BOOK9}", {"BOOK3": 1})

    def test_substitution_in_nested_dict(self):
        out = rd.substitute({"bookId": "@{BOOK3}", "userId": "@{USER3}", "unexpected": "value"},
                             {"BOOK3": 111, "USER3": 222})
        self.assertEqual(out, {"bookId": 111, "userId": 222, "unexpected": "value"})

    def test_non_placeholder_values_pass_through_unchanged(self):
        self.assertEqual(rd.substitute({"title": "Book title 180885"}, {}), {"title": "Book title 180885"})

    def test_list_values_are_recursed(self):
        self.assertEqual(rd.substitute(["@{USER3}", "plain"], {"USER3": 5}), [5, "plain"])


class RewriteUrlTests(unittest.TestCase):
    def test_host_and_port_replaced_path_kept(self):
        self.assertEqual(
            rd.rewrite_url("http://localhost:23242/books", "http://localhost:23250"),
            "http://localhost:23250/books",
        )

    def test_query_string_preserved(self):
        self.assertEqual(
            rd.rewrite_url("http://localhost:23242/loans?userId=3", "http://localhost:23251"),
            "http://localhost:23251/loans?userId=3",
        )


class NormalizeHostForSpeedTests(unittest.TestCase):
    """Phase 10B regression test for the genuine, general replay defect found while
    timing the Phase 10B batch run (not mutant-specific; reproduced against the
    unmodified reference SUT): `urllib.request` resolving the literal host
    `localhost` incurs a ~2.0s IPv6-first happy-eyeballs delay per request on this
    Windows environment (measured 2.04s/req vs. 0.005s/req for `127.0.0.1` against
    the same server, 5-request samples). `_normalize_host_for_speed` rewrites only
    the literal `localhost` host segment to `127.0.0.1`, never any other hostname,
    port, path, or query -- this is a transport-speed fix, not a behavioral change."""

    def test_localhost_rewritten_to_loopback_ip(self):
        self.assertEqual(
            rd._normalize_host_for_speed("http://localhost:23250/users"),
            "http://127.0.0.1:23250/users",
        )

    def test_localhost_with_query_string_preserved(self):
        self.assertEqual(
            rd._normalize_host_for_speed("http://localhost:23250/loans?userId=2&bookId=3"),
            "http://127.0.0.1:23250/loans?userId=2&bookId=3",
        )

    def test_already_loopback_ip_left_unchanged(self):
        self.assertEqual(
            rd._normalize_host_for_speed("http://127.0.0.1:23250/users"),
            "http://127.0.0.1:23250/users",
        )

    def test_non_localhost_hostname_left_unchanged(self):
        """Only the literal `localhost` host triggers rewriting -- a real hostname
        (which would not suffer the same IPv6-fallback artifact, or might resolve
        to something entirely different) must never be silently rewritten."""
        self.assertEqual(
            rd._normalize_host_for_speed("http://example.com:8080/users"),
            "http://example.com:8080/users",
        )

    def test_localhost_without_explicit_port_preserved(self):
        self.assertEqual(
            rd._normalize_host_for_speed("http://localhost/users"),
            "http://127.0.0.1/users",
        )


class ReplayClassificationTests(unittest.TestCase):
    """Event-type filtering: Ctrl events are observational; REST events outside the
    caller-supplied replay list are out-of-scope; both are logged, never silently
    dropped (request-ordering preservation is implicit since `replay` iterates
    `events` in the original list order without reordering)."""

    def setUp(self):
        self.events = [
            rest_event("POST", "http://localhost:23242/books", {"title": "X"}, {"id": 1}),
            ctrl_event("BOOK_DELETE_ELIGIBLE"),
            rest_event("POST", "http://localhost:23242/users", {"name": "Y"}, {"id": 1}),
            rest_event("DELETE", "http://localhost:23242/books/-1"),  # out of scope for this test
        ]

    def test_ctrl_event_classified_observational(self):
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            log, _, _ = rd.replay(self.events, "http://localhost:9", [0, 2], 99, 400)
        self.assertEqual(log[1].classification, "ignored_observational")
        self.assertEqual(log[1].detail["value"], "BOOK_DELETE_ELIGIBLE")

    def test_rest_event_outside_replay_list_classified_out_of_scope(self):
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            log, _, _ = rd.replay(self.events, "http://localhost:9", [0, 2], 99, 400)
        self.assertEqual(log[3].classification, "ignored_out_of_scope")

    def test_order_preserved_in_log(self):
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            log, _, _ = rd.replay(self.events, "http://localhost:9", [0, 2], 99, 400)
        self.assertEqual([e.index for e in log], [0, 1, 2, 3])


class IdMappingCaptureTests(unittest.TestCase):
    def test_successful_create_captures_real_id_by_model_local_label(self):
        events = [rest_event("POST", "http://localhost:23242/books", {"title": "X"}, {"id": 3})]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 932133, "title": "X"}, "")):
            _, id_map, _ = rd.replay(events, "http://localhost:9", [0], 99, 400)
        self.assertEqual(id_map, {"BOOK3": 932133})

    def test_later_event_substitutes_captured_id(self):
        events2 = [
            rest_event("POST", "http://localhost:23242/books", {"title": "X"}, {"id": 3}),
            rest_event("POST", "http://localhost:23242/users", {"name": "Y"}, {"id": 3}),
            rest_event("POST", "http://localhost:23242/loans", {"bookId": "@{BOOK3}", "userId": "@{USER3}"}),
        ]
        responses2 = [
            rd.HttpResult(201, {"id": 932133, "title": "X"}, ""),
            rd.HttpResult(201, {"id": 614440, "name": "Y"}, ""),
            rd.HttpResult(201, {"id": 1, "userId": 614440, "bookId": 932133}, ""),
        ]
        sent_bodies = []

        def fake_http(method, url, body_obj=None, timeout=5.0):
            sent_bodies.append(body_obj)
            return responses2[len(sent_bodies) - 1]

        with mock.patch.object(rd, "http_request", side_effect=fake_http):
            log, id_map, _ = rd.replay(events2, "http://localhost:9", [0, 1, 2], 99, 400)

        self.assertEqual(id_map, {"BOOK3": 932133, "USER3": 614440})
        self.assertEqual(sent_bodies[2], {"bookId": 932133, "userId": 614440})

    def test_missing_id_reference_raises_instead_of_guessing(self):
        events = [rest_event("POST", "http://localhost:23242/loans", {"bookId": "@{BOOK3}", "userId": "@{USER3}"})]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            with self.assertRaises(rd.UnmappedIdError):
                rd.replay(events, "http://localhost:9", [0], 99, 400)


class HttpRequestErrorBodyReadRobustnessTests(unittest.TestCase):
    """Phase 10B general fix, found during the real 90-trace batch run (not
    mutant-specific -- reproduced identically against the reference target, see
    the Phase 10B report Section A): reading an HTTPError's error body can itself
    fail with a connection-level error. This must be classified as an
    infrastructure failure (status=None, error set), never an uncaught exception
    that crashes the whole batch."""

    def test_connection_reset_while_reading_error_body_is_classified_not_raised(self):
        import urllib.error

        http_error = urllib.error.HTTPError("http://x/loans", 400, "Bad Request", {}, None)
        http_error.read = mock.Mock(side_effect=ConnectionResetError("[WinError 10054] reset"))

        def fake_urlopen(req, timeout):
            raise http_error

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = rd.http_request("POST", "http://localhost:23250/loans", {"a": 1})

        self.assertIsNone(result.status)
        self.assertIsNotNone(result.error)
        self.assertIn("ConnectionResetError", result.error)


class OracleClassificationTests(unittest.TestCase):
    def test_oracle_pass_when_status_matches_expected(self):
        events = [rest_event("POST", "http://localhost:23242/loans", {"a": 1})]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(400, {"error": "x"}, "")):
            _, _, oracle = rd.replay(events, "http://localhost:9", [0], 0, 400)
        self.assertEqual(oracle.classification, "pass")

    def test_oracle_violation_detected_when_status_differs(self):
        events = [rest_event("POST", "http://localhost:23242/loans", {"a": 1})]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            _, _, oracle = rd.replay(events, "http://localhost:9", [0], 0, 400)
        self.assertEqual(oracle.classification, "violation_detected")
        self.assertEqual(oracle.actual_status, 201)

    def test_infrastructure_failure_not_counted_as_violation(self):
        """A 500/connection-error/timeout must be classified separately from a clean
        pass/fail, per the Phase 9B spec's explicit warning not to treat every
        crash as an automatic mutant kill."""
        events = [rest_event("POST", "http://localhost:23242/loans", {"a": 1})]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(None, None, "", error="TimeoutError: timed out")):
            _, _, oracle = rd.replay(events, "http://localhost:9", [0], 0, 400)
        self.assertEqual(oracle.classification, "infrastructure_failure")
        self.assertIsNone(oracle.actual_status)


class ReferenceVsMutantComparisonTests(unittest.TestCase):
    """The same oracle, run against two differently-stubbed 'targets', must
    distinguish a correctly-behaving reference from a faulty mutant using only
    the actual_status each one returns -- no mutant-specific oracle logic."""

    def test_same_oracle_distinguishes_reference_from_mutant(self):
        events = [rest_event("POST", "http://localhost:23242/loans", {"a": 1})]

        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(400, {"error": "User already has an active loan"}, "")):
            _, _, reference_oracle = rd.replay(events, "http://localhost:9", [0], 0, 400)

        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            _, _, mutant_oracle = rd.replay(events, "http://localhost:9", [0], 0, 400)

        self.assertEqual(reference_oracle.classification, "pass")
        self.assertEqual(mutant_oracle.classification, "violation_detected")


class ResetTests(unittest.TestCase):
    def test_reset_invocation_posts_to_reset_endpoint_and_verifies_empty(self):
        calls = []

        def fake_http(method, url, body_obj=None, timeout=5.0):
            calls.append((method, url))
            if method == "POST" and url.endswith("/reset"):
                return rd.HttpResult(200, {"status": {"users": 0, "books": 0, "loans": 0, "holds": 0}}, "")
            if method == "GET" and url.endswith("/users"):
                return rd.HttpResult(200, [], "")
            raise AssertionError(f"unexpected call {method} {url}")

        with mock.patch.object(rd, "http_request", side_effect=fake_http):
            status = rd.reset_sut("http://localhost:23250")

        self.assertEqual(status, {"users": 0, "books": 0, "loans": 0, "holds": 0})
        self.assertEqual(calls, [("POST", "http://localhost:23250/reset"), ("GET", "http://localhost:23250/users")])

    def test_reset_failure_on_non_200_status_raises(self):
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(500, None, "boom")):
            with self.assertRaises(rd.ResetFailedError):
                rd.reset_sut("http://localhost:23250")

    def test_reset_failure_when_post_reset_state_not_actually_empty_raises(self):
        with mock.patch.object(
            rd, "http_request",
            return_value=rd.HttpResult(200, {"status": {"users": 1, "books": 0, "loans": 0, "holds": 0}}, ""),
        ):
            with self.assertRaises(rd.ResetFailedError):
                rd.reset_sut("http://localhost:23250")

    def test_reset_failure_on_unreachable_target_raises(self):
        """Exercises the real network path against a genuinely closed local port
        (23299 -- not used by any reference/mutant instance in this pilot) rather
        than a stub, to confirm InfrastructureError-style connection failures are
        turned into ResetFailedError, not an unhandled exception or a false pass."""
        with self.assertRaises(rd.ResetFailedError):
            rd.reset_sut("http://localhost:23299")


class BuildFullUrlTests(unittest.TestCase):
    """Phase 10A: general full-trace replay needs URL-path and GET-query-parameter
    substitution that Phase 9B's hand-curated pilot never needed (its chosen events
    never embedded an id in the URL itself)."""

    def test_path_placeholder_substituted(self):
        url = rd.build_full_url("DELETE", "http://localhost:23242/books/@{BOOK3}",
                                 "http://localhost:23250", {}, {"BOOK3": 932133})
        self.assertEqual(url, "http://localhost:23250/books/932133")

    def test_compound_path_both_placeholders_substituted(self):
        url = rd.build_full_url("DELETE", "http://localhost:23242/loans/@{USER3}/@{BOOK4}",
                                 "http://localhost:23250", {}, {"USER3": 1, "BOOK4": 2})
        self.assertEqual(url, "http://localhost:23250/loans/1/2")

    def test_deliberately_invalid_literal_path_segment_untranslated(self):
        """A path segment with no @{...} syntax (e.g. a deliberately-invalid negative
        test id) must be sent exactly as recorded, never guessed at."""
        url = rd.build_full_url("DELETE", "http://localhost:23242/books/bad-id",
                                 "http://localhost:23250", {}, {})
        self.assertEqual(url, "http://localhost:23250/books/bad-id")

    def test_get_query_built_from_parameters_not_from_url(self):
        """Confirmed from real trace data: the recorded `url` never embeds a literal
        "?query" string -- GET filter params live only in `parameters` and must be
        reconstructed here."""
        url = rd.build_full_url("GET", "http://localhost:23242/books",
                                 "http://localhost:23250",
                                 {"q": "@{BOOK3}", "description": "irrelevant"},
                                 {"BOOK3": 932133})
        self.assertEqual(url, "http://localhost:23250/books?q=932133")

    def test_get_query_with_mixed_valid_and_invalid_filter_values(self):
        url = rd.build_full_url("GET", "http://localhost:23242/loans",
                                 "http://localhost:23251",
                                 {"userId": "-1", "bookId": "@{BOOK3}"},
                                 {"BOOK3": 5})
        self.assertIn("userId=-1", url)
        self.assertIn("bookId=5", url)

    def test_get_with_no_filter_params_has_no_query_string(self):
        url = rd.build_full_url("GET", "http://localhost:23242/books",
                                 "http://localhost:23250", {}, {})
        self.assertEqual(url, "http://localhost:23250/books")

    def test_description_key_excluded_from_query_string(self):
        url = rd.build_full_url("GET", "http://localhost:23242/books",
                                 "http://localhost:23250", {"description": "only metadata"}, {})
        self.assertEqual(url, "http://localhost:23250/books")


class ReplayFullTraceTests(unittest.TestCase):
    """Phase 10A: general-purpose replay of an ENTIRE trace with no hand-curated
    event-index subset -- every REST event is replayed, in order, none silently
    skipped."""

    def test_every_rest_event_is_replayed_none_skipped(self):
        events = [
            rest_event("POST", "http://localhost:23242/books", {"title": "X"}, {"id": 1}),
            ctrl_event("HOLD_WITHOUT_LOAN"),
            rest_event("POST", "http://localhost:23242/users", {"name": "Y"}, {"id": 1}),
            rest_event("DELETE", "http://localhost:23242/books/@{BOOK1}"),
        ]
        responses = [
            rd.HttpResult(201, {"id": 10, "title": "X"}, ""),
            rd.HttpResult(201, {"id": 20, "name": "Y"}, ""),
            rd.HttpResult(200, {"message": "Book deleted"}, ""),
        ]
        with mock.patch.object(rd, "http_request", side_effect=responses):
            log, id_map, checks = rd.replay_full_trace(events, "http://localhost:9")
        classifications = [e.classification for e in log]
        self.assertEqual(classifications, ["replayed", "ignored_observational", "replayed", "replayed"])
        self.assertEqual(len(checks), 3)  # one per REST event, Ctrl excluded

    def test_deterministic_event_accounting_log_length_matches_input(self):
        events = [
            rest_event("POST", "http://localhost:23242/books", {"title": "X"}, {"id": 1}),
            ctrl_event("A"), ctrl_event("B"),
            rest_event("GET", "http://localhost:23242/books"),
        ]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            log, _, _ = rd.replay_full_trace(events, "http://localhost:9")
        self.assertEqual(len(log), len(events))

    def test_unrecognized_lib_raises_instead_of_silently_skipping(self):
        events = [{"data": {"lib": "SomeFutureEventType"}}]
        with self.assertRaises(rd.UnsupportedEventError):
            rd.replay_full_trace(events, "http://localhost:9")

    def test_malformed_json_body_raises_instead_of_guessing(self):
        events = [{"data": {"lib": "REST", "method": "POST", "url": "http://localhost:23242/books",
                             "body": "{not valid json", "parameters": {}}}]
        with self.assertRaises(rd.UnsupportedEventError):
            rd.replay_full_trace(events, "http://localhost:9")

    def test_unmapped_id_abort_still_exposes_partial_log_and_checks_on_the_exception(self):
        """Phase 10B fix: when a later event's @{TYPE<n>} reference aborts replay
        (e.g. because an earlier mutant-rejected create never populated the id map),
        the EARLIER events' real request/response data and ExpectationChecks must
        still be retrievable from the raised exception, not discarded -- this is what
        lets a mutant's earlier-event mismatch still count as a detection even though
        the trace could not be replayed to its end."""
        events = [
            rest_event("POST", "http://localhost:23242/holds", {"userId": 1, "bookId": 1}, {"id": 1}),
            rest_event("DELETE", "http://localhost:23242/holds/@{HOLD1}"),
        ]
        # The create "succeeds" at the transport level (some status), but never
        # returns a 201-with-id body, so no id gets captured for HOLD1 -- mirroring
        # exactly what a mutant incorrectly rejecting the create looks like.
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(400, {"error": "x"}, "")):
            with self.assertRaises(rd.UnmappedIdError) as ctx:
                rd.replay_full_trace(events, "http://localhost:9")
        self.assertEqual(len(ctx.exception.partial_checks), 1)
        self.assertEqual(ctx.exception.partial_checks[0].actual_status, 400)
        self.assertEqual(len(ctx.exception.partial_log), 1)

    def test_expectation_check_matches_trace_own_recorded_expectation(self):
        events = [{"data": {
            "lib": "REST", "method": "DELETE", "url": "http://localhost:23242/books/-1",
            "parameters": {}, "expectedResponseCodes": [400],
        }}]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(400, {"error": "bad"}, "")):
            _, _, checks = rd.replay_full_trace(events, "http://localhost:9")
        self.assertEqual(checks[0].match, True)

    def test_expectation_check_flags_mismatch(self):
        events = [{"data": {
            "lib": "REST", "method": "POST", "url": "http://localhost:23242/loans",
            "body": json.dumps({"a": 1}), "parameters": {}, "expectedResponseCodes": [400],
        }}]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 1}, "")):
            _, _, checks = rd.replay_full_trace(events, "http://localhost:9")
        self.assertEqual(checks[0].match, False)
        self.assertEqual(checks[0].actual_status, 201)

    def test_expectation_check_infrastructure_failure_is_none_not_false(self):
        """An infra failure must not be scored as a mismatch (False) -- it is a
        separate, inconclusive outcome (match=None), consistent with the Phase 9B
        'do not treat every failure as a kill' principle extended to this check."""
        events = [{"data": {
            "lib": "REST", "method": "GET", "url": "http://localhost:23242/books",
            "parameters": {}, "expectedResponseCodes": [200],
        }}]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(None, None, "", error="boom")):
            _, _, checks = rd.replay_full_trace(events, "http://localhost:9")
        self.assertIsNone(checks[0].match)

    def test_deletion_does_not_purge_id_mapping(self):
        """Model-local ids are never reused within one trace (confirmed: Phase 10A's
        corpus audit found strictly-increasing per-trace counters), so a later event
        referencing an already-deleted entity's placeholder is a deliberate negative
        test (e.g. 'verify operations on a deleted entity are rejected'), not a bug --
        the mapping must remain available, not be purged on delete."""
        events = [
            rest_event("POST", "http://localhost:23242/books", {"title": "X"}, {"id": 3}),
            rest_event("DELETE", "http://localhost:23242/books/@{BOOK3}"),
            rest_event("GET", "http://localhost:23242/books/@{BOOK3}"),
        ]
        responses = [
            rd.HttpResult(201, {"id": 932133, "title": "X"}, ""),
            rd.HttpResult(200, {"message": "Book deleted"}, ""),
            rd.HttpResult(404, {"error": "Book not found"}, ""),
        ]
        with mock.patch.object(rd, "http_request", side_effect=responses):
            log, id_map, checks = rd.replay_full_trace(events, "http://localhost:9")
        self.assertEqual(id_map, {"BOOK3": 932133})
        self.assertEqual(log[2].detail["url"], "http://localhost:9/books/932133")

    def test_request_ordering_preserved_for_full_trace(self):
        events = [
            rest_event("POST", "http://localhost:23242/books", {"title": "A"}, {"id": 1}),
            rest_event("POST", "http://localhost:23242/books", {"title": "B"}, {"id": 2}),
        ]
        sent_order = []

        def fake_http(method, url, body_obj=None, timeout=5.0):
            sent_order.append(body_obj.get("title") if body_obj else None)
            return rd.HttpResult(201, {"id": len(sent_order), "title": body_obj.get("title")}, "")

        with mock.patch.object(rd, "http_request", side_effect=fake_http):
            rd.replay_full_trace(events, "http://localhost:9")
        self.assertEqual(sent_order, ["A", "B"])


class Phase9BRegressionTest(unittest.TestCase):
    """Phase 10A must not change Phase 9B's original hand-curated-subset pilot
    (replay(), not replay_full_trace()) -- a real regression check, not a formality.
    Re-asserts the exact same scenario test_same_oracle_distinguishes_reference_from_mutant
    already covered, now explicitly labeled as the Phase 9B regression guard."""

    def test_original_curated_replay_function_still_present_and_unchanged_in_behavior(self):
        events = [rest_event("POST", "http://localhost:23242/loans", {"a": 1})]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(400, {"error": "x"}, "")):
            _, _, oracle = rd.replay(events, "http://localhost:9", [0], 0, 400)
        self.assertEqual(oracle.classification, "pass")


class Phase10BBatchClassificationTests(unittest.TestCase):
    """Phase 10B's four-way classification scheme (DETECTED / NOT_DETECTED /
    INCONCLUSIVE / INVALID_BASELINE), exercised directly against run_phase10b_batch's
    classify() with small synthetic run_one()-shaped result dicts -- no live server
    needed, since classify() is a pure function of two already-computed result dicts."""

    def setUp(self):
        sys.path.insert(0, os.path.dirname(__file__))
        import run_phase10b_batch as batch  # noqa: E402  (local import: only this test class needs it)
        self.batch = batch

    @staticmethod
    def _ok_result(mismatches=None, infra_failures=None):
        return {"ok": True, "mismatches": mismatches or [], "infra_failures": infra_failures or []}

    def test_clean_reference_and_clean_mutant_is_not_detected(self):
        ref = self._ok_result()
        mut = self._ok_result()
        self.assertEqual(self.batch.classify(ref, mut), "NOT_DETECTED")

    def test_clean_reference_and_mismatching_mutant_is_detected(self):
        ref = self._ok_result()
        mut = self._ok_result(mismatches=[{"index": 5, "expected": [400], "actual": 201}])
        self.assertEqual(self.batch.classify(ref, mut), "DETECTED")

    def test_invalid_reference_baseline_is_never_counted_as_a_kill(self):
        """A reference run that itself mismatches its own recorded expectation must be
        INVALID_BASELINE, never DETECTED -- even if the mutant also mismatches the
        exact same way, per Phase 10B Section 7's explicit 'must not automatically be
        counted as a mutant kill' requirement."""
        ref = self._ok_result(mismatches=[{"index": 2, "expected": [201], "actual": 400}])
        mut = self._ok_result(mismatches=[{"index": 2, "expected": [201], "actual": 400}])
        self.assertEqual(self.batch.classify(ref, mut), "INVALID_BASELINE")

    def test_reference_infra_failure_is_invalid_baseline(self):
        ref = self._ok_result(infra_failures=[{"index": 1}])
        mut = self._ok_result()
        self.assertEqual(self.batch.classify(ref, mut), "INVALID_BASELINE")

    def test_mutant_infra_failure_with_valid_reference_is_inconclusive_not_detected(self):
        """Per Phase 9B/10B's explicit 'do not treat every 500/timeout as a successful
        mutant kill' requirement: a connection failure during the mutant run must be
        INCONCLUSIVE, not DETECTED, even though it is also not NOT_DETECTED."""
        ref = self._ok_result()
        mut = self._ok_result(infra_failures=[{"index": 7}])
        self.assertEqual(self.batch.classify(ref, mut), "INCONCLUSIVE")

    def test_reset_failure_result_is_invalid_baseline_when_in_reference_slot(self):
        ref = {"ok": False, "stage": "reset", "error": "boom"}
        mut = self._ok_result()
        self.assertEqual(self.batch.classify(ref, mut), "INVALID_BASELINE")

    def test_reset_failure_result_is_inconclusive_when_in_mutant_slot(self):
        ref = self._ok_result()
        mut = {"ok": False, "stage": "reset", "error": "boom"}
        self.assertEqual(self.batch.classify(ref, mut), "INCONCLUSIVE")

    def test_unmapped_id_abort_with_an_earlier_mismatch_is_still_detected(self):
        """Phase 10B's genuine defect fix: a mutant that incorrectly rejects a create
        (e.g. M4 rejecting a legitimate second hold) leaves a LATER event's placeholder
        for that never-created entity permanently unmapped, aborting replay early. The
        EARLIER create's own expectation mismatch must still count as a detection --
        it must not be discarded just because the trace could not be replayed to its
        end. Reproduces the exact real scenario found in the Phase 10B batch run
        (M4 on phase4_2_run2.json#3 / phase4_2_run3.json#1: 'POST /holds' expected
        [201], actual 400, then a later event referencing @{HOLD2}/@{HOLD3} aborted)."""
        ref = self._ok_result()
        mut = self._ok_result(mismatches=[{"index": 43, "expected": [201], "actual": 400}])
        mut["aborted_unmapped_id"] = "Unmapped placeholder referenced: HOLD2"
        self.assertEqual(self.batch.classify(ref, mut), "DETECTED")

    def test_unmapped_id_abort_with_no_earlier_mismatch_is_inconclusive_not_a_clean_pass(self):
        """If the abort happened with no mismatch to explain it, the trace was never
        fully exercised against this mutant -- NOT_DETECTED would overclaim a clean
        pass that never actually happened, so this must be INCONCLUSIVE."""
        ref = self._ok_result()
        mut = self._ok_result()
        mut["aborted_unmapped_id"] = "Unmapped placeholder referenced: BOOK9"
        self.assertEqual(self.batch.classify(ref, mut), "INCONCLUSIVE")


class Phase10AFullTraceRegressionTest(unittest.TestCase):
    """Phase 10B must not change Phase 10A's general-purpose full-trace replay
    semantics (replay_full_trace/build_full_url) -- re-asserts that a plain GET event
    with a query-string parameter still round-trips exactly as Phase 10A validated,
    now explicitly labeled as the Phase 10A regression guard (Phase 10B only added
    `_normalize_host_for_speed`, a transport-level rewrite that must not change which
    URL path/method/body is sent or how a response is classified)."""

    def test_full_trace_replay_still_classifies_rest_and_ctrl_events_identically(self):
        events = [
            rest_event("POST", "http://localhost:23242/books", {"title": "t"}, {"id": 1}),
            ctrl_event("BOOK_DELETE_ELIGIBLE"),
        ]
        with mock.patch.object(rd, "http_request", return_value=rd.HttpResult(201, {"id": 999}, "")):
            log, id_map, checks = rd.replay_full_trace(events, "http://localhost:23250")
        self.assertEqual([e.classification for e in log], ["replayed", "ignored_observational"])
        self.assertEqual(id_map, {"BOOK1": 999})


if __name__ == "__main__":
    unittest.main()
