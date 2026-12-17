"""Stage 4.52 Workstream E: reproduces a real defect in the PRODUCTION
`b2_generalized_adapter.py::find_b2_chain_candidates` -- unlike its sibling
`b3_deferred_repair_adapter.py::find_b3_deferred_repair_candidates` (which explicitly gates on
`expectedResponseCodes` before updating its simulated state), B2's finder has NO such gate: a
REJECTED (negative-test) POST /loans is still treated as if it succeeded, corrupting
`current_loan[u]` with a book the user never actually got. This is the same bug class
`seven_feature_evaluator.js`'s own header and Stage 4.51's `motifs/common.py` fix both document.

Scenario: U1 loans Book1 (hold exists on Book1, so it will later be "retired"). U1 then attempts
to loan Book3 -- REJECTED [400] (Book3 already on loan to someone else). Real SUT: U1's current
loan is still Book1. U1 then deletes the Book1 loan. U2 then loans Book1 (the retired book).

Buggy finder: `current_loan[U1]` was overwritten to {book: Book3} by the rejected request, so the
delete-loan branch's `lc["book"]==b` check (b=Book1) fails and never clears it; U2's loan on
Book1 then reads `current_loan[U1]` as {book: Book3} and fabricates a handoff pointing at a loan
(step 4, Book3) that was never actually created in the real SUT.

Fixed finder: the rejected POST is skipped entirely; `current_loan[U1]` is correctly popped on
the real delete, and no fabricated handoff is recorded for this scenario.
"""
from __future__ import annotations
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[2]
STAGE51 = EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation"
FULL15_SCRIPTS = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"

sys.path.insert(0, str(STAGE51 / "generation"))
sys.path.insert(0, str(FULL15_SCRIPTS))
sys.path.insert(0, str(V3_SRC))

from trace_recorder import TraceRecorder  # noqa: E402
from trace_observer import TraceObserver  # noqa: E402
import b2_generalized_adapter as b2a  # noqa: E402


def build_scenario():
    t = TraceRecorder()
    u1 = t.create_user("U1")
    u2 = t.create_user("U2")
    u3 = t.create_user("U3")
    b1 = t.create_book("Book1")
    b3 = t.create_book("Book3")

    t.hold(u2, b1)                       # hold_count[Book1] = 1
    t.loan(u1, b1)                       # current_loan[U1] = {book: Book1}
    t.loan(u3, b3)                       # Book3 now genuinely on loan to U3

    # U1 attempts to loan Book3 too -- REJECTED (already on loan to U3). Manually override the
    # auto-assigned [201]/success body TraceRecorder.loan() would normally emit, to accurately
    # represent a real negative-test event exactly as fault_oracles.py-style traces encode one.
    rejected_idx = len(t.events)
    t.loan(u1, b3)
    t.events[rejected_idx]["data"]["expectedResponseCodes"] = [400]

    t.delete_loan(u1, b1)                # real SUT: U1 now has no loan at all
    t.loan(u2, b1)                       # retired[Book1] exists (owner=U1) -> handoff check fires
    return t.to_trace()


def main():
    trace = build_scenario()
    obs = TraceObserver(trace)
    candidates = b2a.find_b2_chain_candidates(obs)
    print(f"find_b2_chain_candidates on the rejected-loan scenario: {len(candidates)} candidate(s)")
    for c in candidates:
        print(" ", c)
    if candidates:
        print("\nBUG REPRODUCED: the rejected POST /loans (Book3) was treated as a real loan, "
              "producing a fabricated candidate whose surviving_loan_idx points at a REJECTED "
              "event that never created a real loan in the SUT.")
    else:
        print("\nNo candidate found -- bug not reproduced with this scenario shape (or already fixed).")
    return len(candidates)


if __name__ == "__main__":
    main()
