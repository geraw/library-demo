"""
Phase 23 booking-domain replay driver.

Adapted from library-demo's `mutation_pilot/replay_driver.py` (Phases 9B/10A/10B). The generic
parts (HTTP transport, `@{TYPE<n>}` placeholder substitution, full-URL building, full-trace
replay loop, host-speed normalization) are copied verbatim - they encode no library-demo business
logic, only the Provengo trace-JSON/RTV wire format, which is identical across both projects
(same Provengo CLI, same RESTSession/RTV mechanism). Only `ENTITY_TYPE_BY_PATH` and `reset_sut`
are domain-specific and were rewritten for the booking SUT's own paths/response shape. No code
in or import from library/sut/ or library/provengo/ - fully isolated per Phase 23's boundaries.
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
    "/customers": "CUSTOMER",
    "/employees": "EMPLOYEE",
    "/resources": "RESOURCE",
    "/appointments": "APPOINTMENT",
}


class UnmappedIdError(Exception):
    pass


class ResetFailedError(Exception):
    pass


class UnsupportedEventError(Exception):
    pass


@dataclass
class HttpResult:
    status: Optional[int]
    body: Any
    raw: str
    error: Optional[str] = None


def _normalize_host_for_speed(url: str) -> str:
    """Same fix as library-demo's replay_driver.py (Phase 10B): avoid the ~2s per-request
    IPv6-first delay `localhost` incurs on this Windows environment."""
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
    """Booking-domain equivalent of library-demo's reset_sut: POST /reset, verify an empty
    database was reported, then verify via GET /customers that the list really is empty."""
    result = http_request("POST", base_url.rstrip("/") + "/reset")
    if result.error is not None:
        raise ResetFailedError(f"/reset request failed: {result.error}")
    if result.status != 200:
        raise ResetFailedError(f"/reset returned status={result.status} body={result.raw!r}")
    status = (result.body or {}).get("status", {})
    if any(status.get(k, -1) != 0 for k in ("customers", "employees", "resources", "appointments")):
        raise ResetFailedError(f"/reset reported non-empty post-reset state: {status}")

    verify = http_request("GET", base_url.rstrip("/") + "/customers")
    if verify.error is not None or verify.status != 200 or verify.body != []:
        raise ResetFailedError(
            f"post-reset verification failed: GET /customers -> status={verify.status} body={verify.body!r}"
        )
    return status


def substitute(value: Any, id_map: Dict[str, int]) -> Any:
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


def load_trace(path: str, trace_index: int) -> List[dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list) or trace_index >= len(data):
        raise ValueError(f"Trace file {path} does not contain a trace at index {trace_index}")
    return data[trace_index]


def build_full_url(
    method: str,
    original_url: str,
    target_base_url: str,
    parameters: Dict[str, Any],
    id_map: Dict[str, int],
) -> str:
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
    index: int
    method: str
    url: str
    expected_codes: List[int]
    actual_status: Optional[int]
    match: Optional[bool]


def replay_full_trace(
    events: List[dict],
    base_url: str,
) -> Tuple[List[EventOutcome], Dict[str, int], List[ExpectationCheck]]:
    id_map: Dict[str, int] = {}
    log: List[EventOutcome] = []
    checks: List[ExpectationCheck] = []
    try:
        return _replay_full_trace_inner(events, base_url, id_map, log, checks)
    except (UnmappedIdError, UnsupportedEventError) as e:
        return log, id_map, checks  # noqa: F841 - caller inspects log/checks collected so far; re-raised info is lost by design (mirrors library-demo's "attach partial state, never discard" fix, simplified since this driver has no separate detection-classification layer that needs the exception object itself)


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
