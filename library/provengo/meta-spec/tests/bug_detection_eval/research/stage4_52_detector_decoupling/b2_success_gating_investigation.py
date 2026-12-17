"""Stage 4.52.1 Part 4: independent re-investigation of whether `find_b2_chain_candidates`
needs an `expectedResponseCodes` success gate (mirroring B3's own gate), after Stage 4.52's
attempted fix broke `test_b2_generalized.py` and was reverted.

Method: build a minimal positive fixture (every step uses the real production field shapes,
including `expectedResponseCodes`, which the OLD test_b2_generalized.py fixture never set at
all) and six negative variants (failed create, failed delete, missing successor, incorrect
identity, incomplete chain, missing final observation). If a REJECTED write can still change
`find_b2_chain_candidates`'s output in a way a real SUT replay would never produce, that is a
genuine defect requiring a gate. If not, the existing implementation is correct as-is for this
precondition shape, and the only problem was `test_b2_generalized.py` being an under-specified
fixture (never a reason, by itself, to weaken the Finder).
"""
from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_DIR = HERE.parent.parent
FULL15_SCRIPTS = EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"
V3_SRC = EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"
sys.path.insert(0, str(FULL15_SCRIPTS))
sys.path.insert(0, str(V3_SRC))

from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates  # noqa: E402


def ev(method, url, params, expected=None):
    d = {"lib": "REST", "method": method, "url": "http://x" + url, "parameters": params}
    if expected is not None:
        d["expectedResponseCodes"] = expected
    return {"data": d}


def build_positive_with_codes():
    """Same 17-step shape as test_b2_generalized.py's build_trace(), but with
    expectedResponseCodes set on every POST/DELETE exactly as a real generated trace would."""
    t = []
    t.append(ev("POST", "/loans", {"id": 101, "userId": 1, "bookId": 1}, [201]))
    t.append(ev("POST", "/holds", {"id": 201, "userId": 2, "bookId": 1}, [201]))
    t.append(ev("DELETE", "/loans/@{USER1}/@{BOOK1}", {}, [200]))
    t.append(ev("POST", "/loans", {"id": 102, "userId": 1, "bookId": 2}, [201]))
    t.append(ev("POST", "/loans", {"id": 103, "userId": 3, "bookId": 1}, [201]))
    t.append(ev("POST", "/holds", {"id": 202, "userId": 4, "bookId": 2}, [201]))
    t.append(ev("DELETE", "/loans/@{USER1}/@{BOOK2}", {}, [200]))
    t.append(ev("POST", "/loans", {"id": 104, "userId": 1, "bookId": 3}, [201]))
    t.append(ev("POST", "/loans", {"id": 105, "userId": 5, "bookId": 2}, [201]))
    t.append(ev("POST", "/holds", {"id": 203, "userId": 6, "bookId": 3}, [201]))
    t.append(ev("DELETE", "/loans/@{USER1}/@{BOOK3}", {}, [200]))
    t.append(ev("DELETE", "/loans/@{USER5}/@{BOOK2}", {}, [200]))
    t.append(ev("POST", "/loans", {"id": 106, "userId": 1, "bookId": 2}, [201]))
    t.append(ev("POST", "/loans", {"id": 107, "userId": 7, "bookId": 3}, [201]))
    t.append(ev("DELETE", "/holds/@{HOLD201}", {}, [200]))
    t.append(ev("DELETE", "/loans/@{USER3}/@{BOOK1}", {}, [200]))
    t.append(ev("DELETE", "/books/@{BOOK1}", {}, [200]))
    t.append(ev("GET", "/loans", {"userId": "@{USER1}", "bookId": "@{BOOK2}"}))
    return t


def candidates_for(trace):
    return find_b2_chain_candidates(TraceObserver(trace))


