"""Stage 3.6: legitimate (pure-REST, no API-bypass) activation attempt for B3's SECOND trigger
path -- the delete_loan "pending_repairs"/superseded mechanism (mutants.py lines 143-155),
independent of the delete_hold branch (line 162) that Stage 3.5's proof already showed is
self-defeating. Stage 3.5's proof did not analyze this second mode=='B3' branch at all.

Hand-derived sequence (reasoning in STAGE_3_6_B3_LEGITIMATE_TRACE_INVESTIGATION.md):
  1. A throwaway "shim" hold is created first and later deleted, shifting later holds' true
     array index down by one while two *other* users are pinned (frozen) and miss the shift.
  2. User U1 pins (loan + 2-book hold group), then unpins (delete_loan) -- rebuild_positions
     freshens U1's positions and queues a "repair" into pending_repairs using the STALE
     pre-rebuild snapshot, because another user (U2) is still globally pinned at that moment.
  3. U1 repins with a new loan -- marks that queued repair "superseded" (a new incarnation
     should invalidate it; but current positions are already correct from step 2's rebuild).
  4. U2 unpins -- correctly fixed by its own rebuild, but global pins is still non-empty (U1
     repinned), so U2's own repair is queued too (not superseded).
  5. U1 unpins again -- rebuild correctly re-fixes U1 (no-op, already correct) AND this is the
     request where global pins finally empties out -- which fires the buggy
     `if not st['pins'] and st['pending_repairs']: ... st['positions'].update(repair['positions'])`
     for every SUPERSEDED entry. U1's superseded repair re-applies its STALE snapshot, clobbering
     the correct value rebuild_positions just set two lines earlier in the SAME request.
  6. A delete_hold on one of U1's holds now reads the corrupted position and deletes the WRONG
     hold -- while U1 is (correctly, per the gate) non-pinned, so Stage 3.5's "non-pinned implies
     fresh" invariant is violated by this second writer of st['positions'], which that proof never
     considered.

Run against real baseline (healthy) and B3 (faulty) `library/mutants-v003/mutants.py` servers via
the existing, unmodified `sut_launcher.start_literature_v003`. No protected file touched; no
bypass of the Provengo-level REST API -- every call below is a normal library-API request.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parents[3]
sys.path.insert(0, str(EVAL_DIR))
import sut_launcher as sl  # noqa: E402
from fault_oracles import Client  # noqa: E402


def run_sequence(base_url: str) -> dict:
    c = Client(base_url)
    c.reset()
    log = []

    def step(label, fn):
        result = fn()
        log.append({"step": label, "result": result})
        return result

    shim = step("create_user(SHIM)", lambda: c.create_user("SHIM"))
    bs = step("create_book(BS)", lambda: c.create_book("BS"))
    _, h_shim = step("hold(SHIM,BS)", lambda: c.hold(shim, bs))
    h_shim_id = h_shim["id"]

    u1 = step("create_user(U1)", lambda: c.create_user("U1"))
    b1 = step("create_book(B1)", lambda: c.create_book("B1"))
    b2 = step("create_book(B2)", lambda: c.create_book("B2"))
    step("loan(U1,B1)", lambda: c.loan(u1, b1))
    _, h1a = step("hold(U1,B1)", lambda: c.hold(u1, b1))
    _, h1b = step("hold(U1,B2)", lambda: c.hold(u1, b2))
    h1a_id, h1b_id = h1a["id"], h1b["id"]

    u2 = step("create_user(U2)", lambda: c.create_user("U2"))
    b3 = step("create_book(B3)", lambda: c.create_book("B3"))
    b4 = step("create_book(B4)", lambda: c.create_book("B4"))
    b5 = step("create_book(B5)", lambda: c.create_book("B5"))
    step("loan(U2,B5)", lambda: c.loan(u2, b5))
    _, h2a = step("hold(U2,B3)", lambda: c.hold(u2, b3))
    _, h2b = step("hold(U2,B4)", lambda: c.hold(u2, b4))
    h2a_id, h2b_id = h2a["id"], h2b["id"]

    step("delete_hold(SHIM)", lambda: c.delete_hold(h_shim_id))  # shifts true indices down by 1
    step("delete_loan(U1,B1)", lambda: c.delete_loan(u1, b1))    # U1 unpins; repair queued (stale)
    step("loan(U1,B2)", lambda: c.loan(u1, b2))                  # U1 repins; repair -> superseded
    step("delete_loan(U2,B5)", lambda: c.delete_loan(u2, b5))    # U2 unpins; its own repair queued
    step("delete_loan(U1,B2)", lambda: c.delete_loan(u1, b2))    # U1 unpins; pins empties -> BUG fires

    status, holds_after = step("delete_hold(h1a)", lambda: c.delete_hold(h1a_id))
    _, final_holds = step("get_holds()", lambda: c.get_holds())

    final_ids = sorted(h["id"] for h in final_holds)
    return {
        "log": log,
        "delete_status": status,
        "h1a_id": h1a_id, "h1b_id": h1b_id, "h2a_id": h2a_id, "h2b_id": h2b_id,
        "final_hold_ids": final_ids,
        "h1a_survived": h1a_id in final_ids,
        "h1b_survived": h1b_id in final_ids,
    }


def main():
    out = {}
    for label, mode in (("healthy", "baseline"), ("faulty_B3", "B3")):
        sut = sl.start_literature_v003(mode)
        try:
            out[label] = run_sequence(sut.base_url)
        finally:
            sut.stop()

    h, f = out["healthy"], out["faulty_B3"]
    divergence = (h["h1a_survived"], h["h1b_survived"]) != (f["h1a_survived"], f["h1b_survived"])
    out["comparison"] = {
        "healthy_h1a_survived": h["h1a_survived"], "healthy_h1b_survived": h["h1b_survived"],
        "faulty_h1a_survived": f["h1a_survived"], "faulty_h1b_survived": f["h1b_survived"],
        "divergence_observed": divergence,
        "matches_prediction": (not h["h1a_survived"] and h["h1b_survived"]
                                and f["h1a_survived"] and not f["h1b_survived"]),
    }
    out_path = HERE.parent / "data" / "b3_deferred_repair_chain_result.json"
    out_path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print("divergence_observed:", divergence)
    print("matches_prediction:", out["comparison"]["matches_prediction"])
    print("wrote", out_path)


if __name__ == "__main__":
    main()
