"""Phase F (primary, natural-candidate track): generic B1/F1/F6 detection over every fresh
ensemble in data/ens_*.json, reusing ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py's
evaluate_candidate() UNMODIFIED (imported, not copied) -- the only generic, precondition-agnostic
detector this repo has, per the brief's own established constraint that only B1/F1/F6 are
generically evaluable on arbitrary candidates. Every other validated fault (B4,B5,B6,F2-F5,C1,C3)
is evaluated separately, via the existing fixed-sequence oracles, in the diagnostic track
(run_diagnostic_fixed_sequence.py) -- never mixed into this primary track's candidate pool.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

SPRINT_DIR = Path(__file__).resolve().parents[1]
EVAL_DIR = SPRINT_DIR.parent
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
import evaluate_candidate_3fault as ec3  # noqa: E402

DATA_DIR = SPRINT_DIR / "data"
RESULTS_DIR = SPRINT_DIR / "results"


def main(limit_files=None):
    files = sorted(DATA_DIR.glob("ens_*.json"))
    if limit_files:
        files = files[:limit_files]
    summary = []
    t0 = time.time()
    for f in files:
        out_path = RESULTS_DIR / f"{f.stem}_fault3_result.json"
        if out_path.exists():
            r = json.loads(out_path.read_text(encoding="utf-8"))
            print(f"{f.name}: already evaluated, detected {r['num_detected_of_3']}/3, skipping", flush=True)
            summary.append({"file": f.name, **{k: r[k] for k in ("num_detected_of_3", "fault_detected", "infra_errors", "total_replay_duration_s")}})
            continue
        print(f"=== {f.name} ===", flush=True)
        # evaluate_candidate (unmodified, owned by the prior pilot) only catches per-trace
        # replay exceptions INSIDE replay_full; a SUT subprocess that fails to come up within
        # sut_launcher's own 10s timeout raises OUTSIDE that try/except and would otherwise
        # abort this whole batch. This retry/except wrapper is this sprint's own code, not a
        # change to evaluate_candidate_3fault.py itself -- a transient SUT-startup timeout is
        # recorded as a file-level INFRA_ERROR (never a detection or a miss) and the batch moves
        # on, per the brief's own "never count infrastructure failures as detections" rule.
        attempt_errors = []
        r = None
        for attempt in range(2):
            try:
                r = ec3.evaluate_candidate(str(f), str(out_path))
                break
            except Exception as e:  # noqa: BLE001
                attempt_errors.append(f"{type(e).__name__}: {e}")
                print(f"{f.name}: attempt {attempt + 1} raised {attempt_errors[-1]} -- {'retrying' if attempt == 0 else 'giving up'}", flush=True)
        if r is None:
            summary.append({"file": f.name, "num_detected_of_3": None, "fault_detected": None,
                             "infra_errors": None, "total_replay_duration_s": None,
                             "batch_level_infra_error": attempt_errors})
            print(f"{f.name}: INFRA_ERROR (file-level, both attempts failed), skipping", flush=True)
            continue
        summary.append({"file": f.name, "num_detected_of_3": r["num_detected_of_3"],
                         "fault_detected": r["fault_detected"], "infra_errors": len(r["infra_errors"]),
                         "total_replay_duration_s": r["total_replay_duration_s"]})
        print(f"{f.name}: detected {r['num_detected_of_3']}/3 infra_errors={len(r['infra_errors'])} dur={r['total_replay_duration_s']}s", flush=True)
    elapsed = time.time() - t0
    (RESULTS_DIR / "generic_detection_summary.json").write_text(
        json.dumps({"files_evaluated": len(files), "elapsed_s": round(elapsed, 2), "summary": summary}, indent=2, default=str),
        encoding="utf-8")
    print(f"\nDONE. {len(files)} files, {elapsed:.1f}s total.")


if __name__ == "__main__":
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    main(limit)
