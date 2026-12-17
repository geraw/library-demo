"""Stage 4.51 section 3, Motif B -- DEFERRED_EFFECT_ON_LAST_RELEASE.

Business meaning: while multiple blocking relationships hold a resource (a book) simultaneously,
some operation captures or reads state tied to that resource; blockers release one at a time;
only the LAST release finalizes/materializes an effect that may be based on the stale captured
state; a subsequent observation can then reveal whether that effect is correct.

Supports B1, B3, B4 and B6, per the task's own instruction -- not derived from any one of them:
the motif's predicate only requires "N>=2 simultaneous blockers on one book, a read/capture while
N>=2, a release sequence ending with the Nth release, then a later read" -- generic lifecycle
shape, never a specific fault's field names or mutation branch.

Uses ONLY observable business operations (REST events already in the trace) and their ordering
-- never a mutant's own internal/hidden state (`st['pins']`, `pair_forward`, cache `dirty` flags
etc. are never referenced here; those belong to the per-fault milestone trackers in
../milestones/, which ARE allowed to use validated-sequence knowledge, per Stage 4.51 section 4's
own separation of concerns)."""
from __future__ import annotations

from common import hold_intervals, loan_intervals


def _blocking_intervals_per_book(trace: list[dict]) -> dict:
    """Every hold AND loan interval, grouped by bookId -- both count as "blocking relationships"
    on that book for this motif's purposes (a loan alone already keeps a book unavailable; a hold
    adds a second, independent claim on it)."""
    by_book: dict = {}
    for h in hold_intervals(trace):
        if h["bookId"] is not None:
            by_book.setdefault(h["bookId"], []).append(h)
    for l in loan_intervals(trace):
        if l["bookId"] is not None:
            by_book.setdefault(l["bookId"], []).append(l)
    return by_book


def _open_count_at(intervals: list[dict], idx: int, end_default: int) -> int:
    count = 0
    for iv in intervals:
        end = iv["end_idx"] if iv["end_idx"] is not None else end_default
        if iv["start_idx"] <= idx < end:
            count += 1
    return count


def _book_events(trace: list[dict], book_id) -> list[int]:
    """Every REST event index that references this book_id (by bookId param, or a /books/<id>
    path/q filter) -- used to find a "capture" read/write while multi-blocked, and a later
    "observation" after the last release."""
    out = []
    for idx, ev in enumerate(trace):
        data = ev.get("data", {})
        if data.get("lib") != "REST":
            continue
        params = data.get("parameters") or {}
        if params.get("bookId") == book_id or params.get("q") == book_id or params.get("id") == book_id:
            out.append(idx)
    return out


def analyze_book(trace: list[dict], book_id, intervals: list[dict]) -> dict:
    end_default = len(trace)
    release_idxs = sorted(iv["end_idx"] for iv in intervals if iv["end_idx"] is not None)
    all_book_event_idxs = _book_events(trace, book_id)

    # multi-blocker windows: indices where >=2 intervals are simultaneously open
    multi_windows = [idx for idx in range(end_default) if _open_count_at(intervals, idx, end_default) >= 2]
    if not multi_windows:
        return {"book_id": book_id, "multi_blocked": False}

    capture_idx = next((idx for idx in all_book_event_idxs if idx in multi_windows), None)

    final_release_idx = release_idxs[-1] if release_idxs else None
    intermediate_releases = [r for r in release_idxs if r != final_release_idx] if final_release_idx is not None else []
    last_drops_to_zero = (final_release_idx is not None
                           and _open_count_at(intervals, final_release_idx, end_default) == 0)

    observation_idx = None
    if final_release_idx is not None:
        observation_idx = next((idx for idx in all_book_event_idxs if idx > final_release_idx), None)

    return {
        "book_id": book_id,
        "multi_blocked": True,
        "capture_idx": capture_idx,
        "intermediate_release_count": len(intermediate_releases),
        "final_release_idx": final_release_idx,
        "final_release_drops_to_zero": last_drops_to_zero,
        "observation_idx": observation_idx,
    }


def analyze(trace: list[dict]) -> dict:
    by_book = _blocking_intervals_per_book(trace)
    per_book = {bid: analyze_book(trace, bid, intervals) for bid, intervals in by_book.items()}
    qualifying = [b for b in per_book.values() if b.get("multi_blocked") and b.get("capture_idx") is not None
                  and b.get("intermediate_release_count", 0) >= 1 and b.get("final_release_drops_to_zero")
                  and b.get("observation_idx") is not None]
    return {
        "per_book": per_book,
        "qualifying_book_count": len(qualifying),
        "qualifying_books": [b["book_id"] for b in qualifying],
    }


def present(trace: list[dict]) -> bool:
    """MOTIF_B_PRESENT: at least one book had >=2 simultaneous blockers, a capture (read/write)
    while multi-blocked, >=1 intermediate release, a final release that fully frees the book,
    and a later observation. All five conditions, in order -- matching the task's own bullet
    list exactly; a trace that only reaches "2 simultaneous holds" without the full release-then-
    observe tail does NOT count (do not count partial progress as a confirmed opportunity)."""
    return analyze(trace)["qualifying_book_count"] >= 1
