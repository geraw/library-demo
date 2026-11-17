"""
Phase 9B — Minimal isolated mutation-testing replay driver (pilot).

RESEARCH / EXPERIMENTAL ARTIFACT ONLY. This is not part of the production Provengo
model, not part of the State Coverage ranking pipeline, and is never invoked by
`provengo sample`/`provengo ensemble` or by lib_stories.js/ensemble-code.js.

Purpose
-------
Phase 9A established that the existing generated trace JSON files record only the
REQUEST side of each REST event (method, url template, body, expectedResponseCodes),
never the actual HTTP response, and that the "id" visible in a trace (e.g. "Create:
Book 3") is a MODEL-LOCAL sequential label, not the real SUT-assigned id. This module
re-executes a curated, logically faithful subset of ONE real generated trace's REST
events against a live SUT instance (reference or mutant), capturing the REAL id the
target SUT assigns on each create and substituting it wherever a LATER event in the
same trace references that entity via its `@{TYPE<n>}` placeholder -- the same
substitution `rememberCreatedId` (interfaces.library.js:190-197) performs live during
generation, just re-done here against a freshly-reset target.

Scoping decision (documented, not hidden -- see Phase 9B report Section B/K)
-----------------------------------------------------------------------------
This pilot driver does NOT attempt to generically replay every event type in an
80-event generated trace (many of which are deliberately malformed schema-fuzzing
requests, e.g. `{"userId": true, "bookId": false}`, or embed raw literal numeric
values that are sometimes placeholders-in-disguise and sometimes deliberately-wrong
literals -- disambiguating those automatically without risking a silent wrong
substitution is out of scope for a feasibility pilot). Instead, the caller supplies
an explicit, ordered list of event indices to replay (`replay_event_indices`); every
other REST event in the trace is recorded as "ignored: out of pilot scope", and every
`Ctrl` (marker) event is recorded as "ignored: observational, not an executable SUT
action" -- never silently dropped. Each replayed event's body is required to be
either free of entity-id references, or built entirely from `@{TYPE<n>}` placeholders;
if a replayed event's body contains an unresolved placeholder, the driver fails
loudly (raises `UnmappedIdError`) rather than guessing.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode, urlparse, urlunparse

PLACEHOLDER_RE = re.compile(r"@\{([A-Z]+)(\d+)\}")

ENTITY_TYPE_BY_PATH: Dict[str, str] = {
    "/books": "BOOK",
    "/users": "USER",
    "/loans": "LOAN",
    "/holds": "HOLD",
}


class UnmappedIdError(Exception):
    """Raised when a replayed event references an @{TYPE<n>} placeholder this
    replay run has not yet captured a real id for. Per the Phase 9B spec, the
    driver must fail explicitly here rather than guess."""


class ResetFailedError(Exception):
    pass


class InfrastructureError(Exception):
    """A connection/timeout/transport-level failure, kept distinct from a genuine
    oracle violation (Phase 9B Section 7's explicit "do not treat every 500/timeout
    as a successful mutant kill" requirement)."""


class UnsupportedEventError(Exception):
    """Raised when a REST event cannot be classified/replayed safely at all (e.g. its
    body is not valid JSON despite being present). Phase 10A's audit of 6,115 real
    REST events across 9 trace files found zero events that actually require this --
    it exists as a defensive fail-loud path, not because any known trace shape needs
    it today."""


@dataclass
class HttpResult:
    status: Optional[int]
    body: Any
    raw: str
    error: Optional[str] = None  # set for InfrastructureError-classified failures


def _normalize_host_for_speed(url: str) -> str:
    """Phase 10B fix: rewrite a `localhost` host to `127.0.0.1`.

    Genuine, general replay defect found while timing Phase 10B's batch run (not
    mutant-specific, reproduced against the UNMODIFIED reference SUT): on this
    Windows environment, `urllib.request` resolving the literal host `localhost`
    incurs a ~2.0s IPv6-first happy-eyeballs delay per request (measured: 2.04s/req
    for `localhost` vs. 0.005s/req for `127.0.0.1` against the same reference server,
    5-request sample each) before falling back to IPv4. This is a transport-level
    artifact of this environment's DNS/socket resolution, not a behavioral difference
    in what is requested or how the SUT responds -- `localhost` and `127.0.0.1` reach
    the identical bound socket (`sut.py`'s own `app.run(host="localhost", ...)` binds
    to the IPv4+IPv6 loopback). Rewriting only the literal `localhost` host segment
    (never a real hostname, never the path/port) makes every full-trace replay ~380x
    faster with no change to request method, path, query, body, or any observed
    status code -- confirmed by the regression test in test_replay_driver.py
    (TestNormalizeHostForSpeed) and by re-validating Section E's reference-baseline
    results after this fix (see Phase 10B report Section F: all prior Phase 9B/10A
    mismatch/match results are unaffected, since this only changes transport speed).
    """
    parsed = urlparse(url)
    if parsed.hostname == "localhost":
        new_netloc = "127.0.0.1" + (f":{parsed.port}" if parsed.port else "")
        parsed = parsed._replace(netloc=new_netloc)
        return urlunparse(parsed)
    return url


def http_request(method: str, url: str, body_obj: Optional[dict] = None, timeout: float = 5.0) -> HttpResult:
    url = _normalize_host_for_speed(url)
    data = None
    headers = {"Content-Type": "application/json"}
    if body_obj is not None:
        data = json.dumps(body_obj).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        # Phase 10B general fix (found during the 90-trace batch run, not
        # mutant-specific -- reproduced identically against the reference target at
        # the same point in the run, confirmed below): reading the ERROR response
        # body (`e.read()`) is itself a network operation and can fail with a
        # connection-level error (observed: `ConnectionResetError: [WinError 10054]`,
        # most likely caused by the Flask debug-mode reloader on one of the five
        # concurrent dev-server instances this phase runs). The outer `urlopen()`
        # call already has this exact protection (the `except (URLError, ...)`
        # clause below); `e.read()` needs the same, or a mid-run transport hiccup
        # crashes the entire batch instead of being recorded as one infrastructure
        # failure for one event, exactly the outcome Phase 9B/10B's "do not treat
        # every ... failure as a successful mutant kill" requirement exists to avoid
        # on the other side of this same risk.
        status = e.code
        try:
            raw = e.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as inner:
            return HttpResult(status=None, body=None, raw="", error=f"{type(inner).__name__}: {inner}")
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        return HttpResult(status=None, body=None, raw="", error=f"{type(e).__name__}: {e}")

    try:
        parsed = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        parsed = None
    return HttpResult(status=status, body=parsed, raw=raw)


def reset_sut(base_url: str) -> Dict[str, Any]:
    """POST /reset and verify it reports an empty database. Raises ResetFailedError
    on any failure (per Phase 9B Section 4's explicit 'verify that reset succeeded'
    requirement -- this is not just 'send the request', it checks the result)."""
    result = http_request("POST", base_url.rstrip("/") + "/reset")
    if result.error is not None:
        raise ResetFailedError(f"/reset request failed: {result.error}")
    if result.status != 200:
        raise ResetFailedError(f"/reset returned status={result.status} body={result.raw!r}")
    status = (result.body or {}).get("status", {})
    if any(status.get(k, -1) != 0 for k in ("users", "books", "loans", "holds")):
        raise ResetFailedError(f"/reset reported non-empty post-reset state: {status}")

    verify = http_request("GET", base_url.rstrip("/") + "/users")
    if verify.error is not None or verify.status != 200 or verify.body != []:
        raise ResetFailedError(
            f"post-reset verification failed: GET /users -> status={verify.status} body={verify.body!r}"
        )
    return status


def substitute(value: Any, id_map: Dict[str, int]) -> Any:
    """Recursively substitute @{TYPE<n>} placeholders using id_map. A value that is
    EXACTLY one placeholder (the common case: {"bookId": "@{BOOK3}"}) is replaced with
    the real id as an int, matching the real API's integer id type. Raises
    UnmappedIdError if a referenced placeholder has no entry in id_map yet."""
    if isinstance(value, str):
        m = PLACEHOLDER_RE.fullmatch(value)
        if m:
            key = m.group(1) + m.group(2)
            if key not in id_map:
                raise UnmappedIdError(f"Unmapped placeholder referenced: {key}")
            return id_map[key]
        if PLACEHOLDER_RE.search(value):
            def repl(mm: "re.Match[str]") -> str:
                k = mm.group(1) + mm.group(2)
                if k not in id_map:
                    raise UnmappedIdError(f"Unmapped placeholder referenced: {k}")
                return str(id_map[k])
            return PLACEHOLDER_RE.sub(repl, value)
        return value
    if isinstance(value, dict):
        return {k: substitute(v, id_map) for k, v in value.items()}
    if isinstance(value, list):
        return [substitute(v, id_map) for v in value]
    return value


def rewrite_url(original_url: str, target_base_url: str) -> str:
    """Replace the scheme+host+port of a recorded trace url with target_base_url,
    keeping the path and query unchanged. The pilot's chosen events never embed a
    raw entity id in the URL path itself (only in the JSON body), so no placeholder
    substitution is needed here -- see module docstring's scoping note."""
    parsed = urlparse(original_url)
    path = parsed.path
    if parsed.query:
        path += "?" + parsed.query
    return target_base_url.rstrip("/") + path


@dataclass
class ReplayLogEntry:
    index: int
    classification: str  # "replayed" | "ignored_observational" | "ignored_out_of_scope"
    detail: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OracleResult:
    event_index: int
    expected_status: int
    actual_status: Optional[int]
    classification: str  # "pass" | "violation_detected" | "infrastructure_failure"
    note: str = ""


def load_trace(path: str, trace_index: int) -> List[dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or trace_index >= len(data):
        raise ValueError(f"Trace file {path} does not contain a trace at index {trace_index}")
    return data[trace_index]


def replay(
    events: List[dict],
    base_url: str,
    replay_event_indices: List[int],
    oracle_event_index: int,
    oracle_expected_status: int,
) -> Tuple[List[ReplayLogEntry], Dict[str, int], Optional[OracleResult]]:
    """Walk every event in `events` in order, classify it, and replay exactly the
    events listed in `replay_event_indices` (in their original order -- callers must
    supply them in ascending order; this function does not reorder). Returns the
    full per-event ledger (so nothing is silently skipped from the report), the
    final id_map, and the oracle result for `oracle_event_index` if it was replayed."""
    id_map: Dict[str, int] = {}
    log: List[ReplayLogEntry] = []
    oracle_result: Optional[OracleResult] = None
    replay_set = set(replay_event_indices)

    for idx, ev in enumerate(events):
        data = ev.get("data", {})
        lib = data.get("lib")

        if lib == "Ctrl":
            log.append(ReplayLogEntry(idx, "ignored_observational", {"verb": data.get("verb"), "value": data.get("value")}))
            continue

        if lib != "REST" or idx not in replay_set:
            log.append(ReplayLogEntry(idx, "ignored_out_of_scope", {
                "method": data.get("method"), "url": data.get("url"),
                "name": (data.get("model") or {}).get("name"),
            }))
            continue

        method = data["method"]
        url = rewrite_url(data["url"], base_url)
        body_str = data.get("body")
        body_obj = json.loads(body_str) if body_str else None
        substituted_body = substitute(body_obj, id_map) if body_obj is not None else None

        result = http_request(method, url, substituted_body)

        detail: Dict[str, Any] = {
            "method": method, "url": url, "sent_body": substituted_body,
            "actual_status": result.status, "actual_body": result.body,
            "infra_error": result.error,
        }
        log.append(ReplayLogEntry(idx, "replayed", detail))

        # Capture the real id for any successful create, keyed by model-local label.
        if result.error is None and result.status == 201 and isinstance(result.body, dict) and "id" in result.body:
            path = urlparse(data["url"]).path
            entity_type = ENTITY_TYPE_BY_PATH.get(path)
            model_local_id = (data.get("parameters") or {}).get("id")
            if entity_type is not None and model_local_id is not None:
                key = f"{entity_type}{model_local_id}"
                id_map[key] = result.body["id"]
                detail["captured_id_mapping"] = {key: result.body["id"]}

        if idx == oracle_event_index:
            if result.error is not None:
                oracle_result = OracleResult(idx, oracle_expected_status, None, "infrastructure_failure", result.error)
            elif result.status == oracle_expected_status:
                oracle_result = OracleResult(idx, oracle_expected_status, result.status, "pass")
            else:
                oracle_result = OracleResult(
                    idx, oracle_expected_status, result.status, "violation_detected",
                    f"expected {oracle_expected_status}, got {result.status}",
                )

    return log, id_map, oracle_result


# ---------------------------------------------------------------------------
# Phase 10A — general-purpose, no-hand-curation full-trace replay.
#
# Phase 9B's `replay()` above deliberately replayed only a hand-curated subset of
# one trace's events, reasoning that many of a trace's other events are "deliberately
# malformed schema-fuzzing requests ... or embed raw literal numeric values that are
# sometimes placeholders-in-disguise and sometimes deliberately-wrong literals" which
# "cannot be disambiguated safely without risking a wrong substitution."
#
# Phase 10A re-examined that claim directly against real data: every REST event across
# all 9 available `phase4_*` trace files (6,115 REST events total) was inspected for
# whether a value referencing an entity id is ever expressed WITHOUT the literal
# `@{TYPE<n>}` placeholder syntax when it is actually meant to be translated to a real
# SUT id. The finding:
#
#   - 0 of 1,282 "valid" (model.valid == true) operations ever reference an entity via
#     a raw literal instead of `@{TYPE<n>}` syntax -- translatable references are
#     ALWAYS written using the placeholder syntax, with no exceptions found.
#   - The only REST events that embed a raw small integer id-shaped literal where a
#     placeholder "could" have been used instead are: (a) deliberately-invalid negative
#     tests (`model.valid == false`), where the SUT's own field-validation order makes
#     the final response status invariant to whether that companion literal happens to
#     coincide with a real entity's model-local number (confirmed by reading `sut.py`'s
#     `add_loan`/`delete_loan`/`add_hold` validation order directly: the field that is
#     DELIBERATELY malformed is always checked at or before the position of the
#     ambiguous literal, so the literal's value never changes the outcome); and
#     (b) PUT requests to `/books`, `/users`, `/holds` paths, all of which expect 405
#     (the real SUT exposes no PUT route on any of these paths at all -- Flask's own
#     routing rejects the method before the body is ever parsed, so the body's content,
#     ambiguous or not, is provably irrelevant to the response).
#
# Conclusion: a single mechanical rule is sufficient and safe for every event observed
# in this corpus -- "translate a value if and only if it matches the literal `@{TYPE<n>}`
# placeholder syntax (whole-value or embedded in a larger string/URL path); send every
# other value exactly as recorded, never translated." This is exactly what `substitute()`
# above already implements. Phase 10A's contribution is applying it generally -- to the
# full URL path AND to GET query parameters (which Phase 9A/9B did not need, since the
# recorded trace `url` field never embeds a `?query` string at all; GET filter params
# are recorded separately in the event's `parameters` dict and must be reconstructed
# into a real query string here) -- rather than to a hand-picked event subset.
#
# This is a genuinely verified-safe rule for the corpus examined, not an assumption:
# if a future trace (e.g. from a larger model, or a different generator configuration)
# produced an event violating it, `substitute()`'s existing `UnmappedIdError` and this
# module's `UnsupportedEventError` are the fail-loud paths that would surface it, per
# Phase 10A's explicit "never guess how to translate an ambiguous identifier" directive.
# ---------------------------------------------------------------------------


def build_full_url(
    method: str,
    original_url: str,
    target_base_url: str,
    parameters: Dict[str, Any],
    id_map: Dict[str, int],
) -> str:
    """Build the real request URL for one REST event: rewrite scheme+host+port to the
    target, substitute any @{TYPE<n>} placeholders embedded in the path (e.g.
    "/loans/@{USER3}/@{BOOK4}" -> "/loans/614440/916950"), and, for GET requests whose
    `parameters` carry filter fields (e.g. {"q": "@{BOOK3}"} or
    {"userId": "-1", "bookId": "@{BOOK3}"}), reconstruct the query string -- the
    original trace's `url` field never contains a literal "?query" (confirmed: zero
    occurrences of "?" in any url across all 9,115 REST+Ctrl events examined), so the
    query string must be built from `parameters`, not extracted from `url`."""
    parsed = urlparse(original_url)
    path = substitute(parsed.path, id_map)

    query_str = ""
    if method == "GET":
        filter_params = {k: v for k, v in (parameters or {}).items() if k != "description"}
        if filter_params:
            translated = {k: substitute(v, id_map) for k, v in filter_params.items()}
            query_str = "?" + urlencode({k: str(v) for k, v in translated.items()})

    return target_base_url.rstrip("/") + path + query_str


@dataclass
class EventOutcome:
    index: int
    classification: str  # "replayed" | "ignored_observational"
    detail: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExpectationCheck:
    """Compares one replayed event's actual status against the EXACT expectation the
    original trace itself recorded (`expectedResponseCodes`) -- per Phase 10A Section 8,
    this is "the verified reference contract", the correct ground truth for validating
    that full-trace replay against the REFERENCE sut.py reproduces its real behavior.
    This is deliberately separate from the mutant-detection oracle in `replay()`/
    `run_pilot.py` above, which compares against a single fixed expectation for one
    specific invariant -- `ExpectationCheck` instead validates EVERY event's own
    originally-recorded expectation, trace-wide."""
    index: int
    method: str
    url: str
    expected_codes: List[int]
    actual_status: Optional[int]
    match: Optional[bool]  # None if an infrastructure error prevented a real comparison


def replay_full_trace(
    events: List[dict],
    base_url: str,
) -> Tuple[List[EventOutcome], Dict[str, int], List[ExpectationCheck]]:
    """Replay EVERY REST event in `events`, in original order, with no hand-curated
    subset. Ctrl (marker) events are logged as observational and never sent as HTTP
    (they are not executable SUT actions -- `lib_stories.js`'s Ctrl.doMark calls have
    no corresponding REST endpoint). Returns the full per-event ledger (nothing is
    silently skipped), the final id_map, and one ExpectationCheck per replayed event
    comparing its actual status against the trace's own recorded expectation."""
    id_map: Dict[str, int] = {}
    log: List[EventOutcome] = []
    checks: List[ExpectationCheck] = []

    try:
        return _replay_full_trace_inner(events, base_url, id_map, log, checks)
    except (UnmappedIdError, UnsupportedEventError) as e:
        # Phase 10B general fix (found while batch-executing mutant M4, not specific to
        # it): an earlier event's mutation-caused failure (e.g. a create the mutant
        # incorrectly rejects) can leave a LATER event's @{TYPE<n>} placeholder
        # permanently unmapped, aborting replay before the loop reaches the end of the
        # trace. The ORIGINAL per-event log/checks collected before the abort are real,
        # valid data (they still reflect genuine request/response pairs against the
        # live target) and must not be silently discarded -- attach them to the
        # exception so a caller that wants them (run_phase10b_batch.py) can still see
        # exactly which earlier event's expectation mismatch caused the later
        # unmapped-id abort, while a caller that doesn't care (Phase 10A's
        # run_full_trace_pilot.py) is unaffected, since it already just reports the
        # exception message and nothing in its own behavior depends on these new
        # attributes. This does not change event translation, request ordering, ID
        # mapping, or negative-test handling in any way -- only what is still visible
        # on the abort path.
        e.partial_log = log
        e.partial_id_map = dict(id_map)
        e.partial_checks = checks
        raise


def _replay_full_trace_inner(
    events: List[dict],
    base_url: str,
    id_map: Dict[str, int],
    log: List[EventOutcome],
    checks: List[ExpectationCheck],
) -> Tuple[List[EventOutcome], Dict[str, int], List[ExpectationCheck]]:
    for idx, ev in enumerate(events):
        data = ev.get("data", {})
        lib = data.get("lib")

        if lib == "Ctrl":
            log.append(EventOutcome(idx, "ignored_observational", {"verb": data.get("verb"), "value": data.get("value")}))
            continue

        if lib != "REST":
            raise UnsupportedEventError(f"event {idx}: unrecognized lib={lib!r}; refusing to guess how to replay it")

        method = data["method"]
        parameters = data.get("parameters") or {}
        url = build_full_url(method, data["url"], base_url, parameters, id_map)

        body_str = data.get("body")
        if body_str:
            try:
                body_obj = json.loads(body_str)
            except json.JSONDecodeError as e:
                raise UnsupportedEventError(f"event {idx}: body is not valid JSON ({e}); refusing to guess")
            substituted_body = substitute(body_obj, id_map)
        else:
            substituted_body = None

        result = http_request(method, url, substituted_body)

        detail: Dict[str, Any] = {
            "method": method, "url": url, "sent_body": substituted_body,
            "actual_status": result.status, "actual_body": result.body,
            "infra_error": result.error,
        }
        log.append(EventOutcome(idx, "replayed", detail))

        if result.error is None and result.status == 201 and isinstance(result.body, dict) and "id" in result.body:
            path = urlparse(data["url"]).path
            entity_type = ENTITY_TYPE_BY_PATH.get(path)
            model_local_id = (data.get("parameters") or {}).get("id")
            if entity_type is not None and model_local_id is not None:
                key = f"{entity_type}{model_local_id}"
                id_map[key] = result.body["id"]
                detail["captured_id_mapping"] = {key: result.body["id"]}

        expected_codes = data.get("expectedResponseCodes") or []
        if result.error is not None:
            checks.append(ExpectationCheck(idx, method, url, expected_codes, None, None))
        else:
            checks.append(ExpectationCheck(idx, method, url, expected_codes, result.status, result.status in expected_codes))

    return log, id_map, checks
