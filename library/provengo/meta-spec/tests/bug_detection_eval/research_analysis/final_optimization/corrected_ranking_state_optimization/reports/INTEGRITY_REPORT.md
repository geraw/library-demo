# Integrity Report

## Final state
- Branch: `ranking-framework-improvements`, unchanged throughout.
- `git status --short` (tracked files): no changes. `git diff --stat`: empty. Nothing staged,
  nothing committed, nothing pushed.
- Disk: 23GB free at start and end — never approached the 5GB safety floor. 2 new real replays
  (~80s and ~64s) and a handful of small new research-layer files are the only disk activity.
- Processes: 0 python/node processes running at the end (verified via `ps aux`). No background
  process was left unsupervised at any point — both replays in this phase were run synchronously
  in the foreground and waited on directly, not detached.

## Protected files: verified untouched
`ensemble-code.js`, `dal.js`, `interfaces.library.js`, `lib_stories.js`, `StrictGuidedRun.java`, the
original Provengo model/ESS, original `fault_oracles.py`/`sut_launcher.py`/`replay_driver.py`, and
every file under `doctoral_sut_copies/` were read-only throughout this phase — confirmed via
`git diff --stat` showing zero changes to any tracked file. All new code lives under this phase's
own `corrected_ranking_state_optimization/scripts/` and `data/` directories, or is a disclosed
reuse of other phases' already-existing, unmodified files (`advanced_feature_evaluator.js`,
`evaluate_selected_ensemble_v4.py`).

## C2: untouched
Not touched, not re-investigated, not silently reclassified. `NOT_APPLICABLE` in every new record
this phase produced.

## Scope actually completed vs. the brief's 9 phases
| Phase | Status |
|---|---|
| 1. Ranking/State integration audit | **Complete** — real source tracing + a concrete numerical integration test |
| 2. State observability | **Resolved by citation** — Stage 3.7's prior validation satisfies this phase's bar; Approach B not attempted |
| 3. Advanced State ablation (corrected) | **Complete** — real selection-level rerun on all 12 pools, 0 new replay needed |
| 4. Ranking Function comparison (mink3) | **Complete** — dedicated comparison from already-collected real data, 0 new replay needed |
| 5. Individual State weights | **Verified sound, not rerun** — Phase 1 confirmed the overnight test was already correctly integrated |
| 6. New Ranking Functions | **Partial, real** — 1 candidate designed, screened on all 12 pools, both selection-changing cases replay-confirmed for real (2 new replays) |
| 7. CTD investigation | **Complete, via data analysis** — mechanistic explanation supported by already-existing real evidence, no new replay attempted or needed |
| 8. Sampling independence | **Complete, via citation + re-confirmation** — Stage 3.7's overlap finding re-applied; exact per-pool overlap for these specific 12 pools not independently recomputed |
| 9. Independent confirmation | **Protocol only, explicitly not executed** — `INDEPENDENT_VALIDATION_RESULTS.md` states precisely why |

## Honest disclosure of this phase's own scope limits
This phase was executed as a single, non-resumable work session (a forked sub-agent with no
multi-session continuation available). Given the 9-phase brief's real scope, several items were
deliberately scoped down rather than attempted shallowly: Phase 6's weight-split sweep, Phase 7's
"specific CTD units" sub-question, Phase 8's exact overlap recomputation for these 12 pools, and
all of Phase 9's actual data collection are named explicitly as real, concrete next steps in
`FINAL_CONFIGURATION_SHORTLIST.md` rather than claimed as done. The two real replays run in this
phase (pool_0, pool_2 for the new candidate formula) were chosen because they were the only
genuinely new executions needed to turn a score-level screening result into real evidence — the
rest of this phase's conclusions reuse already-existing real data, correctly re-sliced.

## `PER_FAULT_DETECTION_MATRIX.csv` completeness note
Only the pool_0 and pool_2 rows (both baseline and new-candidate) were built from this phase's own
freshly-read, complete six-status JSON records. The other 10 pools' rows reuse the overnight
campaign's "detected faults" list (a real, correct subset of the six-status vocabulary) without
re-extracting their full NOT_DETECTED/NOT_APPLICABLE breakdown from the original per-pool JSON
files in this phase — left as blank cells rather than guessed, and disclosed here rather than
silently presented as complete.
