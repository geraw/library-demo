# Stage 3.6 Integrity Report

- Branch: `ranking-framework-improvements` (unchanged throughout).
- Protected files confirmed byte-identical via `git diff --stat` (empty): `library/mutants-v003/mutants.py`,
  `library/provengo/spec/js/dal.js`, `library/provengo/spec/js/interfaces.library.js`,
  `library/provengo/spec/js/lib_stories.js`, `library/provengo/meta-spec/ensemble-code.js`.
  `fault_oracles.py` is untracked by git since before this session (part of the pre-existing
  untracked `bug_detection_eval` tree) and was only read, never written, in this stage.
- No original SUT (`library/mutants-v003/mutants.py`), DAL, model, ESS, or oracle file was
  modified. All new logic lives in new, additive research-layer files under
  `research_analysis/final_optimization/full_15_fault_reassessment/scripts/` and `data/`.
- No Provengo model change was made, considered as "safe to just do," or left ambiguous: C2 was
  investigated and re-confirmed to require one, and the user's explicit, unconditional
  prohibition was treated as final.
- No ranking/state/CTD/weighting/ensemble-size comparison experiment was run. All replay activity
  in this stage was either (a) building/validating the new B3 adapter against synthetic
  hand-built sequences and the real healthy/faulty SUT, or (b) regression-checking the v4
  pipeline against 2 already-selected real ensembles from prior stages.
- No historical result file was overwritten. `evaluate_selected_ensemble_v3.py` and its data were
  read, never edited; v4 is a new, separate file.
- Nothing staged, committed, or pushed.
- Disk: stable at 28GB free on `C:` throughout (well above the 5GB stop threshold).
- Single writer: the duplicate fork the user's coordinator had accidentally launched in parallel
  for an earlier stage was confirmed stopped before this stage began; this stage ran as the sole
  writer to the campaign directory.

## Deliverables produced this stage

- `STAGE_3_6_B3_LEGITIMATE_TRACE_INVESTIGATION.md`
- `STAGE_3_6_C2_LEGITIMATE_TRACE_INVESTIGATION.md`
- `STAGE_3_6_INTEGRITY_REPORT.md` (this file)
- `scripts/b3_deferred_repair_chain.py` (hand-derived 23-event sequence, live-SUT positive +
  negative control)
- `scripts/b3_deferred_repair_adapter.py` (generalized finder/detector + standalone corpus-scan
  entry point)
- `scripts/evaluate_selected_ensemble_v4.py` (14-fault pipeline: v3's 13 + B3)
- `data/b3_deferred_repair_chain_result.json`, `data/b3_deferred_repair_corpus_scan.json`,
  `data/b3_deferred_repair_candidate_trace.json`
- `data/regression_v4_pool_6.json`, `data/regression_v4b_pool_1.json` (regression checks, 0
  mismatches against v3's saved results on both)
- Updated `FULL_15_FAULT_VALIDATION.csv` (B3 row rewritten; C2 row annotated with the
  re-confirmation)
- Updated `RECOVERY_STATE.md` and `06_FULL_15_FAULT_READINESS.md`

## Net effect on the 15-fault readiness gate

Before this stage: 13/15 wired, B3 and C2 excluded pending user decision.
After this stage: **14/15 wired** (B1, B2, B4, B5, B6, F1-F6, C1, C3, **B3**). Only C2 remains
excluded, now with a doubly-confirmed (Stage 3.5 + Stage 3.6, two independent readings of the
model source) structural reason that requires a protected-file change the user has forbidden.
