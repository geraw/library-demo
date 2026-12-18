"""Builds the manifest consumed by aggregate_3fault.py from every candidate under raw_ensembles/."""
import json
import re
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]
rows = []
for ens in sorted((PILOT / "raw_ensembles").glob("*.json")):
    name = ens.stem
    track = "track1_natural" if name.startswith("track1_") else "track2_fault_relevant"
    m = re.search(r"size(\d+)_pool(\d+)_(.+)", name)
    size, pool_id, method = int(m.group(1)), int(m.group(2)), m.group(3)
    score_file = PILOT / "raw_results" / f"{name}_score.json"
    result_file = PILOT / "raw_results" / f"{name}_result.json"
    if not (score_file.is_file() and result_file.is_file()):
        print("SKIP (missing files):", name)
        continue
    rows.append({
        "candidate_id": name, "track": track, "size": size, "pool_id": pool_id, "method": method,
        "score_file": str(score_file), "result_file": str(result_file),
    })
out = PILOT / "raw_results" / "manifest.json"
out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
print(f"wrote {len(rows)} candidates to {out}")
