"""Synthetic test fixture only. Mimics evaluate_selected_ensemble_v4.py's EXACT CLI contract
(pool_path, select_path, label, out_path positional args; writes a complete status_by_fault JSON
to out_path) WITHOUT touching any real SUT or replay infrastructure -- used to exercise
cached_evaluate_v4.py's cache-MISS code path (subprocess launch -> success -> read out_path ->
validate -> cache.put()) for real, since doing so with the genuine evaluator would require a new
real SUT replay, which this stage's brief explicitly prohibits.
"""
import json
import sys
from pathlib import Path

pool_path, select_path, label, out_path = sys.argv[1:5]
sel = json.loads(Path(select_path).read_text(encoding="utf-8"))
result = {
    "label": label, "indices": sel["selected_indices"],
    "status_by_fault": {f: "NOT_APPLICABLE" for f in
                         ["B1", "B2", "B3", "B4", "B5", "B6", "F1", "F2", "F3", "F4", "F5", "F6", "C1", "C2", "C3"]},
    "fault_inventory_version": "v4_14fault_plus_b3",
}
Path(out_path).write_text(json.dumps(result), encoding="utf-8")
