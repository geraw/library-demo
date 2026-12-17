"""Stage 4.51 section 5: measures, across every trace in every pool of every arm (A/B/C),
the occurrence of the three official States (4, 5, 9) and the three new motifs (A, B, C),
then reports:
  - raw occurrence frequency of each, per arm
  - pairwise overlap/redundancy between each State and each Motif (how often they co-occur)
  - how many traces have a motif present but NO official state present (motifs catching
    structure the official 3-State model does not), and vice versa
This is fault-independent and SUT-free (no replay) -- purely about trace structure.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
POOLS_DIR = STAGE_DIR / "data" / "pools"

sys.path.insert(0, str(STAGE_DIR / "motifs"))
sys.path.insert(0, str(HERE))
import motif_a_relationship_chain as MA  # noqa: E402
import motif_b_deferred_effect as MB  # noqa: E402
import motif_c_reuse_after_release as MC  # noqa: E402
from official_states_detector import STATE_DETECTORS  # noqa: E402

ARMS = ["A", "B", "C"]


def load_all_traces(arm):
    traces = []
    for pool_idx in range(1, 6):
        traces.extend(json.loads((POOLS_DIR / f"arm_{arm}" / f"pool_{pool_idx}.json").read_text()))
    return traces


def main():
    per_arm_rows = {}
    for arm in ARMS:
        traces = load_all_traces(arm)
        rows = []
        for trace in traces:
            row = {
                "state4": STATE_DETECTORS["state4"](trace)["present"],
                "state5": STATE_DETECTORS["state5"](trace)["present"],
                "state9": STATE_DETECTORS["state9"](trace)["present"],
                "motif_a": MA.present(trace),
                "motif_b": MB.present(trace),
                "motif_c": MC.present(trace),
            }
            rows.append(row)
        per_arm_rows[arm] = rows

    report = {"n_traces_per_arm": {arm: len(rows) for arm, rows in per_arm_rows.items()}}
    keys = ["state4", "state5", "state9", "motif_a", "motif_b", "motif_c"]

    occurrence = {}
    for arm, rows in per_arm_rows.items():
        occurrence[arm] = {k: sum(1 for r in rows if r[k]) for k in keys}
    report["occurrence_counts"] = occurrence

    redundancy = {}
    for arm, rows in per_arm_rows.items():
        n = len(rows)
        table = {}
        for sk in ["state4", "state5", "state9"]:
            for mk in ["motif_a", "motif_b", "motif_c"]:
                both = sum(1 for r in rows if r[sk] and r[mk])
                motif_only = sum(1 for r in rows if r[mk] and not r[sk])
                state_only = sum(1 for r in rows if r[sk] and not r[mk])
                neither = n - both - motif_only - state_only
                table[f"{sk}_vs_{mk}"] = {
                    "both": both, "motif_only_no_state": motif_only,
                    "state_only_no_motif": state_only, "neither": neither,
                }
        redundancy[arm] = table
    report["state_vs_motif_overlap"] = redundancy

    out_path = STAGE_DIR / "data" / "state_motif_occurrence_redundancy.json"
    out_path.write_text(json.dumps(report, indent=2))

    print("Occurrence counts (of N traces per arm):")
    for arm, counts in occurrence.items():
        n = report["n_traces_per_arm"][arm]
        print(f"  Arm {arm} (n={n}): " + ", ".join(f"{k}={v}" for k, v in counts.items()))

    print("\nKey redundancy figures (motif present but NO matching official state -- i.e. the "
          "motif catches structure the 3-State model misses):")
    for arm in ARMS:
        for sk in ["state4", "state5", "state9"]:
            for mk in ["motif_a", "motif_b", "motif_c"]:
                cell = redundancy[arm][f"{sk}_vs_{mk}"]
                if cell["motif_only_no_state"] > 0:
                    print(f"  Arm {arm}: {mk} present without {sk} in "
                          f"{cell['motif_only_no_state']}/{report['n_traces_per_arm'][arm]} traces")

    print(f"\nWrote full report to {out_path}")


if __name__ == "__main__":
    main()
