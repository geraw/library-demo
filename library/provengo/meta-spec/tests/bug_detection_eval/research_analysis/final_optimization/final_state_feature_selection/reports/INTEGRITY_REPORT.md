# Integrity Report (Section 14)

## Protected files: verified unmodified
`git diff --stat` on the repository, checked at the start and re-checked at report-writing time,
shows zero changes to any tracked file. No `Write`/`Edit` call in this campaign targeted
`ensemble-code.js`, `dal.js`, `interfaces.library.js`, `lib_stories.js`, `StrictGuidedRun.java`, the
original ESS, any file under `doctoral_sut_copies/`, or the original `fault_oracles.py`/
`sut_launcher.py`/`replay_driver.py`. All new code lives under this campaign's own
`final_state_feature_selection/scripts/` directory and calls the above files read-only (vm-sandbox
for JS, direct import for the already-established Python adapters), the same pattern every prior
phase in this research campaign has used.

## Repository discipline
- Branch: `ranking-framework-improvements` throughout — never switched.
- `git status --short`: only pre-existing untracked research directories (25, unchanged in count
  from session start); nothing staged, nothing committed, nothing pushed.
- No destructive operation was run.

## Historical results: untouched
No file under any `phase_*`, `full_15_fault_reassessment/`, `overnight_research_campaign/`, or
`corrected_ranking_state_optimization/` directory was written to. This campaign reads from all of
them (pools, evaluators, prior reports, the already-validated `complementaryStateCtdRankingFunction`
pattern) and writes only into its own new `final_state_feature_selection/` directory.

## C2: untouched, as instructed
No file related to C2 was read, modified, or referenced for any new experimental purpose in this
campaign. It remains excluded from the evaluable 15-fault inventory, reported as `NOT_APPLICABLE`
in every replay result produced this campaign (verified directly in each of the 10 new replay JSON
files under `data/replay_results/`), pending the user's still-open discussion with their advisor/
collaborator.

## Disk discipline
Free space monitored throughout: 20GB free at campaign start (C: drive, 96% used), stable at 20GB
throughout all compute-only screening and all 10 real replays. Never approached the 5GB safety
floor; no experiment was skipped or scaled down for disk reasons.

## Process-management issue: found, disclosed, and corrected

**A real mistake was made and then fixed, matching exactly the class of error the overnight
campaign had already flagged as a lesson for this research line.** The first batch of 5
full-12-baseline replays was launched with a shell subshell wrapped in BOTH a trailing `&` AND the
Bash tool's own `run_in_background: true` flag simultaneously — the duplicate backgrounding meant
the process ran detached from the tool's own tracking (the tool reported "exited with code 0"
immediately after only printing the launched PID, while the actual Python replay process kept
running independently). This was caught immediately by checking `ps aux` for live processes rather
than trusting the tool's own "completed" status, and the already-running process was NOT killed or
duplicated — it was actively monitored to completion via a `Monitor` watch on its expected output
files, and all 5 of its replays completed and were verified present and well-formed. The second
batch of 4 remaining replays (run sequentially in the same turn, not backgrounded at all) and the
very first replay (run fully synchronously) were launched correctly from the start. **No replay was
duplicated, no data was lost, and the detached process's real output was fully incorporated** — but
the mistake itself is disclosed here rather than hidden, exactly as the prior campaign's own
integrity report modeled.

## Final state, end of campaign
Branch `ranking-framework-improvements`, `git status --short` shows no tracked-file changes and
nothing staged, `git diff --stat` empty, disk ~20GB free, zero background processes or monitors
remain armed (verified via `ps aux` immediately before this report was finalized).
