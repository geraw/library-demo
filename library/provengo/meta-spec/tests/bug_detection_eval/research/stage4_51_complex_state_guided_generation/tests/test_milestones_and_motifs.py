"""Stage 4.51 section 4/5: positive and negative regression tests for the milestone trackers and
the three generic motifs. Positive control = the six canonical, live-SUT-confirmed seed traces
(each must reach milestone level 5 for its own fault). Negative control = a trivial trace with no
B1-B6 structure at all (every tracker and motif must read 0/False)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
sys.path.insert(0, str(STAGE_DIR / "milestones"))
sys.path.insert(0, str(STAGE_DIR / "motifs"))
sys.path.insert(0, str(STAGE_DIR / "generation"))

from trackers import TRACKERS  # noqa: E402
import motif_a_relationship_chain as motif_a  # noqa: E402
import motif_b_deferred_effect as motif_b  # noqa: E402
import motif_c_reuse_after_release as motif_c  # noqa: E402
from trace_recorder import TraceRecorder  # noqa: E402

SEED_DIR = STAGE_DIR / "generation" / "seeded_traces"


def trivial_negative_trace() -> list[dict]:
    t = TraceRecorder()
    u1 = t.create_user("U1")
    b1 = t.create_book("B1")
    t.loan(u1, b1)
    return t.to_trace()


def run():
    failures = []
    passes = []

    for fault_id in ("B1", "B2", "B3", "B4", "B5", "B6"):
        trace = json.loads((SEED_DIR / f"{fault_id.lower()}_canonical_pool.json").read_text())[0]
        result = TRACKERS[fault_id](trace)
        ok = result["level"] == result["max_level"]
        (passes if ok else failures).append(
            f"POSITIVE {fault_id}: level={result['level']}/{result['max_level']} {'OK' if ok else 'FAIL'} detail={result.get('detail')}"
        )

    neg_trace = trivial_negative_trace()
    for fault_id, tracker in TRACKERS.items():
        result = tracker(neg_trace)
        ok = result["level"] == 0
        (passes if ok else failures).append(
            f"NEGATIVE {fault_id}: level={result['level']} {'OK' if ok else 'FAIL'}"
        )

    for fault_id in ("B1", "B2", "B3", "B4", "B5", "B6"):
        trace = json.loads((SEED_DIR / f"{fault_id.lower()}_canonical_pool.json").read_text())[0]
        a, b, c = motif_a.present(trace), motif_b.present(trace), motif_c.present(trace)
        passes.append(f"MOTIFS {fault_id}: A={a} B={b} C={c}")

    a, b, c = motif_a.present(neg_trace), motif_b.present(neg_trace), motif_c.present(neg_trace)
    ok = not (a or b or c)
    (passes if ok else failures).append(f"NEGATIVE MOTIFS: A={a} B={b} C={c} {'OK' if ok else 'FAIL'}")

    print("\n".join(passes))
    if failures:
        print("\n=== FAILURES ===")
        print("\n".join(failures))
        sys.exit(1)
    print("\nALL REGRESSION CHECKS PASSED")


if __name__ == "__main__":
    run()
