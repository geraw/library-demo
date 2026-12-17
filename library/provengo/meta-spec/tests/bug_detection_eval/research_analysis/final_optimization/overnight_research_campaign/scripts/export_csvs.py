"""Exports PER_POOL_RESULTS.csv and PER_FAULT_DETECTION_MATRIX.csv from whatever real evaluation
JSONs exist on disk at the time it's run (safe to rerun as the background replay process produces
more) -- never hand-transcribed, always generated from the actual evaluation records."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
EVAL_DIR = CAMPAIGN / "data" / "evaluations"
REPORTS = CAMPAIGN / "reports"

ALL_FAULTS = ["B1", "B2", "B3", "B4", "B5", "B6", "F1", "F2", "F3", "F4", "F5", "F6", "C1", "C2", "C3"]

rows = []
for pool_dir in sorted(EVAL_DIR.iterdir(), key=lambda p: int(p.name.split("_")[1])):
    pool_idx = int(pool_dir.name.split("_")[1])
    for f in sorted(pool_dir.glob("eval_*.json")):
        d = json.loads(f.read_text())
        rows.append({
            "pool": pool_idx, "functions": f.stem.replace("eval_", ""),
            "indices": ",".join(map(str, d["indices"])),
            "n_detected": len(d["detected"]), "detected": ";".join(d["detected"]),
            "n_applicable_evaluated": len(d["applicable_evaluated"]),
            "status_by_fault": d["status_by_fault"],
        })

with open(REPORTS / "PER_POOL_RESULTS.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["pool", "functions", "indices", "n_detected", "detected", "n_applicable_evaluated"])
    for r in rows:
        w.writerow([r["pool"], r["functions"], r["indices"], r["n_detected"], r["detected"], r["n_applicable_evaluated"]])

with open(REPORTS / "PER_FAULT_DETECTION_MATRIX.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["pool", "functions"] + ALL_FAULTS)
    for r in rows:
        w.writerow([r["pool"], r["functions"]] + [r["status_by_fault"].get(f, "NOT_EVALUATED") for f in ALL_FAULTS])

print(f"Exported {len(rows)} (pool, ensemble) records across {len({r['pool'] for r in rows})} pools.")