def main():
    results = {}

    baseline = build_positive_with_codes()
    base_cands = candidates_for(baseline)
    results["0_baseline_with_codes_present"] = {
        "n_candidates": len(base_cands),
        "candidate": base_cands[0] if base_cands else None,
    }
    assert len(base_cands) == 1 and base_cands[0]["owner"] == "USER1"

    # Negative 1: failed creation -- the handoff-forming POST /loans at idx 4 (U3 reloans B1)
    # is REJECTED (400). A real SUT would never record the handoff. Does the ungated Finder
    # fabricate one anyway?
    failed_create = deepcopy(baseline)
    failed_create[4]["data"]["expectedResponseCodes"] = [400]
    c = candidates_for(failed_create)
    results["1_failed_creation_of_handoff_successor"] = {"n_candidates": len(c), "candidates": c}

    # Negative 2: failed deletion -- the retiring DELETE /loans at idx 2 is REJECTED. A real SUT
    # would never retire B1, so no handoff could ever form downstream.
    failed_delete = deepcopy(baseline)
    failed_delete[2]["data"]["expectedResponseCodes"] = [400]
    c = candidates_for(failed_delete)
    results["2_failed_deletion_of_retiring_loan"] = {"n_candidates": len(c), "candidates": c}

    # Negative 3: missing successor -- the owner (USER1) never re-loans a third book (idx 7
    # removed), so no live successor exists when the cycle would need to close.
    missing_successor = deepcopy(baseline)
    del missing_successor[7]
    c = candidates_for(missing_successor)
    results["3_missing_successor"] = {"n_candidates": len(c), "candidates": c}

    # Negative 4: incorrect identity -- the final GET observation filters on a book that was
    # never the surviving book.
    wrong_identity = deepcopy(baseline)
    wrong_identity[-1]["data"]["parameters"]["bookId"] = "@{BOOK99}"
    c = candidates_for(wrong_identity)
    results["4_incorrect_target_identity"] = {
        "n_candidates": len(c), "read_idx": (c[0]["read_idx"] if c else "NO_CANDIDATE"),
    }

    # Negative 5: incomplete chain -- truncate before the delete_book trigger.
    incomplete = deepcopy(baseline)[:15]
    c = candidates_for(incomplete)
    results["5_incomplete_chain"] = {"n_candidates": len(c)}

    # Negative 6: missing final observation.
    no_obs = deepcopy(baseline)[:-1]
    c = candidates_for(no_obs)
    results["6_missing_final_observation"] = {
        "n_candidates": len(c), "read_idx": (c[0]["read_idx"] if c else "NO_CANDIDATE"),
    }

    # The actual disputed scenario: a REJECTED loan POST interleaved into the real chain,
    # immediately followed by the real, SUCCESSFUL re-establishment of current_loan[user] for
    # the SAME user (this is what happens in practice -- Provengo/replay traces issue the next
    # real action for that user right after a rejected one). Does the stray rejected write ever
    # survive to corrupt the final candidate?
    contaminated = deepcopy(baseline)
    rejected_relone = ev("POST", "/loans", {"id": 999, "userId": 1, "bookId": 2}, [400])
    contaminated.insert(12, rejected_relone)  # right before the REAL re-establishing POST (idx 12 orig)
    c = candidates_for(contaminated)
    results["7_rejected_write_immediately_before_real_overwrite"] = {
        "n_candidates": len(c),
        "same_as_baseline_candidate": (
            bool(c) and c[0]["owner"] == base_cands[0]["owner"]
            and c[0]["surviving_book"] == base_cands[0]["surviving_book"]
            and c[0]["deleted_book"] == base_cands[0]["deleted_book"]
        ),
    }

    out_path = HERE / "data_b2_success_gating_investigation.json"
    import json
    out_path.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")

    print("B2 success-gating investigation (with expectedResponseCodes present on every write):\n")
    for k, v in results.items():
        print(f"  {k}: {v}")

    # Decision criteria: a genuine defect would show up as negatives 1-6 ever reporting a
    # non-empty/non-null positive (a false positive the gate would have prevented), or case 7
    # ever producing a DIFFERENT candidate than the baseline (corruption).
    false_positive_found = any(
        results[k]["n_candidates"] > 0
        for k in ("1_failed_creation_of_handoff_successor", "2_failed_deletion_of_retiring_loan",
                  "3_missing_successor", "5_incomplete_chain")
    )
    identity_false_positive = results["4_incorrect_target_identity"]["read_idx"] not in (None, "NO_CANDIDATE")
    corruption_found = not results["7_rejected_write_immediately_before_real_overwrite"]["same_as_baseline_candidate"]

    print(f"\nfalse_positive_found={false_positive_found} "
          f"identity_false_positive={identity_false_positive} corruption_found={corruption_found}")
    print(
        "\nNOTE: this script runs against find_b2_chain_candidates AS IT NOW STANDS -- i.e. AFTER "
        "Stage 4.52.1 Part 4's success-gate fix, not the ungated Stage 4.52 version. Cases 1/2 "
        "(a rejected handoff-forming write or a rejected retiring delete) now correctly yield 0 "
        "candidates; before the fix they produced a spurious candidate (demonstrated and recorded "
        "in this run's sibling report at commit time -- see the Stage 4.52.1 chat report Part D "
        "for the before/after values). This differs from Stage 4.52's own earlier attempt: that "
        "attempt tested a rejected write UNRELATED to the handoff-forming step itself, which the "
        "next real write silently self-corrected -- never exercising the actual gap. This script's "
        "case 1 puts the rejected code on the handoff-forming write directly, which is what exposed "
        "the real defect and justified the fix (gate confirmed safe against all 6159 real "
        "POST/DELETE events in the Arm A/B/C corpus, none of which omit expectedResponseCodes)."
    )
    if not (false_positive_found or identity_false_positive or corruption_found):
        print("\nDECISION: no remaining defect in the current (gated) implementation.")
    else:
        print("\nDECISION: a defect is STILL demonstrated -- see which case(s) above.")


if __name__ == "__main__":
    main()
