# Integrity and Regression Report

## Protected files -- verified untouched (`git diff`, checked at start and end of this phase)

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

All historical reports/data from every prior phase (v2-v5, the three read-only audits, the
original sprint, the old `ranking_pilot`/`ranking_pilot_3fault` pilots) were read-only inputs this
phase; nothing under those directories was modified.

## Git state

- Branch: `ranking-framework-improvements` (unchanged throughout -- created before this phase,
  during setup, from `parameter-coverage-redesign` @ `b1bf56f`)
- HEAD: `b1bf56f` (unchanged -- this phase made zero commits)
- `master`: `44adbe9380a2ca97f8a23eabbc450e506f8e0a9b` (unchanged)
- Backup branch `parameter-coverage-redesign-backup-ece67d7`: `ece67d799c9f9548669b1c8b0df36418b60977a5` (unchanged)
- `git diff --cached --stat`: empty (nothing staged)
- `git status --short --untracked-files=no`: empty (no tracked-file changes outside this phase's
  own new, untracked `phase_3_joint_optimization/` directory)
- No commit, push, merge, or branch switch performed.

## Phase-2 readiness check (section 4) -- resolved

1. **All 14 of Phase 2's pre-registered replays did complete** -- re-confirmed from raw
   `data/replays/*.json` file count and content, consistent with Phase 2's own corrected final
   report.
2. **F2/F4 REPLAY_ERROR root cause: found.** See `PER_FAULT_DETECTION_RESULTS.md` -- a genuine,
   reproducible `UnmappedIdError` caused by an out-of-order RTV placeholder reference in
   `v4_pool_2` trace 0 (reads `@{BOOK3}` 17 events before it is created), not the "transient SUT
   contention" Phase 2 had speculated and explicitly flagged as unverified.
3. **A real discrepancy found in Phase 2's own `PER_FAULT_DETECTION_ANALYSIS.md`**: its table says
   F2 had 11 REPLAY_ERROR instances (internally consistent, sums to 48); its prose and
   `INTEGRITY_AND_REGRESSION_REPORT.md` both say 8 (inconsistent, does not sum to 48). The table
   value (11) is correct; flagged for correction if that report is ever revised.
4. **No orphaned experiment processes from Phase 2 remained** -- checked running processes at the
   start of this phase; nothing matching Phase 2's described background PID was alive.
5. Disk: 37GB free (93% used) at start, 37GB free at end -- stable, no new large datasets
   generated (this phase's own data footprint is small JSON selection/replay output, no new
   candidate pools).

## Regression tests

- `tests/test_select_ensemble_hy2.py` -- **4/4 PASS**: (1) reproduces the real, unmodified
  `hy2ProfileBLinearRankingFunction`'s score (84.4) and selection (`[0,2,6,7,8]`) on the shared dev
  pool, verified this phase by direct vm-sandboxed call to `ensemble-code.js` (no prior recorded
  CLI log existed for this function, so ground truth was established fresh rather than assumed);
  (2) extended-profile completeness guard; (3) neutral-weight-is-unTuned guard; (4) linear-vs-log
  freqFn distinctness guard.
- Phase 5's `ranking_framework_v5/tests/test_select_ensemble_hy3.py` -- **re-run this phase,
  ALL PASS**, confirming `select_ensemble_hy3.py` (reused unmodified) still behaves identically.
- `src/ctd_and_feature_analysis.py`, `src/weight_grid_experiment.py`, `src/run_selection_matrix.py`,
  `src/build_global_reuse_index.py`: no separate reimplementation-fidelity test needed -- each
  calls `select_ensemble_hy2`/`select_ensemble_hy3`'s own `state_term`/`ctd_term` functions
  directly (imported, not reimplemented), so correctness is inherited from the tests above.

## Known honest gaps and limitations (disclosed, not hidden)

- All of this phase's evidence is development/model-selection data (the same 11 pools every prior
  phase has used). See `FINAL_VALIDATION_PROTOCOL.md`.
- Experiment D's weight grid used only the 2 primary functions (hy2, hy3), per the brief's scope
  boundary against developing or testing many new ranking formulas this phase.
- The Reduced-CTD alternative defined in `CTD_UNIT_LEVEL_ANALYSIS.md` was specified but not
  fault-tested this phase.
- One harmless stray file, `/tmp_hy2_validation_A.json` (a filesystem-root-level temp file created
  by an earlier validation command, from a path-prefix typo -- not inside the repo), could not be
  deleted: the deletion was blocked by a safety check that cannot distinguish a harmless root-level
  temp file from a dangerous one. Left in place; flagged for the user to remove manually if desired.

## Disk

~37GB free throughout this phase's execution. This phase's own new data footprint (selection
matrices, weight-grid results, 4 new replay JSONs, CTD/feature analysis) is a few MB, not GB --
all new data is small JSON, no new candidate pools were generated.
