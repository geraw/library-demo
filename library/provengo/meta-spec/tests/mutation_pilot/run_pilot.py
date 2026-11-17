"""
Phase 9B pilot runner. Resets the target SUT, replays the curated loan-overflow
(mutant M1) sequence from a real generated trace, runs the oracle, and writes a
structured JSON execution report.

Usage:
    python run_pilot.py <base_url> <report_out_path> [--repeat N]

Example:
    python run_pilot.py http://localhost:23250 reports/reference_run1.json
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from replay_driver import load_trace, reset_sut, replay, ResetFailedError, UnmappedIdError  # noqa: E402

# The one real generated trace this pilot replays from (read-only source; never modified).
TRACE_PATH = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "products", "coverage-experiments", "phase4_2_run1.json"
))
TRACE_INDEX = 0

# Hand-selected, in-order event indices from trace 0 that form a logically faithful,
# minimal sequence for the loan-exclusivity invariant (see Phase 9B report Section B
# for the full per-event rationale):
#   0  -> POST /books   (create Book, no id refs)                      -> captures BOOK3
#   3  -> POST /users   (create User, no id refs)                      -> captures USER3
#  12  -> POST /loans   {bookId: @{BOOK3}, userId: @{USER3}}           -> first loan, expect 201
#  35  -> POST /books   (create a second Book, no id refs)             -> captures BOOK4
#  46  -> POST /loans   {userId: @{USER3}, bookId: @{BOOK4}, ...}      -> second loan for
#                                                                          the SAME user on a
#                                                                          DIFFERENT, unloaned
#                                                                          book -> oracle event
REPLAY_EVENT_INDICES = [0, 3, 12, 35, 46]
ORACLE_EVENT_INDEX = 46
ORACLE_EXPECTED_STATUS = 400  # "a user with an active loan must be rejected for a second loan"


def run_once(base_url: str) -> dict:
    events = load_trace(TRACE_PATH, TRACE_INDEX)

    reset_status = reset_sut(base_url)

    log, id_map, oracle_result = replay(
        events, base_url, REPLAY_EVENT_INDICES, ORACLE_EVENT_INDEX, ORACLE_EXPECTED_STATUS
    )

    replayed = [e for e in log if e.classification == "replayed"]
    ignored_obs = [e for e in log if e.classification == "ignored_observational"]
    ignored_scope = [e for e in log if e.classification == "ignored_out_of_scope"]

    return {
        "base_url": base_url,
        "trace_path": TRACE_PATH,
        "trace_index": TRACE_INDEX,
        "reset_status": reset_status,
        "total_events_in_trace": len(events),
        "replayed_count": len(replayed),
        "ignored_observational_count": len(ignored_obs),
        "ignored_out_of_scope_count": len(ignored_scope),
        "id_map": id_map,
        "replayed_events": [
            {"index": e.index, **e.detail} for e in replayed
        ],
        "oracle_result": {
            "event_index": oracle_result.event_index,
            "expected_status": oracle_result.expected_status,
            "actual_status": oracle_result.actual_status,
            "classification": oracle_result.classification,
            "note": oracle_result.note,
        } if oracle_result is not None else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url")
    parser.add_argument("report_out_path")
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()

    reports = []
    for i in range(args.repeat):
        try:
            report = run_once(args.base_url)
        except ResetFailedError as e:
            print(f"[run {i}] RESET FAILED: {e}", file=sys.stderr)
            reports.append({"run": i, "error": "reset_failed", "detail": str(e)})
            continue
        except UnmappedIdError as e:
            print(f"[run {i}] UNMAPPED ID: {e}", file=sys.stderr)
            reports.append({"run": i, "error": "unmapped_id", "detail": str(e)})
            continue
        report["run"] = i
        reports.append(report)
        oc = report["oracle_result"]["classification"] if report["oracle_result"] else "NO_ORACLE_RESULT"
        print(f"[run {i}] oracle={oc} actual_status={report['oracle_result']['actual_status'] if report['oracle_result'] else None}")

    os.makedirs(os.path.dirname(args.report_out_path) or ".", exist_ok=True)
    with open(args.report_out_path, "w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2)

    print(f"Wrote {len(reports)} run report(s) to {args.report_out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
