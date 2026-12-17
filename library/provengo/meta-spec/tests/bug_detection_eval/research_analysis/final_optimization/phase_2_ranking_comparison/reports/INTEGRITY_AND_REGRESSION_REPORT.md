# Integrity and Regression Report

## Protected files — verified untouched (git diff, checked at start and end of this phase)

| File | `git diff` |
|---|---|
| `library/provengo/meta-spec/ensemble-code.js` | empty |
| `library/interfaces.library.js` | empty |
| `library/lib_stories.js` | empty |
| `library/dal.js` | empty |
| `library/benchmark-v001/java/StrictGuidedRun.java` | empty |
| `library/ess-experiment/src/StrictGuidedRun.java` | empty |
| `library/provengo/meta-spec/tests/bug_detection_eval/fault_oracles.py` | empty |
| `library/provengo/meta-spec/tests/bug_detection_eval/sut_launcher.py` | empty |
| `library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py` | empty |
| `library/provengo/meta-spec/tests/bug_detection_eval/doctoral_sut_copies/` (whole tree) | empty |

## Git state

- Branch: `ranking-framework-improvements` (unchanged throughout this phase)
- HEAD: `b1bf56f` (unchanged — this phase made zero commits)
- `master`: `44adbe9380a2ca97f8a23eabbc450e506f8e0a9b` (unchanged)
- Backup branch `parameter-coverage-redesign-backup-ece67d7`: `ece67d799c9f9548669b1c8b0df36418b60977a5` (unchanged)
- `git diff --cached --stat`: empty (nothing staged)
- `git status --short --untracked-files=no`: empty (no tracked-file changes outside this phase's
  own new, untracked `phase_2_ranking_comparison/` directory)
- No commit, push, merge, or branch switch performed this phase.

## No historical data overwritten

All reads from `ranking_framework_v2/v3/v4/v5`, the three prior read-only audits, and the original
`real_fault_detection_sprint/` were read-only. This phase's only writes are new files under
`bug_detection_eval/research_analysis/final_optimization/phase_2_ranking_comparison/`.

## Regression tests

`tests/test_select_all_functions.js` — 3/3 PASS:
1. `ensemble-code.js` unmodified (git diff empty).
2. `mink5RankingFunction`'s real score/selection on Phase 4's `pool_0` matches the score/selection
   Phase 4 actually recorded from the real CLI (exact match, not approximate).
3. `combinedCoverageFunctionV3` and `ws1BalancedRankingFunction` select identically on `pool_0`
   (mathematical-equivalence regression guard).

No reimplementation-fidelity test was needed for the other 6 research functions beyond test 2/3
above, because `src/select_all_functions.js` calls them directly from the unmodified source via a
vm sandbox rather than reimplementing any formula — there is no reimplementation gap for those
functions to test.

## Known honest gaps (not defects, disclosed scope limits)

- All 14 pre-registered fresh replays completed by the end of this phase (the batch finished
  while this report was being written — an earlier draft of this note said 3-5 were pending;
  corrected here once the final completion notification arrived). Final coverage: 6 of 11 pools
  now have full 8-function data (`v4_pool_0/1/2`, `v5_pool_0/3/6`).
- 8 `REPLAY_ERROR` instances on F2 and 5 on F4 (see `PER_FAULT_DETECTION_ANALYSIS.md`) were not
  root-caused this phase — reported honestly, never recoded as `NOT_DETECTED`.
- Section 10 (feature × ranking-function interaction) was not attempted this phase — disclosed
  explicitly in `RANKING_FEATURE_INTERACTION_RESULTS.md`, not silently dropped.

## Disk

~36-40GB free throughout this phase's actual execution (volatile before this phase started, for
reasons outside this workflow's control — see `DISK_AND_RUNTIME_MANAGEMENT.md`). No new candidate
pools generated. This phase's own new data footprint is small (JSON selection/replay output only).
