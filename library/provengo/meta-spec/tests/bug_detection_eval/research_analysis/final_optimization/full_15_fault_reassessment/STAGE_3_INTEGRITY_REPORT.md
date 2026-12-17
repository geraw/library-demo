# Stage 3 Integrity Report

## Branch / git / disk

- Branch: `ranking-framework-improvements` (confirmed via `git branch --show-current`, start and end of this Stage).
- Nothing staged or committed: `git status` shows only the pre-existing untracked
  `bug_detection_eval/` tree (unchanged in kind from Stages 1-2) plus this Stage's own new files
  inside it.
- Disk: 29GB free on `C:` at the end of this Stage (started at 29GB; never approached the 5GB
  floor; no large pool generation was performed, consistent with the brief's "do not generate
  large fresh pools" instruction).

## Protected files -- confirmed byte-identical

- `git diff --stat` against HEAD is **empty** for every tracked protected file touched by this
  Stage's reading: `library/mutants-v003/mutants.py`, `library/provengo/meta-spec/ensemble-code.js`,
  `library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py`.
- `fault_oracles.py` and `sut_launcher.py` remain untracked (`??`) in `git status`, as they were
  before this Stage (the entire `bug_detection_eval/` tree has never been added to git) -- this
  means `git diff` cannot directly confirm their byte-identity the way it can for tracked files,
  but **no Write or Edit tool call was made against either path at any point in this Stage** (only
  Read, and ad-hoc `python ... check_B4/B5/B6` invocations that import and call them, never modify
  them). The same applies to `doctoral_sut_copies/` (all 15 faulty SUTs) and
  `StrictGuidedRun.java` -- read/imported where relevant, never written.
- Historical results: no file under any `phase_1` through `phase_9` directory, or under
  `phase_6_final_state_validation/data/`, was modified. The C1 reconciliation (Task 2) and the
  regression checks (both read Phase 6/9's raw data) were implemented as NEW scripts in this
  Stage's own `scripts/` directory, writing only to this Stage's own `data/` directory.
- `ranking_framework_v4/src/evaluate_selected_ensemble.py` (the original pipeline script) is
  **unmodified** -- Stage 3 added a sibling `evaluate_selected_ensemble_v2.py` in this Stage's own
  directory that imports the original's functions rather than editing them, so every historical
  result remains reproducible by the original script exactly as before.

## What this Stage actually wrote (all new, all inside `full_15_fault_reassessment/`)

- `scripts/b456_fault_adapters.py` -- new generic adapters for B4/B5/B6.
- `scripts/evaluate_selected_ensemble_v2.py` -- new 13-fault pipeline wrapper (imports, doesn't modify, the original).
- `scripts/validate_b456_controls.py` + `data/b456_control_validation.json` -- control validation.
- `scripts/b2_three_book_chain.py` + `data/b2_three_book_chain_result.json` -- B2 investigation.
- `scripts/reconcile_c1_counting.py` + `data/c1_reconciliation_result.json` -- C1 reconciliation.
- `data/regression_check_v4_pool_1.json`, `data/regression_check_v5_pool_6.json` -- regression evidence.
- `scripts/regenerate_fault_inventory_csv.py` -- regenerates `02_FAULT_INVENTORY_15.csv` with correct `csv.writer` quoting.
- Updated: `02_FAULT_INVENTORY_15.md`/`.csv`, `06_FULL_15_FAULT_READINESS.md`, `RECOVERY_STATE.md`.
- New reports: `B4_B5_B6_INTEGRATION_REPORT.md`, `C1_COUNTING_RECONCILIATION.md`,
  `B2_ACTIVATION_INVESTIGATION.md`, `B3_INVESTIGATION_DECISION.md`, `REGRESSION_RESULTS.md`, this file.

## Live-SUT activity (disclosed, since this Stage was not purely read-only)

Multiple real `literature_v003` SUT subprocesses were started and stopped during control
validation, the B2 chain investigation, and the regression checks (healthy/faulty pairs, each a
short-lived, isolated process with its own fresh in-memory database, same pattern
`run_paired_validation.py` already established). No `netbox_gitea`/`featurefuzz` SUT was started
by this Stage's own adapters (B4/B5/B6/B2 are all `literature_v003`-family); the regression checks
DID start `netbox_gitea`/`featurefuzz` (via the unmodified original adapters, to exercise the
unrelated original faults) once the interpreter mistake below was corrected.

## One real debugging detour, fully disclosed

Several of this task's own shell verification commands initially invoked the `python3`
interpreter (a Windows Store alias lacking the `flask` dependency) instead of `python` (the
interpreter actually configured for this project), causing SUT-startup failures that looked like
infrastructure flakiness at first. Root-caused by running `library/mutants-v003/mutants.py`
directly under each interpreter name and observing `ModuleNotFoundError: No module named 'flask'`
specifically under `python3`. This was a mistake in this task's own ad-hoc verification commands,
not a defect in any adapter, launcher, or protected file -- no protected file was touched while
diagnosing or fixing it, and every reported result above was produced under the correct
interpreter.

## Scope discipline

No Ranking Function was changed. No State Feature definition was changed. No CTD logic was
changed. No new large candidate pool was generated. No Ranking or State comparison experiment was
run (Task 1-5's work is integration + validation + investigation only, exactly as the brief
specifies). This Stage stops here, awaiting user review before Stage 4, per the master brief's
explicit process.
