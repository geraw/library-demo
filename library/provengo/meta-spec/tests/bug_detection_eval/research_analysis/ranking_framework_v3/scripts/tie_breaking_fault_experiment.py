"""Section 5: do ensembles with the EXACT SAME primary ranking score, from the SAME
function/pool/size, but DIFFERENT trace composition (found by section 3's stability batch),
actually detect different faults when replayed? Runs the full currently-available detector set
(B1/F1/F6 generic status-mismatch, F2/F5 BODY adapters, F3/F4/C3/B2 STATE adapters -- C1 omitted,
confirmed 0/220 applicable on any real pool) against each of a small, explicitly-chosen set of
tied-but-different ensemble pairs. Reuses ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py's
own replay_full/FAULTS/*_STARTERS for B1/F1/F6 (imported, not reimplemented) and this phase's own
fault_pipeline_adapter.py / state_fault_adapters.py for the rest.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
V3_SRC = HERE.parent / "src"
V2_SRC = HERE.parent.parent / "ranking_framework_v2" / "src"
EVAL_DIR = HERE.parents[2]
POOL_PATH = EVAL_DIR / "real_fault_detection_sprint" / "data" / "fresh_pool.json"

sys.path.insert(0, str(V3_SRC))
sys.path.insert(0, str(V2_SRC))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR.parent / "mutation_pilot"))
sys.path.insert(0, str(EVAL_DIR))

from evaluate_candidate_3fault import replay_full, FAULTS, HEALTHY_STARTERS as H3, FAULTY_STARTERS as F3S  # noqa: E402
from fault_pipeline_adapter import evaluate_candidate_body_faults  # noqa: E402
from state_fault_adapters import evaluate_candidate_state_faults  # noqa: E402

POOL = json.loads(POOL_PATH.read_text(encoding="utf-8"))


def detect_3fault(ensemble):
    detected = {}
    for fid, (family, arm) in FAULTS.items():
        found = False
        for trace in ensemble:
            h = replay_full(H3[family], trace)
            f = replay_full(lambda: F3S[family](arm), trace)
            if not h["ok"] or not f["ok"]:
                continue
            if set(f["mismatch_indices"]) - set(h["mismatch_indices"]):
                found = True
        detected[fid] = found
    return detected


def _safe(fn, *a, **kw):
    """Infra hiccups (e.g. a SUT taking >10s to bind its port under heavy concurrent CPU load
    from the stability batch running at the same time) must not take down the whole comparison --
    recorded as an explicit infra note instead of silently dropping that family's results."""
    try:
        return fn(*a, **kw), None
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}"


def evaluate_ensemble(label, indices):
    ensemble = [POOL[i] for i in indices]
    t0 = time.time()
    detected = {}
    notes = []
    d3, err = _safe(detect_3fault, ensemble)
    if err:
        notes.append(f"3fault: {err}")
    else:
        detected.update(d3)
    body, err = _safe(evaluate_candidate_body_faults, ensemble, fault_ids=("F2", "F5"))
    if err:
        notes.append(f"body: {err}")
    else:
        detected.update(body["fault_detected"])
    state, err = _safe(evaluate_candidate_state_faults, ensemble, fault_ids=("F3", "F4", "C3", "B2"))
    if err:
        notes.append(f"state: {err}")
    else:
        detected.update(state["fault_detected"])
    detected_set = sorted(f for f, v in detected.items() if v)
    print(f"{label} indices={indices}: detected={detected_set} notes={notes} ({round(time.time()-t0,1)}s)", flush=True)
    return {"detected": detected_set, "infra_notes": notes}


if __name__ == "__main__":
    pairs = [
        ("ws1Balanced_variantA", [0, 5, 6]),
        ("ws1Balanced_variantB", [3, 6, 7]),
        ("mink2_variantA", [0, 2, 6]),
        ("mink2_variantB", [2, 6, 7]),
    ]
    results = {}
    for label, idx in pairs:
        results[label] = evaluate_ensemble(label, idx)
    out = HERE.parent / "data" / "tie_breaking_fault_experiment.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\nWritten to", out)
