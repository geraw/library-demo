"""Stage 3, Task 1: extends `evaluate_selected_ensemble.py` (ranking_framework_v4) with B4/B5/B6
generic detection, WITHOUT modifying the original file -- its `FROZEN_FAULT_INVENTORY` stays the
exact 10-fault list every Phase 2-9 experiment already used, byte-for-byte, so every historical
result remains reproducible by the original script. This v2 module imports the original's
functions unmodified and adds exactly one more adapter call (`evaluate_candidate_b456_faults`),
giving `evaluate_ensemble_full_v2` a 13-fault `FULL_FAULT_INVENTORY` (10 original + B4/B5/B6).
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
V4_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v4" / "src"
sys.path.insert(0, str(V4_SRC))
sys.path.insert(0, str(HERE))

from evaluate_selected_ensemble import (  # noqa: E402  (original, unmodified, imported not reimplemented)
    evaluate_3fault_ensemble, _ensemble_status_from_adapter_result, _safe,
    FAULTS, BODY_FAULTS, STATE_FAULTS, FROZEN_FAULT_INVENTORY,
    evaluate_candidate_body_faults, evaluate_candidate_state_faults,
)
import b456_fault_adapters as b456  # noqa: E402

B456_FAULTS = ("B4", "B5", "B6")
FULL_FAULT_INVENTORY = FROZEN_FAULT_INVENTORY + list(B456_FAULTS)  # 10 original + 3 new = 13


def evaluate_ensemble_full_v2(pool, indices, label=""):
    ensemble = [pool[i] for i in indices]
    t0 = time.time()
    out_status = {}
    notes = []

    threefault, err = _safe(evaluate_3fault_ensemble, ensemble)
    if err:
        notes.append(f"3fault infra error: {err}")
        for fid in FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        for fid in FAULTS:
            out_status[fid] = threefault[fid]["ensemble_status"]

    body, err = _safe(evaluate_candidate_body_faults, ensemble, fault_ids=BODY_FAULTS)
    if err:
        notes.append(f"body adapter error: {err}")
        for fid in BODY_FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        out_status.update(_ensemble_status_from_adapter_result(body, BODY_FAULTS))

    state, err = _safe(evaluate_candidate_state_faults, ensemble, fault_ids=STATE_FAULTS)
    if err:
        notes.append(f"state adapter error: {err}")
        for fid in STATE_FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        out_status.update(_ensemble_status_from_adapter_result(state, STATE_FAULTS))

    b456_result, err = _safe(b456.evaluate_candidate_b456_faults, ensemble, fault_ids=B456_FAULTS)
    if err:
        notes.append(f"b456 adapter error: {err}")
        for fid in B456_FAULTS:
            out_status[fid] = "ORACLE_ERROR"
    else:
        out_status.update(_ensemble_status_from_adapter_result(b456_result, B456_FAULTS))

    detected = sorted(f for f, v in out_status.items() if v == "DETECTED")
    applicable_evaluated = sorted(f for f, v in out_status.items() if v in ("DETECTED", "NOT_DETECTED"))
    elapsed = round(time.time() - t0, 1)
    print(f"[{label}] indices={indices} detected={detected} applicable_evaluated={applicable_evaluated} "
          f"notes={notes} ({elapsed}s)", flush=True)
    return {
        "label": label, "indices": list(indices), "status_by_fault": out_status,
        "detected": detected, "applicable_evaluated": applicable_evaluated,
        "notes": notes, "elapsed_s": elapsed, "fault_inventory_version": "v2_13fault",
    }


def main():
    pool_path, select_path, label, out_path = sys.argv[1:5]
    pool = json.loads(Path(pool_path).read_text(encoding="utf-8"))
    sel = json.loads(Path(select_path).read_text(encoding="utf-8"))
    result = evaluate_ensemble_full_v2(pool, sel["selected_indices"], label=label)
    result["approach"] = sel.get("approach")
    result["rank_score"] = sel.get("score")
    result["num_exact_ties"] = sel.get("num_exact_ties")
    Path(out_path).write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
