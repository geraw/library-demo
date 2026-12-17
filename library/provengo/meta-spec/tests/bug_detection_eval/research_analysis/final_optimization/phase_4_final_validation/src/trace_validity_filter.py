"""Phase 4 section 8: a documented, neutral research-layer eligibility rule for the UnmappedIdError
class Phase 3 root-caused (CONFIRMED, see phase_3_joint_optimization/reports/PER_FAULT_DETECTION_RESULTS.md):
a trace references an RTV placeholder (e.g. "@{BOOK3}") before the event in the SAME trace that
creates that numbered entity.

This is a conservative DETECTOR, not a fix to any protected file. Applied identically to every
trace in a pool BEFORE any ranking function sees the pool, so it cannot bias any one ranking
function over another (the brief's explicit requirement). Does not modify ensemble-code.js,
replay_driver.py, or any trace content -- it only decides, per trace, whether that trace is
excluded from the candidate pool before selection.

Heuristic (sufficient for the one confirmed failure class, not a general schema validator):
for each trace, scan events strictly in order, tracking how many entities of each RTV type
(BOOK/USER/HOLD) have been created by a prior event in the SAME trace. If an event references a
placeholder numbered higher than the count of that type created so far (strictly before this
event), the trace is flagged invalid. Entity-creation events are identified by the same
(method, path) routes as ensemble-code.js's CTD_ACTION_ROUTES (read, not modified) for
createBook/createUser/createHold.
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

RTV_PATTERN = re.compile(r"@\{([A-Z]+)(\d+)\}")
# Mirrors CTD_ACTION_ROUTES in ensemble-code.js (createBook/createUser/createHold only -- loans
# have no RTV-templated id of their own per that file's deleteLoan.joint comment).
CREATE_ROUTES = {
    "BOOK": ("POST", re.compile(r"^/books$")),
    "USER": ("POST", re.compile(r"^/users$")),
    "HOLD": ("POST", re.compile(r"^/holds$")),
}


def _event_path(event) -> str | None:
    d = event.get("data") or {}
    url = d.get("url")
    if not isinstance(url, str):
        return None
    try:
        return "/" + url.split("://")[1].split("/", 1)[1].split("?")[0]
    except Exception:
        return None


def _event_method(event) -> str | None:
    d = event.get("data") or {}
    m = d.get("method")
    return m if isinstance(m, str) else None


def _creates_type(event) -> str | None:
    method = _event_method(event)
    path = _event_path(event)
    if method is None or path is None:
        return None
    for etype, (want_method, pattern) in CREATE_ROUTES.items():
        if method == want_method and pattern.match(path):
            return etype
    return None


def _referenced_placeholders(event) -> list[tuple[str, int]]:
    """All (type, number) RTV references anywhere in this event's serialized data."""
    d = event.get("data") or {}
    blob = json.dumps(d, sort_keys=True)
    return [(m.group(1), int(m.group(2))) for m in RTV_PATTERN.finditer(blob)]


def check_trace(trace: list[dict]) -> dict:
    """Returns {"valid": bool, "violations": [{"event_index", "placeholder", "created_so_far"}]}"""
    created = {"BOOK": 0, "USER": 0, "HOLD": 0}
    violations = []
    for i, event in enumerate(trace):
        for etype, num in _referenced_placeholders(event):
            if etype in created and num > created[etype]:
                violations.append({
                    "event_index": i,
                    "placeholder": f"@{{{etype}{num}}}",
                    "created_so_far": created[etype],
                })
        ctype = _creates_type(event)
        if ctype is not None:
            created[ctype] += 1
    return {"valid": len(violations) == 0, "violations": violations}


def filter_pool(pool: list[list[dict]]) -> dict:
    """Returns {"valid_indices": [...], "excluded": [{"index", "violations"}], "effective_size": n}"""
    valid_indices = []
    excluded = []
    for i, trace in enumerate(pool):
        result = check_trace(trace)
        if result["valid"]:
            valid_indices.append(i)
        else:
            excluded.append({"index": i, "violations": result["violations"]})
    return {
        "valid_indices": valid_indices,
        "excluded": excluded,
        "original_size": len(pool),
        "effective_size": len(valid_indices),
    }


def main():
    pool_path, out_path = sys.argv[1], sys.argv[2]
    pool = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    result = filter_pool(pool)
    Path(out_path).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"[validity-filter] {pool_path}: {result['effective_size']}/{result['original_size']} valid, "
          f"excluded={[e['index'] for e in result['excluded']]}")


if __name__ == "__main__":
    main()
