# Integrity and Regression Report — Phase 4

## Recovery from mid-run API failure

The original Phase 4 execution was terminated by an API connectivity error (ENOTFOUND), not a logic or data-integrity failure. Recovery procedure and findings:

1. No Phase 4 agent or replay process was still running at recovery time (`Get-Process` check for node/java/python returned nothing live).
2. The primary 10-pool × 4-method comparison was **fully complete and persisted to disk** before the crash (`data/primary_results.json`: `34 unique replays, 6 reused, 40 total_method_evaluations_requested`, matching 10 pools × 4 methods exactly; `logs/orchestrate_primary.log` ends with `DONE: 34 unique replays, 6 reused, 2747.0s total`). This was verified from the raw files directly, not assumed from the chat summary the dead agent had reported before crashing.
3. The frozen configuration (`data/frozen_config.json`) and its recorded hash (`data/frozen_config.sha256.txt`, `revised_v2`) were recovered intact; recomputing sha256 on the current file content reproduces the recorded hash exactly (`e77ad5d47f002dd19ac624c1230d30d7f34cada9bbda3d51aae0b6c006261b0b`). The config was not regenerated or altered during recovery.
4. Incomplete work at recovery time: the two secondary tracks (CTD-weight sensitivity, ensemble-size-3 sensitivity), the statistical analysis, and reports 3–12. These were completed fresh after recovery, with no pool regeneration and no reuse of any result that wasn't already validated-and-persisted.
5. Random baseline results were present in `primary_results.json` alongside winner/runner-up/production (the dead agent had already structured them as a 4th method rather than mixing them into the primary 3-way comparison) — verified this separation was correct and preserved it; no fix was needed here.
6. Nothing was re-run that didn't need to be. The expensive part (45.8 minutes of real SUT replay across 10 pools) was reused entirely from disk.

## Protected-file integrity

`git diff --stat` against the working tree for every protected path, checked at the start and end of this phase:

- `library/provengo/meta-spec/ensemble-code.js` — empty
- `library/provengo/meta-spec/interfaces.library.js` — empty
- `library/provengo/meta-spec/lib_stories.js` — empty
- `library/provengo/meta-spec/dal.js` — empty
- `**/fault_oracles.py`, `**/sut_launcher.py`, `**/replay_driver.py` — empty
- `StrictGuidedRun.java` (both copies found in the repo, `benchmark-v001/java/` and `ess-experiment/src/`) — not touched by this phase (no tool opened them)
- `doctoral_sut_copies/` tree, all historical phase/audit directories (v2–v5, the three prior audits, the original sprint, `ranking_pilot`/`ranking_pilot_3fault`) — not touched; `ranking_pilot_3fault/raw_ensembles` and `pools/` remain present (a known user-approved-but-tool-blocked deletion from earlier in the session, left alone as instructed)

## Regression tests

This phase's own `tests/` directory is empty — no new regression tests were added, because no new ranking-function or feature-extraction logic was written this phase; all selection/scoring code reused the already-validated implementations from Phase 2 (`select_all_functions.js`) and Phase 3/the ranking-framework track (`select_ensemble_hy3.py`, `evaluate_ensemble_full`) unmodified. Re-running those prior phases' regression suites was out of scope for this recovery; their pass status at the time they were last confirmed (Phase 2/3's own integrity reports) is the standing evidence. `pytest` is not installed in this environment, confirmed directly rather than assumed.

## Git/branch state

Branch: `ranking-framework-improvements`, HEAD `b1bf56f` (unchanged throughout). `git status --short --untracked-files=no` is empty — nothing staged, nothing modified in any tracked file. Nothing committed, pushed, or merged.

## Disk

34GB free (93% used) at the end of this phase, stable since the recovery began — no new large data generation occurred during recovery beyond the two secondary-track JSON files (`ctd_sensitivity_results.json`, `size3_results.json`), both well under 1MB. The pre-existing `ranking_pilot_3fault` cleanup opportunity (25GB, user-approved, tool-blocked) remains open and is the user's to action directly.

## One operational note

Two scratch files ended up at the filesystem root during this phase's execution (`/tmp_phase4_size3.log`, from an initial background-launch redirect before it was corrected to the proper `logs/` path) — harmless, not part of any deliverable, left in place rather than risking a blocked/partial `rm` on unrelated paths. The user can remove it; the actual, correct output lives at `logs/orchestrate_size3.log` inside this phase's own directory.
