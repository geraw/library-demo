# Stage 3.5, Task 6: Integrity Report

## Branch / git / disk

- Branch: `ranking-framework-improvements` (confirmed via `git branch --show-current`),
  unchanged throughout this stage.
- `git status --short` shows no staged or modified tracked files; the only change is the new,
  entirely additive `full_15_fault_reassessment/` directory tree (untracked, as it has been since
  Stage 1).
- Disk: 28GB free at both the start and end of this stage (448GB/476GB used, 95%) -- well above
  the 5GB safety floor; no large pool generation was attempted (none was authorized).
- Nothing staged, committed, or pushed.

## Protected files -- confirmed byte-identical

`git diff --stat` against HEAD, re-run at the end of this stage, is empty for every protected
file this stage could plausibly have touched:
- `library/provengo/spec/js/dal.js`, `interfaces.library.js`, `lib_stories.js`
- `library/provengo/meta-spec/ensemble-code.js`
- `library/provengo/meta-spec/tests/bug_detection_eval/fault_oracles.py`, `sut_launcher.py`
- `library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py`
- `library/mutants-v003/mutants.py`, `original.py`
- `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/ranking_framework_v3/src/state_fault_adapters.py`,
  `trace_observer.py` (read extensively this stage, never edited)
- `library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/full_15_fault_reassessment/` files
  from Stage 1-3 (02_FAULT_INVENTORY_15.*, 03_*, 05_*, 06_*, B2/B3/B4_B5_B6/C1 Stage-3 reports,
  REGRESSION_RESULTS.md, STAGE_2_*/STAGE_3_INTEGRITY_REPORT.md) -- all left exactly as Stage 3
  left them; this stage only ADDED new files (listed below) and updated `06_FULL_15_FAULT_READINESS.md`
  and `RECOVERY_STATE.md` in place (both explicitly designated as living/updated documents by
  every prior stage).

`feature-mutants-v001/server.py` was read (for C2's investigation) but not modified -- confirmed
no diff (it is also untracked, like the rest of `doctoral_sut_copies/`-adjacent material; no
write call was made to it in this session).

## No model file was modified

Despite C2's investigation surfacing a path that WOULD require a Provengo model change to fully
resolve, no such change was made -- `interfaces.library.js`, `lib_stories.js`, and `dal.js` are
all confirmed byte-identical. The decision is explicitly left to the user
(`STAGE_3_5_C2_REACHABILITY.md`).

## Oracles not weakened

No existing Oracle (`fault_oracles.py`'s functions, or `state_fault_adapters.py`'s detectors) was
loosened to force a detection. The two bugs found and fixed this stage (the missing
`successor['bookId']!=b` guard in the B2 finder, and the ensemble-status rollup reimplementation
bug) were both fixes toward CORRECTNESS, both caught by independent verification (a unit test
against known ground truth, and a direct regression comparison against Stage 3's saved results)
before being reported as final -- not discovered after the fact.

## New files added this stage (all additive, all under `full_15_fault_reassessment/`)

`scripts/`: `b2_generalized_adapter.py`, `test_b2_generalized.py`, `b2_chain_pool_scan.py`,
`b2_chain_real_trace_validation.py`, `c2_direct_api_oracle.py`, `c2_pool_scan.py`,
`evaluate_selected_ensemble_v3.py`.
`data/`: `b2_chain_real_validation_pool_8_t9.json`, `b2_chain_real_validation_pool_7_t8.json`,
`c2_direct_api_oracle_result.json`, `select_v4_pool_1.json`, `select_v5_pool_6.json`,
`regression_v3_v4_pool_1.json`, `regression_v3_v5_pool_6.json` (superseded by the fixed version
below, kept for the record), `regression_v3_v5_pool_6_fixed.json`.
Reports: this file, plus the other 9 Stage 3.5 deliverables listed in `RECOVERY_STATE.md`.

## Live SUT processes

All SUT subprocesses launched via `sut_launcher.py`'s context managers (`start_literature_v003`,
`start_featurefuzz`) were started and torn down within their own `with` blocks throughout this
stage -- no orphaned process was left running (consistent with every prior phase's use of the
same launcher).
