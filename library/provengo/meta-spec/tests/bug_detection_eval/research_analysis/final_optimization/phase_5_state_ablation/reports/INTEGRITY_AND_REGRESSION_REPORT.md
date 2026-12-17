# Integrity and Regression Report

## Recovery from the 5-hour API usage limit interruption

The dead process's final progress note ("12/14 — two more to go") was a **stale snapshot, not the
true state**. Direct inspection of `data/new_replays/` on resume showed all 14 originally-registered
LOO replays had actually completed and persisted to disk before the connection dropped (timestamps
through 01:51), merged cleanly via the already-written `src/build_loo_fault_table.js` with zero
gaps. The genuinely incomplete work was a *second*, later-stage batch — the 13 planned
mask7/mask24 replays (`data/subset_extra_needed_replays.json`) — which had not started at all. This
batch was run to completion this session (7 new replays written, 6 deduped against
already-existing results), using the existing `src/run_loo_replays.py` unmodified, pointed at the
new plan file. No completed work was re-run; nothing was regenerated.

## Regression tests

- `tests/test_regression_full_five.md`: PASS. `subset_select.js`'s full-5-feature configuration
  reproduces Phase 2's real `hy3ProfileALogRankingFunction` selection on `v4_pool_0` exactly
  (indices `[0,1,7,8,9]`, score 100, 1 exact tie) — zero reimplementation gap at the baseline
  configuration.
- Exhaustive-selection cross-validation: the LOO 4-feature-mask selection-divergence counts
  (`loo_summary.json`) match the equivalent masks inside the independently-computed 32-subset sweep
  (`subset32_summary.json`) exactly — two different code paths agree.

## Protected-file integrity

Verified via `git diff --stat` on `ensemble-code.js`, `interfaces.library.js`, `lib_stories.js`,
`dal.js` at the start and end of this recovery session: **empty both times**. `StrictGuidedRun.java`,
`fault_oracles.py`, `sut_launcher.py`, and `replay_driver.py` were read (for reuse via import/vm
sandbox, exactly as every prior phase this session has done) but never opened for writing by any
tool call in this recovery; `git status --short --untracked-files=no` is empty (these Python files
are untracked, so git diff does not apply to them directly, but no edit was ever made). No
protected directory (`doctoral_sut_copies/`, any prior phase's `reports/`/`data/`, `ranking_pilot_3fault/`)
was touched.

## Git state

Branch `ranking-framework-improvements` @ `b1bf56f`, unchanged throughout. Nothing staged, committed,
or pushed. `git status --short --untracked-files=no` clean before and after.

## Disk

Stable at 34GB free (93% used) throughout this recovery session — no drop requiring the ~5GB
stop-and-report threshold. The 21 new real replays added negligible footprint (JSON result files,
hundreds of bytes to a few KB each); no new candidate pools were generated this phase (none were
needed — all experiments reused the existing 11 development pools).

## All 12 required deliverables confirmed present

`ORIGINAL_STATE_FEATURE_INVENTORY.md`, `LEAVE_ONE_OUT_RESULTS.md`, `ALL_32_SUBSETS_ANALYSIS.md`,
`FEATURE_REDUNDANCY_ANALYSIS.md`, `FEATURE_INTERACTION_ANALYSIS.md`, `STATE_CTD_INTERACTION.md`,
`PER_FAULT_ABLATION_RESULTS.md`, `STATISTICAL_ANALYSIS.md`, `FINAL_STATE_FEATURE_RECOMMENDATION.md`,
`INDEPENDENT_CONFIRMATION_PROTOCOL.md`, `HEBREW_ADVISOR_REPORT.md`, `INTEGRITY_AND_REGRESSION_REPORT.md`
(this file) — all present under
`library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_5_state_ablation/reports/`.
