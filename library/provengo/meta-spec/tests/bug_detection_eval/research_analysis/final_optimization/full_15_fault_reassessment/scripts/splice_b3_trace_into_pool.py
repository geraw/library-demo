"""
Splice the already-validated B3 triggering trace (data/b3_deferred_repair_candidate_trace.json)
into a COPY of a real shared candidate pool, so B3 has a genuine chance of selection by any
Ranking Function on the same footing as every other fault's trigger.

Fairness contract (per the user's explicit directive):
  - The original pool file is never opened for writing. Only a new augmented copy is written.
  - The new trace is appended as an ordinary 11th candidate (traceIndex 10). No ranking function's
    code path is touched. No score is hand-set. No selection is forced.
  - The new trace's state-feature / CTD-unit hits are computed by calling the REAL, UNMODIFIED
    extraction tool (extract_pool_features.js, which itself loads the unmodified ensemble-code.js
    and seven_feature_evaluator.js into a vm sandbox) over the WHOLE augmented pool -- not
    hand-estimated. This also re-derives the original 10 traces' features the same run, so a
    diff against the original extraction file proves zero corruption of the pre-existing 10.
  - The new trace is in exactly the same flat `{"data": {...}}`-per-event shape already verified
    (grep, this investigation) to be the only shape any real consumer reads -- the raw pool's
    extra "callback" key (a Java Rhino continuation object, an artifact of how `provengo sample`
    records traces) is read by nothing in the research-layer pipeline (extraction script, fault
    adapters, or evaluate_selected_ensemble_v4.py all key off event["data"] only) -- so the new
    events are left without a "callback" key rather than fabricating a fake one.

Usage:
    python splice_b3_trace_into_pool.py <source_pool.json> <out_augmented_pool.json>
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
B3_TRACE_PATH = HERE.parent / "data" / "b3_deferred_repair_candidate_trace.json"


def main():
    if len(sys.argv) != 3:
        print("usage: splice_b3_trace_into_pool.py <source_pool.json> <out_augmented_pool.json>")
        sys.exit(1)
    src_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])

    if out_path.resolve() == src_path.resolve():
        print("REFUSING: output path must differ from source pool (never overwrite an original).")
        sys.exit(1)
    if out_path.exists():
        print(f"REFUSING: output path already exists ({out_path}); pick a fresh name.")
        sys.exit(1)

    b3_trace = json.loads(B3_TRACE_PATH.read_text(encoding="utf-8"))
    assert isinstance(b3_trace, list) and len(b3_trace) == 23, (
        f"expected the validated 23-event B3 trace, got {len(b3_trace)} events"
    )
    assert all(set(ev.keys()) == {"data"} for ev in b3_trace), (
        "B3 candidate trace events must be the plain {'data': ...} shape (no stray keys)"
    )

    pool = json.loads(src_path.read_text(encoding="utf-8"))
    assert isinstance(pool, list), "pool file must be a JSON array of traces"
    original_size = len(pool)

    augmented = pool + [b3_trace]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(augmented), encoding="utf-8")

    print(f"source pool traces: {original_size}")
    print(f"augmented pool traces: {len(augmented)} (new trace at index {original_size})")
    print(f"wrote: {out_path}")
    print(f"source untouched: {src_path}")


if __name__ == "__main__":
    main()
