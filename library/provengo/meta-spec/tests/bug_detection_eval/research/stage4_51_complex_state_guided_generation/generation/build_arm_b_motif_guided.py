"""Stage 4.51 Arm B: generic motif-guided selection.

Scores every trace in the 100-trace natural source pool (arm_B_natural_source_lean.json,
produced the same way as Arm A -- `provengo sample`, no fault-specific guidance) with the
three new complex-State motifs (A: relationship chain, B: deferred effect, C: reuse after
release) PLUS the existing Track-2 structural metrics, selects the top 50 by combined
score, and splits them into 5 pools of 10.

No fault-outcome signal enters this selection -- motifs are fault-independent structural
features of a trace, exactly like Track 2's original `select_structural_pool.py`. This is
"guided" by generic complex-state shape, not by knowledge of which trace triggers which bug.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
EVAL_DIR = STAGE_DIR.parents[1]
POOLS_DIR = STAGE_DIR / "data" / "pools"

sys.path.insert(0, str(STAGE_DIR / "motifs"))
sys.path.insert(0, str(EVAL_DIR / "candidate_generation_design"))
import motif_a_relationship_chain as MA  # noqa: E402
import motif_b_deferred_effect as MB  # noqa: E402
import motif_c_reuse_after_release as MC  # noqa: E402
from structural_metrics import analyze as structural_analyze  # noqa: E402

N_POOLS = 5
POOL_SIZE = 10
K = N_POOLS * POOL_SIZE  # 50


def norm(values):
    lo, hi = min(values), max(values)
    return [(0.5 if hi == lo else (v - lo) / (hi - lo)) for v in values]


def main():
    pool = json.loads((POOLS_DIR / "arm_B_natural_source_lean.json").read_text())

    a_metrics, b_metrics, c_metrics, s_metrics = [], [], [], []
    for trace in pool:
        a_metrics.append(MA.analyze(trace))
        b_metrics.append(MB.analyze(trace))
        c_metrics.append(MC.analyze(trace))
        s_metrics.append(structural_analyze(trace))

    chain_depth = norm([m["chain_depth"] for m in a_metrics])
    crossed = norm([m["crossed_relationship_count"] for m in a_metrics])
    qualifying_books = norm([m["qualifying_book_count"] for m in b_metrics])
    reuse_cycles = norm([m["total_logical_reuse_cycles"] for m in c_metrics])
    revisit_depth = norm([m["entity_revisit_depth"] for m in s_metrics])
    fanout = norm([m["max_cross_entity_fanout"] for m in s_metrics])

    combined = [
        chain_depth[i] + crossed[i] + qualifying_books[i] + reuse_cycles[i]
        + revisit_depth[i] + fanout[i]
        for i in range(len(pool))
    ]
    ranked = sorted(range(len(pool)), key=lambda i: -combined[i])
    selected_indices = ranked[:K]

    print(f"pool size={len(pool)}, selecting top {K} by combined motif+structural score")
    for rank, idx in enumerate(ranked[:K]):
        print(f"  rank {rank+1}: trace {idx} combined={round(combined[idx],3)} "
              f"chain_depth={a_metrics[idx]['chain_depth']} "
              f"crossed={a_metrics[idx]['crossed_relationship_count']} "
              f"qual_books={b_metrics[idx]['qualifying_book_count']} "
              f"reuse={c_metrics[idx]['total_logical_reuse_cycles']} "
              f"revisit_depth={s_metrics[idx]['entity_revisit_depth']} "
              f"fanout={s_metrics[idx]['max_cross_entity_fanout']}")

    selected = [pool[i] for i in selected_indices]
    presence_summary = {
        "motif_a_present_count": sum(1 for i in selected_indices if MA.present(pool[i])),
        "motif_b_present_count": sum(1 for i in selected_indices if MB.present(pool[i])),
        "motif_c_present_count": sum(1 for i in selected_indices if MC.present(pool[i])),
    }
    print("\nmotif presence among selected 50:", presence_summary)

    arm_b_dir = POOLS_DIR / "arm_B"
    arm_b_dir.mkdir(parents=True, exist_ok=True)
    for pool_idx in range(N_POOLS):
        start = pool_idx * POOL_SIZE
        end = start + POOL_SIZE
        pool_traces = selected[start:end]
        (arm_b_dir / f"pool_{pool_idx + 1}.json").write_text(json.dumps(pool_traces))
        (arm_b_dir / f"pool_{pool_idx + 1}_manifest.json").write_text(json.dumps({
            "arm": "B_motif_guided",
            "label": "Selected from 100-trace natural source pool by combined motif A+B+C "
                      "+ structural (revisit_depth, fanout) score. No fault-outcome signal used.",
            "pool_index": pool_idx + 1,
            "selected_source_indices": selected_indices[start:end],
        }, indent=2))

    (arm_b_dir / "selection_summary.json").write_text(json.dumps({
        "source_pool": "arm_B_natural_source_lean.json",
        "source_pool_size": len(pool),
        "selected_count": K,
        "motif_presence_among_selected": presence_summary,
        "selected_source_indices": selected_indices,
    }, indent=2))

    print(f"\nArm B split into {N_POOLS} pools of {POOL_SIZE} under {arm_b_dir}")


if __name__ == "__main__":
    main()
