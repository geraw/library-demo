# Stage 2 — Source Evidence Trail

Exact files read and commands run during this audit, for reproducibility.

## Files read directly (not summarized from reports alone)

- `library/provengo/meta-spec/tests/bug_detection_eval/fault_oracles.py` (full file, 617 lines) —
  every `check_<ID>` function's docstring and assertion logic read in full.
- `library/provengo/meta-spec/tests/bug_detection_eval/test_fault_oracles.py` (full file, 328 lines).
- `library/provengo/meta-spec/tests/bug_detection_eval/doctoral_sut_copies/BUG_README.MD` (full file).
- `library/provengo/meta-spec/tests/bug_detection_eval/doctoral_sut_copies/PROVENANCE.md` (full file).
- `library/provengo/meta-spec/tests/bug_detection_eval/ORACLE_VALIDATION_REPORT.md` (full file, 346 lines).
- `library/provengo/meta-spec/tests/bug_detection_eval/ALL_FAULTS_REACHABILITY_REPORT.md` (full file, 254 lines).
- `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/ranking_framework_v3/src/state_fault_adapters.py` (header + function/dict signatures).
- `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/ranking_framework_v4/src/evaluate_selected_ensemble.py` (full header and body/state dispatch logic, ~100 lines).
- `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_6_final_state_validation/src/build_master_cache.py` (full file).
- `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_6_final_state_validation/src/compute_mandatory_results_v2.py` (header + `APPLICABLE_FAULTS` definition).
- `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_2_ranking_comparison/src/run_replay_plan.py` (import lines).
- `research_analysis/final_optimization/full_15_fault_reassessment/RECOVERY_STATE.md` (Stage 1's output, read before starting).

## Commands run (all read-only / no SUT process started)

```
git branch --show-current
git status --short
df -h .
find . -maxdepth 2 -iname "*fault_oracles*" ...   # locate key files
cd .../bug_detection_eval && python test_fault_oracles.py
grep -rl "fault_oracles\|ORACLES\[" --include="*.py" .
grep -n "FINDERS\|DETECTORS\|FAULT_FAMILY" state_fault_adapters.py
grep -oE "\"(B[1-6]|F[1-6]|C[1-3])\"" <various generic-pipeline scripts>
```

No SUT subprocess was launched, no trace pool was generated, no file outside this new
`full_15_fault_reassessment/` directory was written to.

## Grep sweep results (raw, for traceability)

Fault-ID literal coverage found per generic-pipeline script (see `02_FAULT_INVENTORY_15.md`
for interpretation):

```
ranking_framework_v3/src/state_fault_adapters.py        -> F3 F4 C1 C3 B2
ranking_framework_v4/src/evaluate_selected_ensemble.py  -> B2 C1 C3 F2 F3 F4 F5   (+ B1,F1,F6 via imported FAULTS dict)
phase_6_final_state_validation/src/compute_mandatory_results.py     -> B1 B2 C3 F1 F2 F3 F4 F5 F6
phase_6_final_state_validation/src/compute_mandatory_results_v2.py  -> B1 B2 C3 F1 F2 F3 F4 F5 F6
phase_6_final_state_validation/src/make_frozen_config.py            -> B1 B2 C1 C3 F1 F2 F3 F4 F5 F6
phase_6_final_state_validation/src/statistical_analysis_p6.py       -> B1 B2 C3 F1 F2 F3 F4 F5 F6
```

No occurrence of B3, B4, B5, B6, or C2 was found in any generic-pipeline script searched. This
negative result (absence, not just presence) is the direct evidentiary basis for classifying
B4/B5/B6 as category D and B3 as lacking integration on top of its unresolved activation.
