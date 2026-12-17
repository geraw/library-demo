"""
Phase 23 Section 10 (reachability audit for the feature catalog) - replays every trace in a real
generated pool against the reference SUT and reports, per feature, how many traces observed it
EMPIRICALLY (as opposed to merely LOGICALLY_REACHABLE on paper). Mirrors library-demo's
established reachability-reporting discipline (Phase 14B Section 10).
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from booking_replay_driver import load_trace, replay_full_trace, reset_sut  # noqa: E402
from booking_features import extract_features_from_replay, BASIC_FEATURES, SUSPICIOUS_FEATURES  # noqa: E402

BASE_URL = "http://127.0.0.1:23252"


def main(trace_file: str):
    with open(trace_file, encoding="utf-8") as f:
        traces = json.load(f)
    per_trace_features = []
    for i in range(len(traces)):
        events = load_trace(trace_file, i)
        reset_sut(BASE_URL)
        log, id_map, checks = replay_full_trace(events, BASE_URL)
        feats = extract_features_from_replay(log)
        per_trace_features.append(feats)

    all_features = BASIC_FEATURES + SUSPICIOUS_FEATURES
    print(f"{len(traces)} traces replayed from {trace_file}\n")
    print(f"{'feature':48s} {'kind':11s} observed_in")
    for f in all_features:
        kind = "BASIC" if f in BASIC_FEATURES else "SUSPICIOUS"
        count = sum(1 for feats in per_trace_features if f in feats)
        status = "EMPIRICALLY_OBSERVED" if count > 0 else "NOT_OBSERVED_WITHIN_BUDGET"
        print(f"{f:48s} {kind:11s} {count}/{len(traces)}  {status}")
    return per_trace_features


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "pilot_traces", "diagnostic_pool.json")
    main(path)
