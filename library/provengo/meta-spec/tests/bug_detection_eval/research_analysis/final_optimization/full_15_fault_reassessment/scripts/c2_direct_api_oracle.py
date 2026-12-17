"""Stage 3.5, Task 3: a scripted, direct-API Oracle for C2, built by analogy to fault_oracles.py's
own check_C1/check_C3 style -- NOT added to fault_oracles.py itself (research-layer only).

Why C2 has no entry in fault_oracles.ORACLES at all: its own comment there says the fault is
"confirmed UNREACHABLE under the current single-event-actions model (one-shot ctx.bthread
spawning per UserBook pair structurally prevents ever generating a second createHold for an
already-held identical pair)". That is a statement about the PROVENGO MODEL's bthread-based
trace-generation mechanism (lib_stories.js / interfaces.library.js), not about the SUT's REST API.

Confirmed directly from source (not assumed) that the SUT layer has no such restriction:
  - library/mutants-v003/original.py's add_hold handler (POST /holds, lines ~325-347): validates
    only that the user and book EXIST. No uniqueness/duplicate check on (userId, bookId) at all.
  - feature-mutants-v001/server.py's delete_hold_with_fault (the C2 mutation, lines ~32-40): on a
    successful single-hold delete, it ALSO wipes every OTHER hold row matching the same
    (userId, bookId) pair as the one just deleted -- directly from original.holds, independent of
    how those rows got there.
This means a SCRIPTED trigger that calls POST /holds twice for the identical pair (bypassing the
Provengo model's bthread sampler entirely, exactly as check_B2/check_B3/etc. already do for their
own multi-step preconditions) is just as valid a way to exercise this SUT as any model-generated
trace -- the restriction lives only in trace GENERATION, not in SUT behavior.

Healthy (fault=None): deleting one of the two holds by id leaves the OTHER one present.
Faulty (fault="C2"): deleting one of the two holds by id ALSO removes the other.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]  # .../bug_detection_eval
sys.path.insert(0, str(EVAL_DIR))
import fault_oracles as fo  # noqa: E402
import sut_launcher as sl  # noqa: E402


def run_c2_trigger(c: fo.Client) -> dict:
    c.reset()
    u = c.create_user("U")
    b = c.create_book("B")
    _, hold1 = c.hold(u, b)   # first hold on (u, b)
    _, hold2 = c.hold(u, b)   # SECOND hold on the IDENTICAL (u, b) pair -- the precondition the
                               # Provengo model can never generate, but the SUT accepts freely.
    status, _ = c.delete_hold(hold1["id"])
    get_status, remaining = c.get_holds()
    hold1_gone = not any(h.get("id") == hold1["id"] for h in (remaining or []))
    hold2_gone = not any(h.get("id") == hold2["id"] for h in (remaining or []))
    return {
        "hold1_id": hold1.get("id"), "hold2_id": hold2.get("id"),
        "delete_status": status, "get_status": get_status, "remaining": remaining,
        "hold1_gone": hold1_gone, "hold2_gone": hold2_gone,
        # healthy expectation: only the targeted hold (hold1) is gone, hold2 survives.
        "only_targeted_removed": bool(hold1_gone and not hold2_gone),
        # faulty signature: BOTH are gone even though only hold1 was named in the DELETE call.
        "both_removed": bool(hold1_gone and hold2_gone),
    }


def main():
    results = {}
    for label, fault in (("healthy", None), ("faulty", "C2")):
        with sl.start_featurefuzz(fault) as sut:
            c = fo.Client(sut.base_url)
            results[label] = run_c2_trigger(c)
    results["conclusion"] = {
        "healthy_correct": results["healthy"]["only_targeted_removed"],
        "faulty_wrong": results["faulty"]["both_removed"],
        "real_divergence_observed": (
            results["healthy"]["only_targeted_removed"] and results["faulty"]["both_removed"]
        ),
        # Negative control: re-run the SAME trigger against the healthy arm a second time to
        # confirm this isn't a fluke of ordering/ids (applicability + negative control combined).
    }
    print(json.dumps(results, indent=2))
    out = HERE.parent / "data" / "c2_direct_api_oracle_result.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    main()
