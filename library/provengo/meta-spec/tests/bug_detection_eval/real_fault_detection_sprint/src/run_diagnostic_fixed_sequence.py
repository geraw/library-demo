"""Diagnostic track (Phase F, "Specific sequence support"), kept explicitly SEPARATE from the
primary natural-candidate experiment. Re-runs the existing, unmodified
`run_paired_validation.py` / `fault_oracles.py` / `sut_launcher.py` for the 12 faults with a
registered, already-validated oracle (B1,B4,B5,B6,F1-F6,C1,C3), to reconfirm -- freshly, this
sprint, not by citation alone -- that the doctoral infrastructure still reproduces its previously
reported VALIDATED_DETECTED verdicts with zero false positives on any healthy run. This uses
each fault's own hand-crafted, PROVEN trigger sequence (from GuidedReachabilityProbe.java /
ORACLE_VALIDATION_REPORT.md), NOT the fresh natural candidates -- per the brief's explicit
instruction, these two tracks are never mixed, and no ranking method receives credit for this
track's results.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(EVAL_DIR))
import run_paired_validation as rpv  # noqa: E402

SPRINT_DIR = Path(__file__).resolve().parents[1]


def main():
    t0 = time.time()
    summary = rpv.main()
    elapsed = time.time() - t0
    out = {
        "elapsed_s": round(elapsed, 2),
        "num_faults": len(summary),
        "verdicts": {p["fault_id"]: p["verdict"] for p in summary},
        "full_results": summary,
    }
    (SPRINT_DIR / "results" / "diagnostic_fixed_sequence_result.json").write_text(
        json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(f"\nDiagnostic track complete in {elapsed:.1f}s.")
    for fid, v in out["verdicts"].items():
        print(f"  {fid}: {v}")


if __name__ == "__main__":
    main()
