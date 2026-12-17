# Stage 3 Regression Results

## Scope

Confirms Stage 3's changes (new `b456_fault_adapters.py`, new `evaluate_selected_ensemble_v2.py`)
do not alter how the 10 originally-wired faults are evaluated, and separately confirms the new
B4/B5/B6 adapters are themselves correct via dedicated controls (detailed in
`B4_B5_B6_INTEGRATION_REPORT.md`).

## Original-fault regression: 0 mismatches across 2 real, independently-sourced ensembles

| Pool | Indices | Faults compared | Mismatches |
|---|---|---|---|
| `ranking_framework_v4/data/pools_v4/pool_1.json` | `[0,1,5,7,8]` | B1,F1,F6,F2,F5,F3,F4,C1,C3,B2 (all 10) | 0 |
| `ranking_framework_v5/data/pools_v5/pool_6.json` | `[0,3,4,7,8]` | B1,F1,F6,F2,F5,F3,F4,C1,C3,B2 (all 10) | 0 |

Both comparisons reproduced every status exactly, including non-trivial ones (`F3: REPLAY_ERROR`,
`B2: NOT_DETECTED` on the second pool) -- not just the common `NOT_APPLICABLE`/`NOT_DETECTED`
cases. Raw JSON: `data/regression_check_v4_pool_1.json`, `data/regression_check_v5_pool_6.json`.

## New-fault correctness: 3/3 positive controls pass, 3/3 negative controls pass

See `B4_B5_B6_INTEGRATION_REPORT.md` for the full table; raw data in
`data/b456_control_validation.json`.

## An infrastructure false alarm, diagnosed and resolved within this task

The first two regression attempts failed uniformly (`ModuleNotFoundError: No module named 'flask'`
surfacing as SUT-startup timeouts) -- traced to this task's own shell commands accidentally
invoking `python3` (a Windows Store alias without `flask` installed) instead of `python`
(the interpreter actually configured with the project's dependencies). Confirmed root cause by
running the unmodified `library/mutants-v003/mutants.py` directly under each interpreter name.
This was never a code defect in the new adapters, the original pipeline, or any protected file --
re-running with the correct interpreter produced the clean 0-mismatch results above on the first
try. Documented here, and in the integrity report, for anyone else who hits the same two-interpreter
trap in this environment.
