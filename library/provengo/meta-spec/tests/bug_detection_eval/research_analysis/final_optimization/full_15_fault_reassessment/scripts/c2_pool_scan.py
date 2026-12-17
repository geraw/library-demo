"""Stage 3.5, Task 3: confirming empirical spot-check (not exhaustive, disclosed as such) for
whether C2's precondition shape -- two POST /holds for the IDENTICAL (userId, bookId) pair within
one trace -- ever occurs anywhere in the existing trace-pool corpus. Read-only; reuses the exact
pool-discovery logic (`looks_like_trace_pool`) from Phase 8's reachability_scan.py by direct copy
(not import, to stay a standalone, self-contained file), scanning the same `research_analysis/`
root Phase 8 covered (which includes every ranking_framework_v2-v5 and final_optimization pool
directory). This is a spot-check over the same corpus Phase 8 already fully scanned for its own
9 predicates (955 traces / 162 pool files) -- not a fresh independent sampling effort.
"""
import json
import os
import sys


def looks_like_trace_pool(obj):
    return (
        isinstance(obj, list) and len(obj) > 0 and isinstance(obj[0], list) and len(obj[0]) > 0
        and isinstance(obj[0][0], dict) and isinstance(obj[0][0].get("data"), dict)
        and "lib" in obj[0][0]["data"]
    )


def rest_events(trace):
    out = []
    for e in trace:
        d = e.get("data") if isinstance(e, dict) else None
        if d and d.get("lib") == "REST":
            out.append(d)
    return out


def expects_success(d):
    codes = d.get("expectedResponseCodes")
    if not isinstance(codes, list) or len(codes) == 0:
        return False
    return all(isinstance(c, (int, float)) and 200 <= c < 300 for c in codes)


def has_duplicate_hold_pair(trace):
    """Two holds for the IDENTICAL (userId,bookId) pair ACTIVE AT THE SAME TIME -- gated on
    expectedResponseCodes (never count a rejected/negative-test POST as a real creation, exactly
    per Phase 8's own established methodology), and requiring the first hold not yet deleted when
    the second is created (a create-delete-recreate on the same pair is NOT the C2 precondition,
    which needs genuine coexistence)."""
    rest = rest_events(trace)
    active = {}  # (u,b) -> hold_id currently active for that pair (model-local int id)
    for d in rest:
        url = (d.get("url") or "").split("?")[0]
        method = d.get("method")
        params = d.get("parameters") or {}
        if method == "POST" and url.rstrip("/").endswith("/holds") and expects_success(d):
            u, b, hid = params.get("userId"), params.get("bookId"), params.get("id")
            if u is None or b is None or hid is None:
                continue
            key = (u, b)
            if key in active:
                return True  # a second hold created on this pair while the first is still active
            active[key] = hid
        elif method == "DELETE" and "/holds/" in url and expects_success(d):
            hid = params.get("id")
            if hid is None:
                continue
            for key, v in list(active.items()):
                if v == hid:
                    del active[key]
    return False


def main():
    roots = sys.argv[1:] or ["."]
    files_scanned, total_traces, hits = 0, 0, 0
    examples = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                if not fn.endswith(".json"):
                    continue
                fp = os.path.join(dirpath, fn)
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        obj = json.load(f)
                except Exception:
                    continue
                if not looks_like_trace_pool(obj):
                    continue
                files_scanned += 1
                for idx, trace in enumerate(obj):
                    total_traces += 1
                    try:
                        if has_duplicate_hold_pair(trace):
                            hits += 1
                            if len(examples) < 5:
                                examples.append({"pool_file": fp, "trace_index": idx})
                    except Exception:
                        continue
                del obj
    out = {"files_scanned": files_scanned, "total_traces": total_traces,
           "duplicate_hold_pair_hits": hits, "examples": examples}
    print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    main()
