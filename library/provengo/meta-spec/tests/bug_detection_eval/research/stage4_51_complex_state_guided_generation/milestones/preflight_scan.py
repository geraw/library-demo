"""Stage 4.51 section 8 (structural preflight): scans every trace in every pool of every arm
(A natural, B motif-guided, C seeded) against all six B1-B6 milestone trackers, WITHOUT running
any real SUT. This is cheap triage only -- it identifies which traces are even structurally
worth spending real-SUT replay cost on (reaching level 5/5, "complete activation opportunity"),
and reports the milestone-level distribution for every other trace so partial progress is
visible but never counted as detection.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
POOLS_DIR = STAGE_DIR / "data" / "pools"

sys.path.insert(0, str(HERE))
from trackers import TRACKERS  # noqa: E402

FAULTS = ["B1", "B2", "B3", "B4", "B5", "B6"]
ARMS = ["A", "B", "C"]


def load_pool(arm, pool_idx):
    p = POOLS_DIR / f"arm_{arm}" / f"pool_{pool_idx}.json"
    return json.loads(p.read_text())


def main():
    results = {}
    candidates = []  # (arm, pool_idx, trace_idx, fault) reaching level 5
    level_histogram = {arm: {f: [0] * 6 for f in FAULTS} for arm in ARMS}

    for arm in ARMS:
        results[arm] = {}
        for pool_idx in range(1, 6):
            traces = load_pool(arm, pool_idx)
            pool_results = []
            for t_idx, trace in enumerate(traces):
                per_fault = {}
                for fault in FAULTS:
                    r = TRACKERS[fault](trace)
                    per_fault[fault] = r["level"]
                    level_histogram[arm][fault][r["level"]] += 1
                    if r["level"] == r["max_level"]:
                        candidates.append({
                            "arm": arm, "pool": pool_idx, "trace_idx": t_idx,
                            "fault": fault, "level": r["level"], "detail": r["detail"],
                        })
                pool_results.append(per_fault)
            results[arm][pool_idx] = pool_results

    out = {
        "level_histogram": level_histogram,
        "level5_candidates": candidates,
        "n_level5_candidates": len(candidates),
    }
    (STAGE_DIR / "data" / "preflight_scan_result.json").write_text(json.dumps(out, indent=2))

    print("Milestone level histograms (counts of traces at level 0..5), per arm per fault:")
    for arm in ARMS:
        print(f"\n  Arm {arm}:")
        for fault in FAULTS:
            hist = level_histogram[arm][fault]
            print(f"    {fault}: {hist}")

    print(f"\nTotal level-5 (complete activation opportunity) candidates found: {len(candidates)}")
    for c in candidates:
        print(f"  arm={c['arm']} pool={c['pool']} trace_idx={c['trace_idx']} fault={c['fault']}")


if __name__ == "__main__":
    main()
