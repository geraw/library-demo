"""Stage 3.5, Task 1: empirical scan of the existing trace-pool corpus for the REAL (generalized)
B2 3-book-chain shape, using the validated `find_b2_chain_candidates` finder. Read-only."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "ranking_framework_v3" / "src"))
from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates  # noqa: E402


def looks_like_trace_pool(obj):
    return (
        isinstance(obj, list) and len(obj) > 0 and isinstance(obj[0], list) and len(obj[0]) > 0
        and isinstance(obj[0][0], dict) and isinstance(obj[0][0].get("data"), dict)
        and "lib" in obj[0][0]["data"]
    )


def rest_events(trace):
    return [e.get("data") for e in trace if isinstance(e, dict) and (e.get("data") or {}).get("lib") == "REST"]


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
                        rest = rest_events(trace)
                        fake_events = [{"data": d} for d in rest]
                        obs = TraceObserver(fake_events)
                        cands = find_b2_chain_candidates(obs)
                    except Exception:
                        continue
                    if cands:
                        hits += 1
                        if len(examples) < 5:
                            examples.append({"pool_file": fp, "trace_index": idx, "n_candidates": len(cands)})
                del obj
    out = {"files_scanned": files_scanned, "total_traces": total_traces,
           "b2_chain_shape_hits": hits, "examples": examples}
    print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    main()
