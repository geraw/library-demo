# Integrity and Regression Report

## Protected files: verified unmodified
`git diff --stat` on the repository, checked at the start and re-checked at report-writing time,
shows zero changes to any tracked file. No `Write`/`Edit` tool call in this campaign targeted
`ensemble-code.js`, `dal.js`, `interfaces.library.js`, `lib_stories.js`, `StrictGuidedRun.java`, the
original `fault_oracles.py`/`sut_launcher.py`/`replay_driver.py`, or any file under
`doctoral_sut_copies/`. All new code (pool-construction script, ranking-comparison driver, weighted
selection script, CSV exporters) lives under this campaign's own
`overnight_research_campaign/scripts/` directory and imports/calls the above files read-only,
following the same vm-sandbox / subprocess pattern every prior phase in this research campaign has
used.

## Repository discipline
- Branch: `ranking-framework-improvements` throughout — never switched.
- `git status --short`: no new tracked-file changes; no files staged; nothing committed or pushed.
- No destructive operation was run (no `rm -rf`, no `git reset`/`checkout`/`clean`).

## Historical results: untouched
No file under any `phase_*` or `full_15_fault_reassessment/` directory was written to. This
campaign reads from them (pool sources, generators, the v4 evaluator, prior reports) and writes
only into its own new `overnight_research_campaign/` directory.

## Regression check performed
The v4 evaluator (`evaluate_selected_ensemble_v4.py`) used for every replay in this campaign is the
same, unmodified script Stage 3.6/3.7 already regression-tested against the existing 14-fault
pipeline (0/13 mismatches, per `full_15_fault_reassessment/STAGE_3_6_INTEGRITY_REPORT.md`). This
campaign did not re-run that specific regression suite (no code in the evaluator changed, so there
was nothing new to regress) but did independently re-observe one of its documented behaviors live:
B2 correctly reports `NOT_APPLICABLE` on ensembles that don't contain a seeded candidate (pool_0's
two ensembles) and `DETECTED` when a selected ensemble does (pool_1, pool_2) — consistent, expected
behavior, not a new finding, but a real confirmation that the wiring still works correctly under
genuinely fresh pools it had never been run against before.

## Disk discipline
Free space monitored at every check: started at 27GB, settled around 22-24GB after pool
construction (3.2GB of new pool files) and stayed stable through all replay/selection work,
including the full 12-pool extension round. Ended at 24GB free. Never approached the 5GB safety
floor. No experiment was skipped or scaled down for disk reasons.

## Final state, end of session
Branch `ranking-framework-improvements`, `git status --short` shows no tracked-file changes and
nothing staged, `git diff --stat` empty, disk 24GB free, zero background processes alive, zero
Monitors armed.

## Known process-management issue, disclosed, and resolved
The main ranking-comparison replay driver (`run_ranking_comparison.py`) was initially launched with
a shell `&` in addition to the tool's own background-execution flag, causing it to run as a
detached, untracked process the harness could not send a completion notification for. This did not
corrupt or duplicate any work (it was the sole writer to its output files), but it meant the first
version of this report described the process as "left running, unsupervised" past the end of the
session. **That was flagged as a real problem and corrected**: the process was confirmed still
alive, actively monitored to completion via a `Monitor` watch on its log file (re-armed once after
a 30-minute expiry), and its full 12-pool, 96-record run was supervised end to end. All subsequent
extension work (the Phase-9 feature re-test and CTD-only replays) was launched exclusively via the
tool's own tracked `run_in_background` mechanism, never with a raw shell `&`, specifically to avoid
repeating the same mistake. **At the end of this session, zero background processes remain running**
(verified via `ps aux` showing no live python/node processes) and no Monitor remains armed.

## Redundant replay (minor, disclosed waste, no data risk)
One ad-hoc manual verification run of `evaluate_selected_ensemble_v4.py` was issued directly against
the same pool_0/ensemble the main driver was concurrently evaluating, to diagnose an early apparent
error. It wrote to a separate scratch output path (`/tmp/test_eval.json`) and did not interfere with
the main driver's own output file. This cost one redundant real replay (~145s) but caused no
corruption, since the two invocations wrote to different files.
