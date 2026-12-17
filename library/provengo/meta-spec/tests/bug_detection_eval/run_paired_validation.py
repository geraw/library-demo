"""Controlled healthy/faulty paired validation (Task 6).

For each fault with a registered oracle (`fault_oracles.ORACLES`), starts (A) the healthy SUT
(fault disabled) on a fresh port with a fresh in-memory database, runs the oracle's trigger
sequence, then starts (B) the SAME SUT family with exactly that one fault enabled on a different
fresh port with its own fresh database, and runs the identical sequence again. Each SUT process
is a brand-new subprocess per run (never reused across runs), so there is no cross-run
contamination: no shared process, no shared in-memory state, and `/reset` is additionally called
as the first step of every oracle function regardless.

C2 is deliberately excluded (no oracle registered -- see fault_oracles.py).

Prints one line per fault/arm and a final JSON summary (also returned) for the report to quote
verbatim. Infrastructure errors are caught and recorded distinctly from business-rule results,
never silently folded into "not detected" or "detected".
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fault_oracles as fo  # noqa: E402
import sut_launcher as sl  # noqa: E402

FAMILY_STARTERS = {
    "literature_v003": lambda arm: sl.start_literature_v003(arm),
    "netbox_gitea": lambda arm: sl.start_netbox_gitea(arm),
    "featurefuzz": lambda arm: sl.start_featurefuzz(arm),
}

HEALTHY_ARM = {"literature_v003": "baseline", "netbox_gitea": None, "featurefuzz": None}


FAULT_FAMILY = {
    "B1": ("B", "literature_v003"), "B2": ("B", "literature_v003"), "B3": ("B", "literature_v003"),
    "B4": ("B", "literature_v003"), "B5": ("B", "literature_v003"), "B6": ("B", "literature_v003"),
    "F1": ("F", "netbox_gitea"), "F2": ("F", "netbox_gitea"), "F3": ("F", "netbox_gitea"),
    "F4": ("F", "netbox_gitea"), "F5": ("F", "netbox_gitea"), "F6": ("F", "netbox_gitea"),
    "C1": ("C(FeatureFuzz)", "featurefuzz"), "C3": ("C(FeatureFuzz)", "featurefuzz"),
}


def run_one(fault_id: str, faulty: bool) -> dict:
    check_fn = fo.ORACLES[fault_id]
    probe = check_fn.__doc__.split("\n")[0]
    family_lit, sut_family = FAULT_FAMILY[fault_id]

    arm = (("F" + fault_id[1:]) if faulty and sut_family == "netbox_gitea" else
           (fault_id if faulty and sut_family == "featurefuzz" else
            (fault_id if faulty and sut_family == "literature_v003" else
             HEALTHY_ARM[sut_family])))

    record = {
        "fault_id": fault_id, "family": family_lit, "sut_family": sut_family,
        "arm": arm, "mode": "faulty" if faulty else "healthy",
        "trigger_doc": probe,
    }
    try:
        with FAMILY_STARTERS[sut_family](arm) as sut:
            record["base_url"] = sut.base_url
            record["reproduce_command"] = _reproduce_command(sut_family, arm, sut.port)
            result = check_fn(fo.Client(sut.base_url))
            record.update({
                "reachable": result.reachable,
                "activated": result.activated,
                "observable_difference": result.observable_difference,
                "detected": result.detected,
                "violated_invariant": result.violated_invariant,
                "evidence": result.evidence,
                "infra_error": None,
                "exception": None,
            })
    except fo.InfrastructureError as e:
        record.update({"reachable": None, "activated": None, "observable_difference": None,
                        "detected": False, "violated_invariant": "", "evidence": {},
                        "infra_error": str(e), "exception": None})
    except Exception as e:
        record.update({"reachable": None, "activated": None, "observable_difference": None,
                        "detected": False, "violated_invariant": "", "evidence": {},
                        "infra_error": None, "exception": f"{type(e).__name__}: {e}",
                        "traceback": traceback.format_exc()})
    return record


def _reproduce_command(sut_family: str, arm, port: int) -> str:
    if sut_family == "literature_v003":
        return f"python library/mutants-v003/mutants.py --mode {arm} --port {port}"
    if sut_family == "netbox_gitea":
        tail = f" --faults {arm}" if arm else ""
        return (f"python -c \"<virtual-file launcher, see sut_launcher.start_netbox_gitea>\" "
                f"--port {port}{tail}")
    if sut_family == "featurefuzz":
        tail = f" --faults {arm}" if arm else ""
        return (f"python doctoral_sut_copies/library_sut_featurefuzz.py --port {port}{tail}")
    return "?"


def main():
    fault_ids = list(fo.ORACLES.keys())
    summary = []
    for fault_id in fault_ids:
        healthy = run_one(fault_id, faulty=False)
        faulty = run_one(fault_id, faulty=True)
        pair = {"fault_id": fault_id, "healthy": healthy, "faulty": faulty}
        summary.append(pair)

        h_ok = healthy.get("infra_error") is None and healthy.get("exception") is None and not healthy.get("detected")
        f_ok = faulty.get("infra_error") is None and faulty.get("exception") is None and faulty.get("detected")
        verdict = "VALIDATED_DETECTED" if (h_ok and f_ok) else (
            "FALSE_POSITIVE_ON_HEALTHY" if healthy.get("detected") else
            "NOT_DETECTED_ON_FAULTY" if (faulty.get("infra_error") is None and faulty.get("exception") is None) else
            "BLOCKED"
        )
        pair["verdict"] = verdict
        print(f"{fault_id:4s} healthy: detected={healthy.get('detected')} infra_err={healthy.get('infra_error')} exc={healthy.get('exception')}")
        print(f"{fault_id:4s} faulty : detected={faulty.get('detected')} infra_err={faulty.get('infra_error')} exc={faulty.get('exception')} invariant={faulty.get('violated_invariant')!r}")
        print(f"{fault_id:4s} verdict: {verdict}")
        print()

    out_path = Path(__file__).resolve().parent / "paired_validation_results.json"
    out_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(f"Full results written to {out_path}")
    return summary


if __name__ == "__main__":
    main()
