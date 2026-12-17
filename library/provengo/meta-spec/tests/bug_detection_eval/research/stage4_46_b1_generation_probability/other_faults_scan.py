"""Stage 4.46 Section 7: structural-candidate scan for the other 14 faults (B2, C1, C3, F2, F3,
F4, F5) against a freshly-generated trace population, reusing the real production Finders
unmodified (not reimplemented). B1 is scored separately via b1_funnel.py. B4/B5/B6 have no
registered Finder in this repo (confirmed 0-candidate population gap in prior research) so they
are reported as structurally not-applicable-by-absence-of-finder, matching prior findings, not
re-investigated here. C2 is NOT_APPLICABLE_BY_DESIGN. F1/F6 have no dedicated Finder either
(full-trace status comparators like B1) - reported as such, not fabricated.
"""
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
BDE = HERE.parents[1]  # bug_detection_eval
V3_SRC = BDE / "research_analysis/ranking_framework_v3/src"
V2_SRC = BDE / "research_analysis/ranking_framework_v2/src"

# Stub replay_driver/sut_launcher before import - these adapters only need them for the real-SUT
# replay step, not for the structural Finder functions used here.
for name in ("replay_driver", "sut_launcher"):
    if name not in sys.modules:
        sys.modules[name] = types.ModuleType(name)

sys.path.insert(0, str(V3_SRC))
sys.path.insert(0, str(V2_SRC))
import state_fault_adapters as sfa  # noqa: E402
import fault_pipeline_adapter as fpa  # noqa: E402
from trace_observer import TraceObserver  # noqa: E402


def rest_events_of(trace):
    return [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]


def scan_trace(trace):
    rest = rest_events_of(trace)
    out = {}
    obs = TraceObserver(rest)
    for fault, finder in sfa.FINDERS.items():
        try:
            out[fault] = len(finder(obs))
        except Exception as e:  # noqa: BLE001
            out[fault] = f"ERROR:{type(e).__name__}:{e}"
    for fault in ("F2", "F5"):
        try:
            out[fault] = len(fpa.find_precondition_pairs(rest, fpa.FAULT_SPECS[fault]))
        except Exception as e:  # noqa: BLE001
            out[fault] = f"ERROR:{type(e).__name__}:{e}"
    return out


def scan_population(traces):
    agg = {f: 0 for f in list(sfa.FINDERS.keys()) + ["F2", "F5"]}
    traces_with_candidate = {f: 0 for f in agg}
    for t in traces:
        row = scan_trace(t)
        for f, n in row.items():
            if isinstance(n, int):
                agg[f] += n
                if n > 0:
                    traces_with_candidate[f] += 1
    return {"total_candidates": agg, "traces_with_ge1_candidate": traces_with_candidate,
            "population_size": len(traces)}


if __name__ == "__main__":
    import json
    traces = json.load(open(sys.argv[1], encoding="utf-8"))
    print(json.dumps(scan_population(traces), indent=2))
