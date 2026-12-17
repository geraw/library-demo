# Integrity and Regression Report — Phase 9

## Branch and protected files

- Branch: `ranking-framework-improvements` throughout (verified via `git branch --show-current`
  at the start of this phase).
- `git status --short --porcelain | grep -v "^??"` returned empty at both the start and end of
  this phase — no tracked file was modified, nothing staged.
- Protected files checked by diff: production `ensemble-code.js`,
  `real_fault_detection_sprint/src/seven_feature_evaluator.js` (the existing new-candidate
  evaluator from an earlier phase), and the Phase 7/8 report/script directories — all empty diffs,
  confirmed unmodified.
- The Provengo model, DAL, ESS, `StrictGuidedRun.java`, doctoral SUT copies, fault oracles, and all
  historical phase results (Phase 1 through 8 reports/data) were read-only inputs throughout; none
  was written to. All new code and data for this phase lives entirely under
  `research_analysis/final_optimization/phase_9_advanced_state_implementation/`.
- Nothing was staged, committed, or pushed.

## Two real issues encountered and how they were resolved

### 1. Node.js string-length limit on 6 oversized pilot files (disclosed, not hidden)

`validate_against_phase8.js`'s first run reported `files_js_could_not_read` for 6 files under
`ranking_pilot_3fault/pools/track2_fault_relevant_raw/` (~520-525MB each), each exceeding V8's
maximum string length for `fs.readFileSync(..., "utf8")`. This is a genuine Node-vs-Python tooling
difference (Python, used by Phase 8's scanner, has no equivalent limit), not a logic bug. Resolved
by cross-checking against Phase 8's own `per_trace_matrix.json` restricted to the identical
156-file/865-trace set Node could read, rather than silently reporting a totals mismatch or
discarding the comparison — see `EXISTING_TRACE_VALIDATION.md`. All 6 excluded features/variants
matched exactly on the testable corpus; no discrepancy needed further investigation.

### 2. Python path-resolution bug in the replay launcher (self-inflicted, caught before any
incorrect result was produced)

`src/run_replays_p9.py`'s first version computed `EVAL_DIR = HERE.parents[2]`, copying a stale
comment from Phase 6's `run_mandatory_replays.py` without re-deriving the correct parent-directory
depth for this phase's own file location (`phase_9_advanced_state_implementation/src/`, one level
deeper under `final_optimization` than intended). This produced a `ModuleNotFoundError` immediately
on import (loud, not silent) rather than resolving to a wrong-but-existing path, so it was caught
before any replay ran. Fixed to `HERE.parents[3]`, verified against the real directory tree before
re-running. No protected file or prior-phase data was touched in the process.

## Cache-key format mismatch (also self-inflicted, caught before producing a wrong plan)

`scripts/plan_replays.js`'s first version built cache lookup keys with JS `JSON.stringify`
(`[0,1,2]`, no spaces), while Phase 6's `master_replay_cache.json` was built by a Python script
using `json.dumps` (`[0, 1, 2]`, comma-space separated) — causing a false "0 cache hits" result
that would have wastefully re-replayed 14 already-known ensembles. Caught by inspecting the actual
cache file structure (`{provenance, cache: {...}}`, also nested one level deeper than first
assumed) before accepting the "0 hits" result at face value, per this campaign's standing rule to
verify against raw data rather than trust an unexamined intermediate result. Fixed; final plan
correctly identified 14/21 distinct (pool, ensemble) pairs as already cached from Phase 2/4/5/6,
needing only 7 genuinely new replays.

## Real replay execution (section 7)

7 genuinely new (pool, ensemble) replays were executed via `src/run_replays_p9.py`, reusing Phase
4's `evaluate_ensemble_full` unmodified. One additional path bug was found and fixed here too:
`EVAL_DIR = HERE.parents[2]` (copied, uncorrected, from the Python launcher bug fix above) resolved
one directory level too shallow for the pool-path lookups specifically; corrected to
`HERE.parents[3]` and verified by `Path.exists()` checks before any replay ran, so this also never
produced a silently-wrong result. All 7 replays completed; `data/comparison_result.json` reports
`missing_count: 0` (no fault-id/config/pool combination went unevaluated or unaccounted for).

`C1` was re-verified fresh across all 70 (pool × config) cells produced this phase — 100%
`NOT_APPLICABLE`, confirming (not merely assuming) the exclusion convention Phase 4/6 established.

## Disk space

28GB free at the start of this phase; monitored throughout; ended at 28GB free (no new trace
generation ran; only 7 small replay calls against existing pools, each producing a <1KB result
file). No approach to the 5GB stop threshold.

## Final verification before closing this phase

- `git branch --show-current`: `ranking-framework-improvements` (unchanged).
- `git status --short --porcelain | grep -v "^??"`: empty (unchanged).
- Unit tests re-run after all experiments: 30/30 passing (unchanged from the implementation step —
  confirms the evaluator module was not altered mid-phase).
- All 11 required deliverables present in `reports/`.
