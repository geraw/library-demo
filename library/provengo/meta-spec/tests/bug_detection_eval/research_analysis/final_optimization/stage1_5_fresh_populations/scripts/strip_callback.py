"""Strips the unused `callback` field (a base64-serialized Java Rhino continuation object, the
real cause of raw `provengo sample` output being ~30-35MB PER TRACE) from a raw samples.json file,
keeping only each event's `data` field -- confirmed, across this entire research campaign's prior
sessions, to be the ONLY field any real consumer (extractor, fault adapters, ranking selection,
the evaluator) ever reads. This is a lossless transformation for every purpose this research line
has ever used trace data for; it is NOT applied to any protected/original file, only to a fresh
scratch file this session generated itself.

Usage: python strip_callback.py <raw_samples.json> <out_lean.json>
"""
import json
import sys
from pathlib import Path


def main():
    raw_path, out_path = sys.argv[1], sys.argv[2]
    raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    # raw is a list of traces; each trace is a list of events; "callback" is nested INSIDE
    # event["data"] (confirmed by direct inspection of the real raw output -- NOT a sibling key of
    # "data" as an earlier draft of this script wrongly assumed, which produced a 1.0x "reduction").
    def strip_event(ev):
        d = dict(ev.get("data") or {})
        d.pop("callback", None)
        out = dict(ev)
        out["data"] = d
        return out
    lean = [[strip_event(ev) for ev in trace] for trace in raw]
    Path(out_path).write_text(json.dumps(lean), encoding="utf-8")
    raw_bytes = Path(raw_path).stat().st_size
    lean_bytes = Path(out_path).stat().st_size
    print(json.dumps({"n_traces": len(lean), "raw_bytes": raw_bytes, "lean_bytes": lean_bytes,
                       "reduction_ratio": round(raw_bytes / max(lean_bytes, 1), 1)}))


if __name__ == "__main__":
    main()
