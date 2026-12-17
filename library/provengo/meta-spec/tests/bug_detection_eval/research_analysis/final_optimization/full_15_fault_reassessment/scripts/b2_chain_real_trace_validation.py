"""Stage 3.5, Task 1: end-to-end validation of the generalized B2 finder+detector against a REAL
naturally-occurring trace (not hand-built), found by b2_chain_pool_scan.py. Replays it against both
the healthy and faulty (B2) literature_v003 SUT, exactly as state_fault_adapters.py's
_replay_with_log does, and reports whether the detector confirms real divergence."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]  # .../bug_detection_eval
V3_SRC = HERE.parents[2] / "ranking_framework_v3" / "src"
sys.path.insert(0, str(EVAL_DIR.parent / "mutation_pilot"))
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(V3_SRC))
sys.path.insert(0, str(HERE))
import replay_driver as rd  # noqa: E402
import sut_launcher as sl  # noqa: E402
from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates, _b2_chain_detected  # noqa: E402


def _replay_with_log(starter, rest_events):
    with starter() as sut:
        rd.reset_sut(sut.base_url)
        try:
            log, id_map, checks = rd.replay_full_trace(rest_events, sut.base_url)
            return {"ok": True, "log": log, "id_map": id_map, "infra_error": None}
        except rd.UnmappedIdError as e:
            return {"ok": False, "log": getattr(e, "partial_log", []), "id_map": getattr(e, "partial_id_map", {}), "infra_error": f"UnmappedIdError: {e}"}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "log": [], "id_map": {}, "infra_error": f"{type(e).__name__}: {e}"}


def main():
    pool_file, trace_idx = sys.argv[1], int(sys.argv[2])
    obj = json.load(open(pool_file, encoding="utf-8"))
    trace = obj[trace_idx]
    rest_events = [e for e in trace if isinstance(e, dict) and (e.get("data") or {}).get("lib") == "REST"]
    obs = TraceObserver(rest_events)
    cands = find_b2_chain_candidates(obs)
    print(f"candidates found in this trace: {len(cands)}")
    if not cands:
        print("NO CANDIDATE -- nothing to validate")
        return

    healthy = _replay_with_log(lambda: sl.start_literature_v003("baseline"), rest_events)
    faulty = _replay_with_log(lambda: sl.start_literature_v003("B2"), rest_events)
    results = []
    for cand in cands:
        detected = None
        if healthy["ok"] and faulty["ok"]:
            detected = _b2_chain_detected(trace, healthy, faulty, cand)
        results.append({"candidate": cand, "detected": detected})
    out = {
        "pool_file": pool_file, "trace_index": trace_idx,
        "healthy_ok": healthy["ok"], "faulty_ok": faulty["ok"],
        "healthy_infra_error": healthy["infra_error"], "faulty_infra_error": faulty["infra_error"],
        "results": results,
    }
    print(json.dumps(out, indent=2, default=str))
    out_path = HERE.parent / "data" / f"b2_chain_real_validation_{Path(pool_file).stem}_t{trace_idx}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
