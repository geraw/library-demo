"""Stage 3, Task 3: a corrected B2 trigger sequence, hand-derived from reading
`library/mutants-v003/mutants.py`'s `delete_book`/`add_loan` handoff-cycle logic directly (lines
~88-214), not from `fault_oracles.py::check_B2`'s existing (REACHABLE_NOT_YET_DETECTED) sequence.

Why the existing check_B2 never activates: it builds a single symmetric 2-user cross (u1 loans
b1 & holds b2; u2 loans b2 & holds b1; delete b2) and expects u1's unrelated loan on b1 to vanish.
But the fault's actual gate (mutants.py line 210) is
`mode=='B2' and cycle and active and active['id']==cursor['successor']['id']`, which requires a
`handoffs` CHAIN that revisits an already-visited book (the `cycle=True` branch at line 204-205) --
the 2-cross sequence never populates `st['handoffs']` at all (no book is ever RE-loaned to a
DIFFERENT user after being RETIRED while held), so `task = st['handoffs'].pop(b, None)` is always
None and the whole cascade block is skipped.

The real precondition shape, reverse-engineered from the handler code directly:

  add_loan(u, b): if st['retired'][b] exists (b's previous loan was deleted while b still had an
    active hold) and that retired loan's owner != u (the new borrower), AND that owner currently
    has ANOTHER live loan elsewhere (`successor`) -- record handoffs[b] = {retired, successor}.

  delete_book(b): pops handoffs[b] as `task`. If b currently has no active holds, walks a chain:
    cursor=task; next_book=cursor.successor.bookId; if next_book already visited -> cycle=True;
    else follow handoffs[next_book] IF its own `retired` id matches cursor.successor's id, and
    keep walking. If the chain revisits a book (cycle=True) AND the ORIGINAL retired-owner's
    CURRENT live loan's id equals the last cursor's successor id, the fault fires and deletes
    ALL of that owner's current loans (wherever they are) -- not merely "a different user's loan"
    (the original docstring's phrasing), but "the original retired owner's own CURRENT loan on a
    DIFFERENT book than the one just deleted."

  Why the originally-assumed "2-book cycle" can't work ("id-reuse tension", Stage 2's phrase):
    for a 2-book cycle (b1<->b2) to close, the SAME owner U1 would have to be recorded as the
    retired-owner of BOTH b1 and b2's handoffs, with each one's successor pointing to the other.
    But a book's handoff is only (re)created on an add_loan where `retired['userId'] != u` (the
    NEW borrower must differ from the retired owner) -- so U1 can never be both the retired owner
    AND the point where the chain closes back onto a book U1 is simultaneously re-borrowing,
    without at least one more book acting as a relay. A 3-book chain (b1 -> b2 -> b3 -> revisits
    b2) breaks the tension by giving U1 a DIFFERENT book (b2, re-borrowed by U1 a second time)
    for the chain to legitimately fold back onto, as proven below.

This script drives this exact 17-step sequence against BOTH the healthy ("baseline") and faulty
("B2") arms of the real literature_v003 SUT via the existing, unmodified `Client`/`sut_launcher`
infrastructure -- reusing `fault_oracles.Client` and `sut_launcher.start_literature_v003` exactly
as `run_paired_validation.py` does, adding zero new HTTP logic and touching no protected file.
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


def run_b2_three_book_chain(c: fo.Client) -> dict:
    c.reset()
    u1 = c.create_user("U1")
    u2 = c.create_user("U2")  # holds b1
    u3 = c.create_user("U3")  # re-borrows b1 after retire -> creates handoffs[b1]
    u4 = c.create_user("U4")  # holds b2
    u5 = c.create_user("U5")  # re-borrows b2 after first retire -> creates handoffs[b2]
    u6 = c.create_user("U6")  # holds b3
    u7 = c.create_user("U7")  # re-borrows b3 after retire -> creates handoffs[b3]
    b1 = c.create_book("B1")
    b2 = c.create_book("B2")
    b3 = c.create_book("B3")

    # Chain link 1: b1 retires under U1, U3 takes over -> handoffs[b1] = {retired=L1(U1,b1),
    # successor=L2(U1,b2)}
    _, l1 = c.loan(u1, b1)
    c.hold(u2, b1)
    c.delete_loan(u1, b1)                       # retired[b1] = L1 (book_holds(b1) true via U2)
    _, l2 = c.loan(u1, b2)                       # U1's current loan is now on b2
    c.loan(u3, b1)                               # handoffs[b1] created: successor = L2 (on b2)

    # Chain link 2: b2 retires under U1, U5 takes over -> handoffs[b2] = {retired=L2(U1,b2),
    # successor=L3(U1,b3)}
    c.hold(u4, b2)
    c.delete_loan(u1, b2)                        # retired[b2] = L2 (book_holds(b2) true via U4)
    _, l3 = c.loan(u1, b3)                        # U1's current loan is now on b3
    c.loan(u5, b2)                                # handoffs[b2] created: successor = L3 (on b3)

    # Chain link 3: b3 retires under U1, U7 takes over, but by THEN U1 has re-borrowed b2
    # (freed from U5) -> handoffs[b3] = {retired=L3(U1,b3), successor=L4(U1,b2)}, and b2 is
    # already a visited book in the walk, closing the cycle.
    c.hold(u6, b3)
    c.delete_loan(u1, b3)                        # retired[b3] = L3 (book_holds(b3) true via U6)
    c.delete_loan(u5, b2)                         # free b2 again
    _, l4 = c.loan(u1, b2)                        # U1's current (and FINAL) loan: L4 on b2
    c.loan(u7, b3)                                # handoffs[b3] created: successor = L4 (on b2)

    # Clear b1 of its active loan+hold so delete_book(b1) is not blocked by them, without
    # touching handoffs[b1] (a separate dict, only popped by delete_book itself).
    c.delete_hold(_find_hold_id(c, u2, b1))
    c.delete_loan(u3, b1)

    status_before, u1_loans_before = c.get_loans(userId=u1, bookId=b2)
    del_status, _ = c.delete_book(b1)             # should trigger the handoff-cycle cascade
    status_after, u1_loans_after = c.get_loans(userId=u1, bookId=b2)

    before_present = isinstance(u1_loans_before, list) and any(x.get("id") == l4.get("id") for x in u1_loans_before)
    after_present = isinstance(u1_loans_after, list) and any(x.get("id") == l4.get("id") for x in u1_loans_after)
    return {
        "delete_book_status": del_status,
        "u1_loan_on_b2_before_delete": u1_loans_before,
        "u1_loan_on_b2_after_delete": u1_loans_after,
        "l4_id": l4.get("id"),
        "l4_present_before": before_present,
        "l4_present_after": after_present,
        "fault_activated": bool(before_present and not after_present),
    }


def _find_hold_id(c: fo.Client, user_id: int, book_id: int):
    _, holds = c.get_holds()
    for h in holds or []:
        if h.get("userId") == user_id and h.get("bookId") == book_id:
            return h["id"]
    raise AssertionError(f"no hold found for user={user_id} book={book_id}")


def main():
    results = {}
    for label, arm in (("healthy", "baseline"), ("faulty", "B2")):
        with sl.start_literature_v003(arm) as sut:
            c = fo.Client(sut.base_url)
            results[label] = run_b2_three_book_chain(c)
    results["conclusion"] = {
        "healthy_loan_survived": results["healthy"]["l4_present_after"],
        "faulty_loan_silently_dropped": (results["faulty"]["l4_present_before"] and not results["faulty"]["l4_present_after"]),
        "real_divergence_observed": (
            results["healthy"]["l4_present_after"] and not results["faulty"]["l4_present_after"]
        ),
    }
    print(json.dumps(results, indent=2))
    out = HERE.parent / "data" / "b2_three_book_chain_result.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    main()
