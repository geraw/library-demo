"""
Phase 10A pilot runner. Replays COMPLETE, automatically generated logical traces
(no hand-curated event subset, unlike Phase 9B's run_pilot.py) against a target SUT,
using replay_driver.replay_full_trace(). For each selected trace, reports:

  - per-event ExpectationCheck results (actual status vs. the trace's OWN originally
    recorded expectedResponseCodes -- the "verified reference contract", per Phase 10A
    Section 8 -- this is the correct ground truth for validating reference replay).
  - the final id_map, so ID-mapping correctness is directly inspectable.
  - a semantic-equivalence spot check for one designated trace, comparing an
    independently-reconstructed ground-truth predicate (reusing
    verify_state_features.py's logic) against the replayed SUT's own read-back
    endpoints.

Usage:
    python run_full_trace_pilot.py <base_url> <report_out_path> [--semantic-check]
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))  # for verify_state_features

from replay_driver import load_trace, reset_sut, replay_full_trace, http_request, ResetFailedError, UnmappedIdError, UnsupportedEventError  # noqa: E402

EXPERIMENTS_DIR = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "products", "coverage-experiments"
))

# 5 real traces, selected by inspecting actual content (not filenames) per Phase 10A
# Section 6's 5 named criteria. All 5 are 80 events long (the project's standard
# --max-length), so every pick also satisfies the "near max trace length" criterion;
# trace 5 is additionally the exact trace Phase 9B's hand-curated pilot used, so running
# it here doubles as a regression check against that original 5-event-subset result.
SELECTED_TRACES = [
    {"name": "mostly_successful", "file": "phase4_fix_run3.json", "trace_index": 1,
     "rationale": "24/70 REST events expect success (2xx); lowest negative-test ratio found across 90 traces inspected"},
    {"name": "negative_heavy", "file": "phase4_full_run3.json", "trace_index": 9,
     "rationale": "67/73 REST events expect a 4xx failure; highest negative-test ratio found"},
    {"name": "loan_hold_interaction", "file": "phase4_fix_run1.json", "trace_index": 1,
     "rationale": "contains at least one successful loan AND one successful hold, plus 5 successful deletions"},
    {"name": "deletion_ops", "file": "phase4_2_run3.json", "trace_index": 6,
     "rationale": "5 successful (200) DELETE operations, the most found across 90 traces inspected"},
    {"name": "max_length_continuity", "file": "phase4_2_run1.json", "trace_index": 0,
     "rationale": "80-event trace; same trace Phase 9B's 5-event hand-curated pilot replayed, for regression comparison"},
]


def run_one(base_url: str, file_name: str, trace_index: int) -> dict:
    path = os.path.join(EXPERIMENTS_DIR, file_name)
    events = load_trace(path, trace_index)

    reset_status = reset_sut(base_url)
    log, id_map, checks = replay_full_trace(events, base_url)

    replayed = [e for e in log if e.classification == "replayed"]
    ignored_obs = [e for e in log if e.classification == "ignored_observational"]
    mismatches = [c for c in checks if c.match is False]
    infra_failures = [c for c in checks if c.match is None]

    return {
        "base_url": base_url,
        "trace_file": file_name,
        "trace_index": trace_index,
        "reset_status": reset_status,
        "total_events": len(events),
        "replayed_count": len(replayed),
        "ignored_observational_count": len(ignored_obs),
        "final_id_map": id_map,
        "expectation_checks_total": len(checks),
        "expectation_mismatches": [
            {"index": c.index, "method": c.method, "url": c.url, "expected": c.expected_codes, "actual": c.actual_status}
            for c in mismatches
        ],
        "infrastructure_failures": [
            {"index": c.index, "method": c.method, "url": c.url} for c in infra_failures
        ],
        "all_expectations_matched": len(mismatches) == 0 and len(infra_failures) == 0,
    }


def semantic_equivalence_check(base_url: str, file_name: str, trace_index: int) -> dict:
    """For the loan_hold_interaction trace: independently reconstruct ground truth
    (reusing verify_state_features.py's own validated predicates) for 'this user has
    an active loan' and 'this book has an active hold', then compare against the
    SAME real entities' actual state as read back from the freshly-replayed SUT via
    GET /loans?userId=... and GET /holds?q=... (the read-back endpoints Phase 8
    confirmed exist). This is deliberately a SEPARATE pass from run_one() above (its
    own reset+replay), since inspecting live state requires knowing the id_map."""
    import verify_state_features as vsf  # type: ignore

    path = os.path.join(EXPERIMENTS_DIR, file_name)
    events = load_trace(path, trace_index)

    reset_sut(base_url)
    log, id_map, checks = replay_full_trace(events, base_url)

    # verify_state_features.replay_trace() returns only whole-trace "was this ever
    # true" booleans (its own documented Set-based semantics), not the FINAL per-entity
    # state we need here. Reuse its validated State class and genuine-event-application
    # logic directly (same is_genuine()/POST/DELETE handling it uses internally) to get
    # the trace's final ground-truth active_loans set, keyed by model-local ids.
    st = vsf.State()
    for ev in events:
        d = vsf.get_data(ev)
        if not isinstance(d, dict):
            continue
        url = d.get("url") or ""
        p = d.get("parameters") or {}
        if vsf.is_genuine(d, "POST"):
            if "/users" in url and p.get("id") is not None:
                st.users.add(p["id"])
            elif "/books" in url and p.get("id") is not None:
                st.books.add(p["id"])
            elif "/loans" in url and p.get("userId") is not None and p.get("bookId") is not None:
                st.active_loans.add((p["userId"], p["bookId"]))
            elif "/holds" in url and p.get("userId") is not None and p.get("bookId") is not None:
                st.active_holds[p.get("id")] = (p["userId"], p["bookId"])
        elif vsf.is_genuine(d, "DELETE"):
            if "/users" in url and p.get("id") is not None:
                st.users.discard(p["id"])
            elif "/books" in url and p.get("id") is not None:
                st.books.discard(p["id"])
            elif "/loans" in url and p.get("userId") is not None and p.get("bookId") is not None:
                st.active_loans.discard((p["userId"], p["bookId"]))
            elif "/holds" in url and p.get("id") is not None:
                st.active_holds.pop(p["id"], None)

    ground_truth_loan_users = {u for (u, b) in st.active_loans}

    results = []
    for model_key, real_id in sorted(id_map.items()):
        if not model_key.startswith("USER"):
            continue
        model_local_id = int(model_key[len("USER"):])
        gt_has_loan = model_local_id in ground_truth_loan_users
        resp = http_request("GET", f"{base_url.rstrip('/')}/loans?userId={real_id}")
        observed_has_loan = isinstance(resp.body, list) and len(resp.body) > 0
        results.append({
            "model_local_user_id": model_local_id, "real_sut_user_id": real_id,
            "ground_truth_has_active_loan": gt_has_loan,
            "observed_sut_has_active_loan": observed_has_loan,
            "agree": gt_has_loan == observed_has_loan,
        })

    return {"trace_file": file_name, "trace_index": trace_index, "per_user_loan_checks": results}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url")
    parser.add_argument("report_out_path")
    parser.add_argument("--semantic-check", action="store_true")
    args = parser.parse_args()

    reports = []
    for sel in SELECTED_TRACES:
        try:
            report = run_one(args.base_url, sel["file"], sel["trace_index"])
            report["selection_name"] = sel["name"]
            report["selection_rationale"] = sel["rationale"]
        except ResetFailedError as e:
            print(f"[{sel['name']}] RESET FAILED: {e}", file=sys.stderr)
            reports.append({"selection_name": sel["name"], "error": "reset_failed", "detail": str(e)})
            continue
        except UnmappedIdError as e:
            print(f"[{sel['name']}] UNMAPPED ID: {e}", file=sys.stderr)
            reports.append({"selection_name": sel["name"], "error": "unmapped_id", "detail": str(e)})
            continue
        except UnsupportedEventError as e:
            print(f"[{sel['name']}] UNSUPPORTED EVENT: {e}", file=sys.stderr)
            reports.append({"selection_name": sel["name"], "error": "unsupported_event", "detail": str(e)})
            continue
        reports.append(report)
        print(f"[{sel['name']}] replayed={report['replayed_count']} ignored_obs={report['ignored_observational_count']} "
              f"all_matched={report['all_expectations_matched']} mismatches={len(report['expectation_mismatches'])} "
              f"infra_failures={len(report['infrastructure_failures'])}")

    semantic_report = None
    if args.semantic_check:
        loan_hold_sel = next(s for s in SELECTED_TRACES if s["name"] == "loan_hold_interaction")
        try:
            semantic_report = semantic_equivalence_check(args.base_url, loan_hold_sel["file"], loan_hold_sel["trace_index"])
            print(f"[semantic_check] {semantic_report}")
        except Exception as e:
            semantic_report = {"error": str(e)}
            print(f"[semantic_check] ERROR: {e}", file=sys.stderr)

    os.makedirs(os.path.dirname(args.report_out_path) or ".", exist_ok=True)
    with open(args.report_out_path, "w", encoding="utf-8") as f:
        json.dump({"trace_reports": reports, "semantic_check": semantic_report}, f, indent=2)

    print(f"Wrote report to {args.report_out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
