"""Regression tests for stage4_24_replay_preflight.py (Workstream D correction: skip guaranteed-
to-fail real-SUT replay on traces with a confirmed Root-Cause-A UnmappedIdError defect, per Stage
4.20's diagnosis). Positive control, negative control, and a real-SUT byte-identical equivalence
check against the unmodified official evaluator -- run manually (launches real SUT processes;
not wired into a CI-style auto-runner, consistent with every other real-SUT script in this
research program)."""
import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parents[3]  # .../bug_detection_eval
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research" / "stage4_diagnosis" / "scripts"))

import state_fault_adapters as sfa  # noqa: E402
from stage4_24_replay_preflight import (  # noqa: E402
    trusted_violations, evaluate_candidate_state_faults_preflight,
)

POOLS = EVAL_DIR / "research_analysis" / "final_optimization" / "overnight_research_campaign" / "data" / "pools"


def _load(pool_idx, trace_idx):
    pool = json.loads((POOLS / f"pool_{pool_idx}.json").read_text(encoding="utf-8"))
    return pool[trace_idx]


def test_known_root_cause_a_trace_is_flagged():
    """pool_3/slot_0: Stage 4.13/4.20's own documented BOOK3/event-52 Root-Cause-A example."""
    trace = _load(3, 0)
    rest = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
    v = trusted_violations(rest)
    assert v, "expected pool_3/slot_0 to be flagged"
    assert v[0]["placeholder"] == "@{BOOK3}" and v[0]["event_index"] == 52


def test_clean_trace_is_not_flagged():
    trace = _load(3, 1)
    rest = [e for e in trace if (e.get("data") or {}).get("lib") == "REST"]
    assert trusted_violations(rest) == []


def test_flagged_trace_short_circuits_without_sut_launch():
    import time
    trace = _load(3, 0)
    t0 = time.time()
    result = evaluate_candidate_state_faults_preflight([trace], fault_ids=("F4",))
    elapsed = time.time() - t0
    assert elapsed < 5.0, "a short-circuited trace must not launch a real SUT (would take seconds)"
    assert result["preflight_skipped_traces"] == [0]
    assert result["per_trace"][0]["faults"]["F4"]["classification"] == "REPLAY_INCOMPLETE"
    assert result["per_trace"][0]["faults"]["F4"]["reason"] == "trace_structural_defect"


def test_real_sut_byte_identical_on_non_flagged_trace():
    """REAL-SUT test: pool_3/slot_1 has 7 real C1 structural candidates, forcing a real paired
    replay in both the original function and the wrapper. Their results must be byte-identical."""
    trace = _load(3, 1)
    orig = sfa.evaluate_candidate_state_faults([trace], fault_ids=("C1",))
    wrap = evaluate_candidate_state_faults_preflight([trace], fault_ids=("C1",))
    assert orig["per_trace"][0]["faults"]["C1"] == wrap["per_trace"][0]["faults"]["C1"]
    assert orig["fault_detected"] == wrap["fault_detected"]
    assert orig["fault_applicable_traces"]["C1"] == wrap["fault_applicable_traces"]["C1"]


def test_mixed_ensemble_isolates_flagged_from_real():
    """REAL-SUT test: a 2-trace ensemble [real-candidate trace, flagged trace] must resolve the
    real trace exactly as the original function would, while skipping the flagged one, with no
    index cross-contamination."""
    trace_real = _load(3, 1)
    trace_flagged = _load(3, 0)
    orig_real_only = sfa.evaluate_candidate_state_faults([trace_real], fault_ids=("C1",))
    wrap_mixed = evaluate_candidate_state_faults_preflight([trace_real, trace_flagged], fault_ids=("C1",))
    assert wrap_mixed["preflight_skipped_traces"] == [1]
    assert wrap_mixed["per_trace"][0]["faults"]["C1"] == orig_real_only["per_trace"][0]["faults"]["C1"]
    assert wrap_mixed["per_trace"][1]["faults"]["C1"]["classification"] == "REPLAY_INCOMPLETE"
    assert wrap_mixed["per_trace"][1]["faults"]["C1"]["reason"] == "trace_structural_defect"
    assert wrap_mixed["fault_applicable_traces"]["C1"] == orig_real_only["fault_applicable_traces"]["C1"]


if __name__ == "__main__":
    test_known_root_cause_a_trace_is_flagged()
    print("PASS: test_known_root_cause_a_trace_is_flagged")
    test_clean_trace_is_not_flagged()
    print("PASS: test_clean_trace_is_not_flagged")
    test_flagged_trace_short_circuits_without_sut_launch()
    print("PASS: test_flagged_trace_short_circuits_without_sut_launch")
    test_real_sut_byte_identical_on_non_flagged_trace()
    print("PASS: test_real_sut_byte_identical_on_non_flagged_trace")
    test_mixed_ensemble_isolates_flagged_from_real()
    print("PASS: test_mixed_ensemble_isolates_flagged_from_real")
    print("\nALL TESTS PASS")
