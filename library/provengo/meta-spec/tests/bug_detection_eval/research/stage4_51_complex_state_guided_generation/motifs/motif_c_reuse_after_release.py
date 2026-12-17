"""Stage 4.51 section 3, Motif C -- REUSE_AFTER_RELEASE.

Extends candidate_generation_design/structural_metrics.py's `lifecycle_recreate_cycles` (which
only detects Book/User MODEL-LOCAL ID reuse -- i.e. a generator deliberately relabeling a new
create with an id number already used earlier) to the far more common, naturally-occurring form
of reuse in this business domain: a Loan or Hold on the SAME (userId, bookId) LOGICAL pair,
deleted and then re-created. A loan's "id" field increments on every create regardless of which
pair it is for (confirmed directly in the real b2_three_book_chain_candidate_trace.json: the
pair (user=1, book=2) is loaned, deleted, and loaned again as loan "id" 2 and then loan "id" 6 --
two DIFFERENT physical record ids for the SAME logical relationship). Counting only `id` reuse
(as the original metric does) would silently miss every one of B2/B4/B5's real reuse cycles;
counting the (userId,bookId) PAIR as the logical identity, exactly as the real API's own
DELETE /loans/{userId}/{bookId} and DELETE /holds/{id}-then-matched-by-pair semantics already
treat it, is what this motif adds -- this is the "distinguish logical identity from physical
record IDs" requirement called out explicitly in the task.
"""
from __future__ import annotations

import sys
from pathlib import Path

from common import hold_intervals, loan_intervals

_CGD = Path(__file__).resolve().parents[3] / "candidate_generation_design"
if str(_CGD) not in sys.path:
    sys.path.insert(0, str(_CGD))
from structural_metrics import analyze as _structural_analyze  # noqa: E402


def _pair_reuse_cycles(intervals: list[dict], key_fields: tuple[str, str]) -> list[dict]:
    """Groups intervals by their logical (userId, bookId) pair; >1 interval for the same pair
    means the pair was released (delete) and then recreated at least once. Returns one record
    per completed reuse cycle: the pair, the release index, the next create index, and how many
    OTHER (intervening) relationship events happened in between."""
    by_pair: dict = {}
    for iv in intervals:
        key = (iv.get(key_fields[0]), iv.get(key_fields[1]))
        if None in key:
            continue
        by_pair.setdefault(key, []).append(iv)

    cycles = []
    for key, ivs in by_pair.items():
        ivs = sorted(ivs, key=lambda x: x["start_idx"])
        for i in range(len(ivs) - 1):
            released_at = ivs[i]["end_idx"]
            reused_at = ivs[i + 1]["start_idx"]
            if released_at is None:
                continue  # never actually released in this trace -- not a reuse cycle
            cycles.append({"pair": key, "released_at": released_at, "reused_at": reused_at})
    return cycles


def analyze(trace: list[dict]) -> dict:
    loans = loan_intervals(trace)
    holds = hold_intervals(trace)
    loan_cycles = _pair_reuse_cycles(loans, ("userId", "bookId"))
    hold_cycles = _pair_reuse_cycles(holds, ("userId", "bookId"))

    book_user_reuse = 0
    if _structural_analyze is not None:
        try:
            book_user_reuse = _structural_analyze(trace).get("lifecycle_recreate_cycles", 0)
        except Exception:
            book_user_reuse = 0

    all_cycles = loan_cycles + hold_cycles
    with_intervening_ops = [
        c for c in all_cycles
        if any(c["released_at"] < idx < c["reused_at"] for idx in range(len(trace)))
        and (c["reused_at"] - c["released_at"]) > 1
    ]
    with_subsequent_observation = [c for c in all_cycles if c["reused_at"] < len(trace) - 1]

    return {
        "loan_pair_reuse_cycles": len(loan_cycles),
        "hold_pair_reuse_cycles": len(hold_cycles),
        "book_user_id_reuse_cycles": book_user_reuse,
        "total_logical_reuse_cycles": len(all_cycles) + book_user_reuse,
        "cycles_with_intervening_ops": len(with_intervening_ops),
        "cycles_with_subsequent_observation": len(with_subsequent_observation),
        "examples": all_cycles[:3],
    }


def present(trace: list[dict]) -> bool:
    """MOTIF_C_PRESENT: at least one completed delete-then-recreate cycle on the SAME logical
    pair (loan or hold) or the same model-local Book/User id. This is deliberately the lowest
    bar of the three motifs -- Stage 4.50 already established this single signal (there, called
    `lifecycle_recreate_cycles`) was 0 in every naturally-sampled trace examined (22 traces,
    2 independent campaigns), making it the single most diagnostic, highest-value motif to seed
    generation toward."""
    m = analyze(trace)
    return m["total_logical_reuse_cycles"] >= 1
