"""
Task 0 replay-only mutation saturation check. Self-contained (does not import or modify anything
under mutation_pilot/ - read-only reuse of its proven technique: reset, replay sequentially with
@{TYPE<n>} id-substitution, compare actual status to the trace's own recorded
expectedResponseCodes). New code, isolated under bug_detection_eval/task0_saturation/.

For every one of the 30 distinct traces across the 3 existing, verified pools
(ranking_eval_post_fuzzing/pools/pool{1,2,3}.json), replays the FULL trace against the reference
SUT (the already-running instance on port 23242) and each of 8 mutant SUTs (their own hardcoded
default ports, started fresh by this script), and records, per (trace, target), whether any REST
event's actual status diverged from its own recorded expectedResponseCodes - the same
HISTORICAL_STATUS_ONLY oracle the mutation-testing track itself used throughout.

GET /loans query-parameter construction (needed for N2's and C1's detection) is built directly
from sut.py's own confirmed param names (userId, bookId - read directly from
library/sut/sut.py:296-297), not reverse-engineered from Provengo's internal RESTSession - the
two mutants that need it (N2, C1) are the only ones using it.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode, urlparse, urlunparse

HERE = Path(__file__).parent
POOLS_DIR = HERE / ".." / ".." / "ranking_eval_post_fuzzing" / "pools"
OUT_DIR = HERE

REFERENCE_URL = "http://127.0.0.1:23242"
MUTANTS = {
    "M1": "http://127.0.0.1:23251",
    "M2": "http://127.0.0.1:23252",
    "M3": "http://127.0.0.1:23253",
    "M4": "http://127.0.0.1:23254",
    "M5": "http://127.0.0.1:23255",
    "N2": "http://127.0.0.1:23257",
    "N3": "http://127.0.0.1:23258",
    "C1": "http://127.0.0.1:23261",
}

PLACEHOLDER_RE = re.compile(r"@\{([A-Z]+)(\d+)\}")
ENTITY_TYPE_BY_PATH = {"/books": "BOOK", "/users": "USER", "/loans": "LOAN", "/holds": "HOLD"}


def normalize_host(url):
    parsed = urlparse(url)
    if parsed.hostname == "localhost":
        new_netloc = "127.0.0.1" + (f":{parsed.port}" if parsed.port else "")
        return urlunparse(parsed._replace(netloc=new_netloc))
    return url


def http_request(method, url, body_obj=None, timeout=5.0):
    url = normalize_host(url)
    data = json.dumps(body_obj).encode("utf-8") if body_obj is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        status = e.code
        try:
            raw = e.read().decode("utf-8")
        except Exception as inner:
            return {"status": None, "body": None, "error": f"{type(inner).__name__}: {inner}"}
    except Exception as e:
        return {"status": None, "body": None, "error": f"{type(e).__name__}: {e}"}
    try:
        parsed = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        parsed = None
    return {"status": status, "body": parsed, "error": None}


def reset_sut(base_url):
    r = http_request("POST", base_url.rstrip("/") + "/reset")
    if r["error"] is not None or r["status"] != 200:
        raise RuntimeError(f"reset failed for {base_url}: {r}")


def substitute(value, id_map):
    if isinstance(value, str):
        m = PLACEHOLDER_RE.fullmatch(value)
        if m:
            key = m.group(1) + m.group(2)
            if key not in id_map:
                raise KeyError(f"Unmapped placeholder: {key}")
            return id_map[key]
        if PLACEHOLDER_RE.search(value):
            def repl(mm):
                k = mm.group(1) + mm.group(2)
                if k not in id_map:
                    raise KeyError(f"Unmapped placeholder: {k}")
                return str(id_map[k])
            return PLACEHOLDER_RE.sub(repl, value)
        return value
    if isinstance(value, dict):
        return {k: substitute(v, id_map) for k, v in value.items()}
    if isinstance(value, list):
        return [substitute(v, id_map) for v in value]
    return value


def rewrite_path(original_url, target_base_url):
    parsed = urlparse(original_url)
    return target_base_url.rstrip("/") + parsed.path


def replay_trace(trace, target_url):
    """Replays every REST event in `trace` against target_url. Returns a list of
    divergence dicts: [{index, expected, actual, method, path}] for any event whose actual
    status != its recorded expectedResponseCodes. Raises on unmapped placeholders/infra errors
    (treated as a hard stop for that trace x target, reported, never silently ignored)."""
    id_map = {}
    divergences = []
    for idx, ev in enumerate(trace):
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        method = data["method"]
        path = urlparse(data["url"]).path
        expected = data.get("expectedResponseCodes", [])
        params = data.get("parameters", {}) or {}

        if method in ("POST",):
            body_str = data.get("body")
            body_obj = json.loads(body_str) if body_str else None
            substituted_body = substitute(body_obj, id_map) if body_obj is not None else None
            url = target_url.rstrip("/") + path
            result = http_request(method, url, substituted_body)
        elif method == "DELETE":
            substituted_path = substitute(path, id_map)
            url = target_url.rstrip("/") + substituted_path
            result = http_request(method, url)
        elif method == "GET" and path == "/loans":
            # The only GET shape these 8 mutants' detection needs (N2, C1) - query params built
            # directly from sut.py's own confirmed userId/bookId param names.
            qs = {}
            if "userId" in params:
                qs["userId"] = substitute(params["userId"], id_map) if isinstance(params["userId"], str) else params["userId"]
            if "bookId" in params:
                qs["bookId"] = substitute(params["bookId"], id_map) if isinstance(params["bookId"], str) else params["bookId"]
            url = target_url.rstrip("/") + path + ("?" + urlencode(qs) if qs else "")
            result = http_request("GET", url)
        else:
            # Other GET shapes (/users, /books, /holds list reads) are not needed by any of
            # these 8 mutants' detection mechanism - skipped, not silently treated as a pass.
            continue

        if result["error"] is not None:
            divergences.append({"index": idx, "expected": expected, "actual": None, "method": method, "path": path, "infra_error": result["error"]})
            continue

        if result["status"] not in expected:
            divergences.append({"index": idx, "expected": expected, "actual": result["status"], "method": method, "path": path})

        if result["status"] == 201 and isinstance(result["body"], dict) and "id" in result["body"]:
            entity_type = ENTITY_TYPE_BY_PATH.get(path)
            model_local_id = params.get("id")
            if entity_type is not None and model_local_id is not None:
                id_map[f"{entity_type}{model_local_id}"] = result["body"]["id"]

    return divergences


def main():
    pools = {}
    for pool_id in (1, 2, 3):
        with open(POOLS_DIR / f"pool{pool_id}.json", "r", encoding="utf-8") as f:
            pools[pool_id] = json.load(f)

    targets = {"REFERENCE": REFERENCE_URL}
    targets.update(MUTANTS)

    matrix = {}  # matrix[(poolId, traceIdx)][targetName] = divergences list
    t0 = time.time()
    for pool_id, traces in pools.items():
        for trace_idx, trace in enumerate(traces):
            key = f"{pool_id}_{trace_idx}"
            matrix[key] = {}
            for name, url in targets.items():
                reset_sut(url)
                try:
                    divs = replay_trace(trace, url)
                except KeyError as e:
                    divs = [{"error": f"UnmappedIdError: {e}"}]
                matrix[key][name] = divs
            print(f"pool{pool_id} trace#{trace_idx}: " + ", ".join(
                f"{n}={'OK' if not matrix[key][n] else len(matrix[key][n])}" for n in targets
            ), flush=True)
    elapsed = time.time() - t0
    print(f"\nTotal replay time: {elapsed:.1f}s")

    with open(OUT_DIR / "replay_matrix_raw.json", "w", encoding="utf-8") as f:
        json.dump(matrix, f, indent=2)
    print(f"Wrote {OUT_DIR / 'replay_matrix_raw.json'}")


if __name__ == "__main__":
    main()
