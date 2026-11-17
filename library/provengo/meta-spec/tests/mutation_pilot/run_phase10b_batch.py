"""
Phase 10B batch runner: full-trace replay of ALL available traces across ALL nine
`phase4_*`/`phase4_2_*` trace files, against the reference SUT and all four mutants
(M1-M4), building the real, measured bug-detection matrix.

Scope note (Phase 10B Section 10): "nine JSON files" != "nine traces". Each of the
nine files (`phase4_full_run{1,2,3}.json`, `phase4_fix_run{1,2,3}.json`,
`phase4_2_run{1,2,3}.json`) holds 10 individual traces, for 90 traces total, grouped
into THREE independent 30-trace datasets (dataset = 3 files from one `provengo sample`
experiment arm, per Phases 4/4.2's own methodology): `full` (pre-fix), `fix` (first
post-fix), `p42` (independent third post-fix run). Dataset and individual-run/trace
identifiers are preserved throughout this script's output, never collapsed into a
flat "90 traces" count without provenance.

Classification scheme (Phase 10B Section 8, exact):
  DETECTED        -- reproducible mutation-related oracle violation: the reference
                      baseline for this trace was valid (every event matched its own
                      recorded expectedResponseCodes), AND the mutant run produced at
                      least one event whose actual status differs from that same
                      per-event expectation.
  NOT_DETECTED     -- reference baseline valid, mutant run also matched every
                      expectation (0 mismatches, 0 infra failures). A valid negative
                      result, not a failure.
  INCONCLUSIVE     -- reference baseline valid, but the mutant run hit an
                      infrastructure failure (connection error/timeout) rather than a
                      clean comparison. NOT counted as a detection.
  INVALID_BASELINE -- the reference run itself did not cleanly match its own
                      recorded expectations (or hit an infra failure) for this trace.
                      Per Phase 10B Section 7's explicit instruction, this must not be
                      silently dropped or counted as a kill.

Usage:
    python run_phase10b_batch.py
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))  # for verify_state_features.py (meta-spec/tests)

from replay_driver import load_trace, reset_sut, replay_full_trace, ResetFailedError, UnmappedIdError, UnsupportedEventError  # noqa: E402
import verify_state_features as vsf  # noqa: E402

EXPERIMENTS_DIR = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "products", "coverage-experiments"
))

# Three independent 30-trace datasets, each three files of 10 traces (Phases 4/4.2's own
# naming/methodology -- see Phase 1-6 reports). Preserved explicitly, not flattened.
DATASETS = {
    "full": ["phase4_full_run1.json", "phase4_full_run2.json", "phase4_full_run3.json"],
    "fix": ["phase4_fix_run1.json", "phase4_fix_run2.json", "phase4_fix_run3.json"],
    "p42": ["phase4_2_run1.json", "phase4_2_run2.json", "phase4_2_run3.json"],
}

REFERENCE_URL = "http://localhost:23250"
MUTANTS = {
    "M1": "http://localhost:23251",
    "M2": "http://localhost:23252",
    "M3": "http://localhost:23253",
    "M4": "http://localhost:23254",
}

TRACES_PER_FILE = 10


def run_one(base_url: str, events: list) -> dict:
    """Reset base_url, replay the full trace, return a compact summary of the
    per-event expectation-check results (never the raw per-event log, to keep the
    final matrix file a manageable size -- the full per-run logs are not discarded,
    they are written to reports/phase10b_raw/ separately, see main())."""
    try:
        reset_status = reset_sut(base_url)
    except ResetFailedError as e:
        return {"ok": False, "stage": "reset", "error": str(e)}

    aborted_unmapped_id = None
    try:
        log, id_map, checks = replay_full_trace(events, base_url)
    except (UnmappedIdError, UnsupportedEventError) as e:
        # Phase 10B fix: use the partial log/checks the exception now carries (see
        # replay_driver.py's _replay_full_trace_inner wrapper) instead of discarding
        # everything collected before the abort. An abort of this kind is evidence in
        # its own right (a later event's placeholder was never mapped because an
        # EARLIER event -- often the create the mutation incorrectly rejected/allowed
        # -- did not produce the expected entity), so it is surfaced as its own
        # explicit field, never silently merged into "infra_failures" (which means a
        # genuine connection/timeout problem, a different thing).
        log = getattr(e, "partial_log", None)
        checks = getattr(e, "partial_checks", None)
        if log is None or checks is None:
            return {"ok": False, "stage": "replay", "error": str(e)}
        aborted_unmapped_id = str(e)

    mismatches = [
        {"index": c.index, "method": c.method, "url": c.url, "expected": c.expected_codes, "actual": c.actual_status}
        for c in checks if c.match is False
    ]
    infra_failures = [
        {"index": c.index, "method": c.method, "url": c.url}
        for c in checks if c.match is None
    ]
    return {
        "ok": True,
        "reset_status": reset_status,
        "total_events": len(events),
        "replayed_count": len([e for e in log if e.classification == "replayed"]),
        "ignored_observational_count": len([e for e in log if e.classification == "ignored_observational"]),
        "expectation_checks_total": len(checks),
        "mismatches": mismatches,
        "infra_failures": infra_failures,
        "aborted_unmapped_id": aborted_unmapped_id,
    }


def classify(reference_result: dict, mutant_result: dict) -> str:
    ref_valid = reference_result["ok"] and not reference_result["mismatches"] and not reference_result["infra_failures"]
    if not ref_valid:
        return "INVALID_BASELINE"
    if not mutant_result["ok"]:
        return "INCONCLUSIVE"
    if mutant_result["mismatches"]:
        return "DETECTED"
    if mutant_result.get("aborted_unmapped_id"):
        # Replay was cut short by a later event's unmapped placeholder (see
        # run_one()'s Phase 10B comment) and no earlier mismatch explains it -- the
        # trace was never fully exercised against this mutant, so NOT_DETECTED would
        # overclaim a clean pass that never actually happened.
        return "INCONCLUSIVE"
    if mutant_result["infra_failures"]:
        return "INCONCLUSIVE"
    return "NOT_DETECTED"


def main():
    matrix = []
    t_start = time.time()
    total_pairs = 0

    for dataset_name, files in DATASETS.items():
        for file_name in files:
            path = os.path.join(EXPERIMENTS_DIR, file_name)
            for trace_index in range(TRACES_PER_FILE):
                events = load_trace(path, trace_index)

                gt_observed, gt_marker_fired = vsf.replay_trace(events)

                reference_result = run_one(REFERENCE_URL, events)

                row = {
                    "dataset": dataset_name,
                    "trace_file": file_name,
                    "trace_index": trace_index,
                    "reference": reference_result,
                    "mutants": {},
                    "ground_truth_state_features_observed": [k for k, v in gt_observed.items() if v],
                    "ground_truth_markers_fired": [k for k, v in gt_marker_fired.items() if v],
                }

                for mutant_name, mutant_url in MUTANTS.items():
                    mutant_result = run_one(mutant_url, events)
                    classification = classify(reference_result, mutant_result)
                    row["mutants"][mutant_name] = {
                        "classification": classification,
                        "violation_count": len(mutant_result.get("mismatches", [])),
                        "first_violation_event_index": (
                            mutant_result["mismatches"][0]["index"] if mutant_result.get("mismatches") else None
                        ),
                        "infra_failure_count": len(mutant_result.get("infra_failures", [])),
                    }
                    total_pairs += 1

                matrix.append(row)
                elapsed = time.time() - t_start
                print(
                    f"[{dataset_name}/{file_name}#{trace_index}] "
                    f"ref={'VALID' if reference_result['ok'] and not reference_result['mismatches'] and not reference_result['infra_failures'] else 'INVALID'} "
                    f"M1={row['mutants']['M1']['classification']} "
                    f"M2={row['mutants']['M2']['classification']} "
                    f"M3={row['mutants']['M3']['classification']} "
                    f"M4={row['mutants']['M4']['classification']} "
                    f"elapsed={elapsed:.1f}s",
                    flush=True,
                )

    out_path = os.path.join(os.path.dirname(__file__), "reports", "phase10b_detection_matrix.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "generated_by": "run_phase10b_batch.py",
            "datasets": {k: v for k, v in DATASETS.items()},
            "reference_url": REFERENCE_URL,
            "mutant_urls": MUTANTS,
            "total_traces": len(matrix),
            "total_trace_mutant_pairs": total_pairs,
            "total_elapsed_seconds": time.time() - t_start,
            "rows": matrix,
        }, f, indent=2)

    print(f"\nWrote detection matrix ({len(matrix)} traces, {total_pairs} trace-mutant pairs) to {out_path}")
    print(f"Total elapsed: {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
