"""Stage 4.53 Part 5: assemble the outcome-informed, benchmark-optimized Arm C ensemble and run
it through the REAL, unmodified production evaluator (evaluate_ensemble_full_v4, Stage 3.6/the
exact Stage 4.52.1 baseline) to get the authoritative D(E) -- never a hand-rolled reimplementation
of detection logic.

Ensemble composition (explicitly oracle-assisted/benchmark-specific, per Part 5's Arm C label):
  slot 0: the literature_v003-merged trace (B1+B2+B3+B4+B5+B6, 117 events) -- real-SUT confirmed
          6/6 in replay_merged_literature_trace.py.
  slot 1: the netbox_gitea-merged trace (F1+F2+F3+F4+F5+F6, 42 events) -- real-SUT confirmed 6/6
          in replay_merged_netbox_trace.py.
  slot 2: the featurefuzz-merged trace (C1+C3, 13 events) -- real-SUT confirmed 2/2 in
          replay_merged_featurefuzz_trace.py.
  slot 3, 4: two UNMODIFIED natural traces from the frozen Arm A pool (pool_1.json, traces 0 and
             1) -- filler slots, included per Part 4's "never disguise seeded as natural" (these
             really are natural, unmodified, provenance-tagged) and to keep the ensemble at the
             protocol's standard 5-trace size.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "stage1_4_cache_infrastructure" / "scripts"))

from build_and_verify_offline import build_merged as build_literature_merged  # noqa: E402
from build_and_verify_netbox_offline import build_merged as build_netbox_merged  # noqa: E402
from build_and_verify_featurefuzz_offline import build_merged as build_featurefuzz_merged  # noqa: E402

from evaluate_selected_ensemble_v4 import evaluate_ensemble_full_v4  # noqa: E402


def main():
    lit_events, _ = build_literature_merged()
    netbox_events, _, _, _ = build_netbox_merged()
    ff_events, _, _, _ = build_featurefuzz_merged()

    natural_pool = json.loads(
        (EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation" / "data" / "pools"
         / "arm_a" / "pool_1.json").read_text()
    )
    natural_0 = natural_pool[0]
    natural_1 = natural_pool[1]

    pool = [lit_events, netbox_events, ff_events, natural_0, natural_1]
    provenance = ["SEEDED_B1-B6_MERGED", "SEEDED_F1-F6_MERGED", "SEEDED_C1_C3_MERGED",
                  "NATURAL_arm_a_pool_1_trace_0", "NATURAL_arm_a_pool_1_trace_1"]
    print("Pool sizes (events):", [len(t) for t in pool])
    print("Provenance:", provenance)

    result = evaluate_ensemble_full_v4(pool, [0, 1, 2, 3, 4], label="stage4_53_arm_c_outcome_informed")
    result["provenance"] = provenance

    out_path = HERE / "data" / "arm_c_ensemble_real_evaluation.json"
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, default=str))
    print("\nWrote", out_path)

    print("\n=== Arm C D(E) summary ===")
    print(json.dumps({k: v for k, v in result.items() if k not in ("per_trace", "diagnostics", "evidence")}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
