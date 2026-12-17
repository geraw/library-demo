"""
Phase 23 Section 11/12 validation: replay every real generated trace against the (unmutated)
reference booking SUT and verify every event's actual status matches its own recorded
expectation. Mirrors library-demo's Phase 10A validation method exactly (ExpectationCheck
match rate against the reference, not a fixed single-event oracle).
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from booking_replay_driver import load_trace, replay_full_trace, reset_sut  # noqa: E402

BASE_URL = "http://127.0.0.1:23252"


def validate(trace_file: str):
    with open(trace_file, encoding="utf-8") as f:
        traces = json.load(f)
    total_events = 0
    total_mismatches = []
    for i in range(len(traces)):
        events = load_trace(trace_file, i)
        reset_sut(BASE_URL)
        log, id_map, checks = replay_full_trace(events, BASE_URL)
        for c in checks:
            total_events += 1
            if c.match is False:
                total_mismatches.append((i, c.index, c.method, c.url, c.expected_codes, c.actual_status))
    print(f"{trace_file}: {len(traces)} traces, {total_events} REST events replayed, {len(total_mismatches)} mismatches")
    for m in total_mismatches[:20]:
        print("  MISMATCH:", m)
    return total_events, total_mismatches


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "products", "run-source", "samples.json"
    )
    total, mismatches = validate(path)
    sys.exit(1 if mismatches else 0)
