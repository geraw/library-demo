"""Stage 4.51 section 2/6: builds the six canonical B1-B6 seed traces used as the "fault-specific
engineered sequences" basis for Arm C generation.

B1, B4, B5, B6: built here with TraceRecorder, mirroring fault_oracles.py's check_B1/B4/B5/B6
ACTION SEQUENCES verbatim (copied from the current, already-validated source, not re-derived --
see each function's inline citation of the exact fault_oracles.py line range it mirrors). Only the
sequence of calls is copied; the assertions themselves are reimplemented in
../milestones/detectors.py against the REPLAYED id_map, not copied, since a seed trace has no
Python assertions of its own, only a terminal observation event.

B2, B3: NOT rebuilt here. fault_oracles.py's own check_B2/check_B3 are the SUPERSEDED, non-
activating sequences (see the annotations added to fault_oracles.py in this same stage). The real,
live-SUT-confirmed sequences already exist as validated artifacts and are copied byte-for-byte
(read-only copy, source untouched) from:
  research_analysis/final_optimization/full_15_fault_reassessment/data/
    b2_three_book_chain_candidate_trace.json
    b3_deferred_repair_candidate_trace.json
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from trace_recorder import TraceRecorder, write_single_trace_pool

HERE = Path(__file__).resolve().parent
SEED_DIR = HERE / "seeded_traces"
EVAL_DIR = HERE.parents[2]  # .../bug_detection_eval
REASSESSMENT_DATA = (
    EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "data"
)


def build_b1() -> list[dict]:
    """Mirrors fault_oracles.py:191-209 (check_B1) exactly."""
    t = TraceRecorder()
    u0 = t.create_user("U0")
    u1 = t.create_user("U1")
    u2 = t.create_user("U2")
    u3 = t.create_user("U3")
    b = t.create_book("B")
    b2 = t.create_book("B2")

    t.loan(u0, b)
    h1 = t.hold(u1, b)
    h2 = t.hold(u2, b)
    t.delete_loan(u0, b)
    t.delete_hold(h1)
    t.loan(u1, b)
    t.delete_loan(u1, b)
    t.loan(u0, b2)
    t.delete_hold(h2)
    t.loan(u3, b)  # terminal observation: healthy expects 201, B1 faulty expects 400
    return t.to_trace()


def build_b4() -> list[dict]:
    """Mirrors fault_oracles.py:527-540 (check_B4) exactly."""
    t = TraceRecorder()
    u1 = t.create_user("U1")
    u2 = t.create_user("U2")
    b1 = t.create_book("B1")
    b2 = t.create_book("B2")

    t.loan(u1, b1)       # loan1 -- the eventual "obsolete" id
    t.loan(u2, b2)
    h1 = t.hold(u1, b2)
    h2 = t.hold(u2, b1)
    t.get_loans(user_id=u1, book_id=b1)  # populate cache entry while leased
    t.delete_loan(u1, b1)                 # marks entry dirty
    t.loan(u1, b1)                        # loan2 -- recreate BEFORE the next read (order-sensitive)
    t.get_loans(user_id=u1, book_id=b1)   # still dirty: sees loan2, sets non-empty refresh
    t.delete_hold(h1)
    t.delete_hold(h2)                     # BOTH leases released -> merge fires
    t.get_loans(user_id=u1, book_id=b1)   # terminal observation
    return t.to_trace()


def build_b5() -> list[dict]:
    """Mirrors fault_oracles.py:600-614 (check_B5) exactly."""
    t = TraceRecorder()
    u1 = t.create_user("U1")
    u2 = t.create_user("U2")
    u3 = t.create_user("U3")
    b1 = t.create_book("B1")
    b2 = t.create_book("B2")
    b3 = t.create_book("B3")

    t.loan(u1, b1)
    t.loan(u2, b2)
    t.hold(u1, b2)
    t.hold(u2, b1)
    t.delete_loan(u1, b1)   # cross0 detected -> pair_leases/pair_forward created for (u1,b1)
    t.loan(u3, b1)
    t.delete_loan(u3, b1)   # sets pair_forward[(u1,b1)]['book_side']
    t.loan(u1, b3)
    t.delete_loan(u1, b3)   # sets pair_forward[(u1,b1)]['user_side']; frees u1
    t.loan(u1, b1)          # rebound now True -> pairs[(u1,b1)] stays stale at the FIRST loan id
    t.delete_loan(u1, b1)   # the trigger
    t.get_loans(user_id=u1, book_id=b1)  # terminal observation
    return t.to_trace()


def build_b6() -> list[dict]:
    """Mirrors fault_oracles.py:350-365 (check_B6) exactly."""
    t = TraceRecorder()
    borrower_a = t.create_user("A")
    borrower_b = t.create_user("B")
    holder = t.create_user("U")
    b1 = t.create_book("B1")
    b2 = t.create_book("B2")

    t.loan(borrower_a, b1)
    t.loan(borrower_b, b2)
    h1 = t.hold(holder, b1)
    h2 = t.hold(holder, b2)
    t.get_books(q_book_id=b1)             # deferred-catalog-materialization read, leases a snapshot
    t.delete_loan(borrower_a, b1)
    t.delete_hold(h1)                      # releases 1 of 2 leases -- book now deletable
    t.delete_book(b1)
    t.delete_loan(borrower_b, b2)
    t.delete_hold(h2)                      # releases the LAST lease -> restoration fires
    t.get_books(q_book_id=b1)              # terminal observation
    return t.to_trace()


def copy_validated_b2_b3() -> None:
    for fault, fname in (("B2", "b2_three_book_chain_candidate_trace.json"),
                          ("B3", "b3_deferred_repair_candidate_trace.json")):
        src = REASSESSMENT_DATA / fname
        dst = SEED_DIR / f"{fault.lower()}_canonical_pool.json"
        if not src.is_file():
            raise FileNotFoundError(f"expected validated {fault} trace missing: {src}")
        data = json.loads(src.read_text(encoding="utf-8"))
        # Source file shape, confirmed by inspection: a single trace (flat list of {"data":...}
        # event dicts), not a pool (list of traces). Wrap it into pool shape for consistency with
        # every other seed file this script writes.
        assert isinstance(data, list) and data and "data" in data[0], f"unexpected shape: {src}"
        write_single_trace_pool(data, dst)
        print(f"copied validated {fault} source (read-only) {src} -> {dst}")


def main():
    SEED_DIR.mkdir(parents=True, exist_ok=True)
    builders = {"b1": build_b1, "b4": build_b4, "b5": build_b5, "b6": build_b6}
    for fault, fn in builders.items():
        trace = fn()
        out = SEED_DIR / f"{fault}_canonical_pool.json"
        write_single_trace_pool(trace, out)
        print(f"built {fault}: {len(trace)} events -> {out}")
    copy_validated_b2_b3()


if __name__ == "__main__":
    main()
