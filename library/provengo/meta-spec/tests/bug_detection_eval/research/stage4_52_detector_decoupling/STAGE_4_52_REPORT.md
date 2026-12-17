# Stage 4.52 — Detector Decoupling, Production Integration & Natural-Trace Revalidation

See the chat response for the complete narrative report. This file records the file-level
trail: what was read, what was changed, what was reverted, and where the evidence lives.

## Files read (audit)
- `research_analysis/final_optimization/full_15_fault_reassessment/scripts/evaluate_selected_ensemble_v3.py`, `evaluate_selected_ensemble_v4.py`
- `research_analysis/final_optimization/full_15_fault_reassessment/scripts/b2_generalized_adapter.py`, `b3_deferred_repair_adapter.py`, `b456_fault_adapters.py`
- `research_analysis/final_optimization/stage1_4_1_operational_readiness/scripts/cached_evaluate_v4.py`
- `research_analysis/final_optimization/stage1_4_cache_infrastructure/scripts/replay_protocol.py`
- `research_analysis/ranking_framework_v3/src/state_fault_adapters.py`, `trace_observer.py`
- `research_analysis/ranking_framework_v2/src/fault_pipeline_adapter.py`
- `research/stage4_diagnosis/scripts/stage4_24_replay_preflight.py`
- `research/stage4_51_complex_state_guided_generation/milestones/detectors.py`

## Files changed (kept)
- `research/stage4_51_complex_state_guided_generation/milestones/detectors.py` — comment-only
  correction notes on `detect_B2`/`detect_B3`, pointing at the real production adapters. No
  logic change.

## Files changed then reverted (net zero diff)
- `research_analysis/final_optimization/full_15_fault_reassessment/scripts/b2_generalized_adapter.py`
  — attempted success-gate hardening on `find_b2_chain_candidates`; broke the existing
  `test_b2_generalized.py` (which relies on events with no `expectedResponseCodes` field being
  treated as implicitly successful) with no demonstrated behavioral benefit on any constructed
  scenario. Reverted.
- `research_analysis/final_optimization/stage1_4_cache_infrastructure/scripts/replay_protocol.py`
  — `EVALUATOR_VERSION` bump accompanying the above; reverted alongside it.

## New files (this stage)
- `structural_scan_b2_b3.py` — real-finder structural scan of Stage 4.51's existing Arm A/B/C pools.
- `revalidate_arm_c_production_detector.py` — frozen-queue real paired-SUT replay via the real
  production detector, on Arm C only (Arm A/B had zero structural candidates).
- `tests/repro_b2_finder_success_gate_bug.py` — the (null-result) repro attempt for the reverted fix.
- `data_structural_scan_b2_b3.json`, `data_arm_c_production_detector_revalidation.json` — raw evidence.
