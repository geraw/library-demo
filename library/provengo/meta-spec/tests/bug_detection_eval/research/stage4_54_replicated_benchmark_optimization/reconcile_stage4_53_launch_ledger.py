"""Stage 4.54 Part 2: authoritative launch ledger for Stage 4.53, built by instrumenting the
REAL sut_launcher.start_literature_v003/start_netbox_gitea/start_featurefuzz functions with a
counter (wrapping, never editing them) and re-running the EXACT same calls Stage 4.53 made --
never guessed from memory.

This also re-runs the Stage 4.53 Arm C ensemble evaluation itself (build_and_evaluate_arm_c_ensemble.py's
exact pool/indices) to count ITS internal launches, which the Stage 4.53 chat report never counted
at all -- that is the real, larger source of the "19 vs 23" discrepancy, not just an arithmetic slip
in the 8+11+4 sum (which is itself ALSO wrong: 8+11+4=23, not 19 -- confirmed below as a simple
addition error in the original report, on top of the missing final-ensemble count).
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from collections import Counter

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
STAGE453 = EVAL_DIR / "research" / "stage4_53_benchmark_optimized_fault_coverage"
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(STAGE453))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "stage1_4_cache_infrastructure" / "scripts"))

import sut_launcher as sl  # noqa: E402

LEDGER = Counter()
CALLS = []


def _wrap(name, fn):
    def wrapped(*a, **kw):
        LEDGER[name] += 1
        CALLS.append({"fn": name, "args": [str(x) for x in a], "kwargs": {k: str(v) for k, v in kw.items()}})
        return fn(*a, **kw)
    return wrapped


sl.start_literature_v003 = _wrap("start_literature_v003", sl.start_literature_v003)
sl.start_netbox_gitea = _wrap("start_netbox_gitea", sl.start_netbox_gitea)
sl.start_featurefuzz = _wrap("start_featurefuzz", sl.start_featurefuzz)


def run_validation_batches():
    """Re-exercise the exact 3 validation scripts' call shape (not the whole real-SUT replay --
    those are expensive and already real-SUT-confirmed; this only needs the LAUNCH COUNT, so we
    replay the real merged traces again -- this IS a real re-run, not a simulation, it just reuses
    the frozen Stage 4.53 merged traces instead of rebuilding them)."""
    import evaluate_candidate_3fault as e3f
    from fault_pipeline_adapter import evaluate_candidate_body_faults
    from state_fault_adapters import evaluate_candidate_state_faults

    lit = json.loads((STAGE453 / "data" / "merged_literature_v003_trace.json").read_text())
    netbox = json.loads((STAGE453 / "data" / "merged_netbox_gitea_trace.json").read_text())
    ff = json.loads((STAGE453 / "data" / "merged_featurefuzz_trace.json").read_text())

    before = LEDGER.copy()
    e3f.replay_full(e3f.HEALTHY_STARTERS["literature_v003"], lit)
    e3f.replay_full(lambda: e3f.FAULTY_STARTERS["literature_v003"]("B1"), lit)
    import state_fault_adapters as sfa
    sfa._replay_with_log(sfa.HEALTHY_STARTERS["literature_v003"], lit)
    for fid in ("B2", "B3", "B4", "B5", "B6"):
        sfa._replay_with_log(lambda f=fid: sfa.FAULTY_STARTERS["literature_v003"](f), lit)
    lit_launches = sum((LEDGER - before).values())

    before = LEDGER.copy()
    e3f.replay_full(e3f.HEALTHY_STARTERS["netbox_gitea"], netbox)
    e3f.replay_full(lambda: e3f.FAULTY_STARTERS["netbox_gitea"]("F1"), netbox)
    e3f.replay_full(lambda: e3f.FAULTY_STARTERS["netbox_gitea"]("F6"), netbox)
    evaluate_candidate_body_faults([netbox], fault_ids=("F2", "F5"))
    evaluate_candidate_state_faults([netbox], fault_ids=("F3", "F4"))
    netbox_launches = sum((LEDGER - before).values())

    before = LEDGER.copy()
    evaluate_candidate_state_faults([ff], fault_ids=("C1", "C3"))
    ff_launches = sum((LEDGER - before).values())

    return {"literature_v003": lit_launches, "netbox_gitea": netbox_launches, "featurefuzz": ff_launches}


def run_arm_c_ensemble():
    from evaluate_selected_ensemble_v4 import evaluate_ensemble_full_v4

    lit = json.loads((STAGE453 / "data" / "merged_literature_v003_trace.json").read_text())
    netbox = json.loads((STAGE453 / "data" / "merged_netbox_gitea_trace.json").read_text())
    ff = json.loads((STAGE453 / "data" / "merged_featurefuzz_trace.json").read_text())
    natural_pool = json.loads(
        (EVAL_DIR / "research" / "stage4_51_complex_state_guided_generation" / "data" / "pools"
         / "arm_a" / "pool_1.json").read_text()
    )
    pool = [lit, netbox, ff, natural_pool[0], natural_pool[1]]

    before = LEDGER.copy()
    result = evaluate_ensemble_full_v4(pool, [0, 1, 2, 3, 4], label="stage4_54_ledger_rerun")
    ensemble_launches = sum((LEDGER - before).values())
    return ensemble_launches, result["detected"]


def main():
    print("=== Re-running Stage 4.53's 3 validation batches (instrumented) ===")
    per_family = run_validation_batches()
    print(per_family, "sum=", sum(per_family.values()))

    print("\n=== Re-running Stage 4.53's Arm C ensemble evaluation (instrumented) ===")
    ensemble_launches, detected = run_arm_c_ensemble()
    print("ensemble-evaluation launches:", ensemble_launches, "detected:", detected)

    total = sum(per_family.values()) + ensemble_launches
    ledger = {
        "validation_batches_by_family": per_family,
        "validation_batches_total": sum(per_family.values()),
        "arm_c_ensemble_evaluation_launches": ensemble_launches,
        "grand_total_this_rerun": total,
        "launch_fn_breakdown": dict(LEDGER),
        "stage_4_53_report_claimed": {
            "literature_v003": 8, "netbox_gitea": 11, "featurefuzz": 4,
            "claimed_total": 19,
            "arithmetic_error": "8+11+4=23, not 19 -- the chat report's own sum was a simple "
                                 "addition slip (looks like 8+11 was computed and the +4 for "
                                 "featurefuzz was dropped when writing the final number)",
            "missing_from_claimed_total": "the Arm C ensemble evaluation's OWN internal launches "
                                           "(run via evaluate_ensemble_full_v4) were never counted "
                                           "at all -- the report said 'plus the 5-trace ensemble's "
                                           "own run' as if that were free, when it issued its own "
                                           "real SUT launches captured here",
        },
    }
    print("\n=== LEDGER ===")
    print(json.dumps(ledger, indent=2, default=str))

    out_dir = HERE / "data"
    out_dir.mkdir(exist_ok=True, parents=True)
    (out_dir / "stage4_53_authoritative_launch_ledger.json").write_text(json.dumps(ledger, indent=2, default=str))
    (out_dir / "stage4_53_launch_ledger_calls.json").write_text(json.dumps(CALLS, indent=2, default=str))
    print("\nWrote", out_dir / "stage4_53_authoritative_launch_ledger.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
