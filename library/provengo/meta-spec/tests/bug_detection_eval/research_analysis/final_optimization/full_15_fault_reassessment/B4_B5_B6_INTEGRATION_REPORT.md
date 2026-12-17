# B4/B5/B6 Generic Pipeline Integration (Stage 3, Task 1)

## What was built

`scripts/b456_fault_adapters.py` -- three new FINDER/DETECTOR pairs, in the exact architecture
`state_fault_adapters.py` already established for F3/F4/C1/C3/B2: a `TraceObserver`-based FINDER
locates the fault's precondition shape (entity bindings generalized, not hardcoded) in any given
trace's REST events, a DETECTOR replays the trace against both a healthy and a faulty live SUT via
`state_fault_adapters._replay_with_log` (itself unmodified, reusing `replay_driver.py`/
`sut_launcher.py` verbatim) and compares one specific later read -- mirroring, field for field, the
assertion each fault's own `fault_oracles.py::check_B4`/`check_B5`/`check_B6` function already
uses. No new fault-detection LOGIC was invented; this is a port of already-validated reasoning into
the generic shape, exactly as Stage 2 recommended.

`scripts/evaluate_selected_ensemble_v2.py` wires the three new adapters into a NEW
`FULL_FAULT_INVENTORY` (the original 10 + B4/B5/B6 = 13), built by IMPORTING the original
`ranking_framework_v4/src/evaluate_selected_ensemble.py` unmodified and adding one more adapter
call. **The original file and its `FROZEN_FAULT_INVENTORY` are untouched** -- every historical
result remains reproducible by the original script exactly as before.

## Positive / negative / applicability control validation

`scripts/validate_b456_controls.py` builds a synthetic REST-event trace for each fault, matching
`check_B4`/`check_B5`/`check_B6`'s own scripted sequence exactly (format confirmed by direct
inspection of a real pool file, `candidate_generation_design/smoke_pools/track2_smoke_raw.json`:
POST bodies carry `"@{TYPE<n>}"` placeholders for FK references, `parameters` mirrors the same
fields as plain model-local integers, GET/DELETE urls embed placeholders for existing entities).

| Fault | Finder found its own scripted shape | Detector confirmed real divergence (healthy correct, faulty wrong) | Negative control (trivial trace -> 0 candidates) |
|---|---|---|---|
| B4 | Yes (1 candidate) | **Yes** | Yes |
| B5 | Yes (1 candidate) | **Yes** | Yes |
| B6 | Yes (1 candidate) | **Yes** | Yes |

Raw output: `data/b456_control_validation.json`. This is a genuine positive+negative control pair
for all three faults, run against the real, live, unmodified `literature_v003` SUT (both
`"baseline"` and the fault's own mode), not a mocked or simulated check.

## Regression safety (existing 10 faults unaffected)

Ran `evaluate_ensemble_full_v2` (13-fault) against two already-replayed, real ensembles from Phase
9's cache and diffed the first 10 fault statuses against the corresponding already-recorded Phase 9
result:

| Pool | Ensemble indices | Mismatches vs. Phase 9's original 10-fault result |
|---|---|---|
| `v4_pool_1` | `[0,1,5,7,8]` | **0** (byte-identical: `B1,F1,F6,F2,F5,F3,F4,C1,C3,B2` all matched exactly) |
| `v5_pool_6` | `[0,3,4,7,8]` | **0** (including the non-trivial `F3: REPLAY_ERROR` and `B2: NOT_DETECTED` statuses, both reproduced exactly) |

Full data: `data/regression_check_v4_pool_1.json`, `data/regression_check_v5_pool_6.json`. The new
`FULL_FAULT_INVENTORY` is strictly additive -- adding B4/B5/B6 changes nothing about how the
original 10 faults are evaluated.

On both test ensembles, B4/B5/B6 themselves came back `NOT_APPLICABLE` -- their precondition
shapes (correctly) did not occur in these particular small, pre-existing ensembles. This is
expected: these are narrow, multi-step structural shapes (8-12 chained operations each), not
common incidental occurrences. Whether they occur with meaningful frequency across a full
development pool set is an open question for a future phase's fault-detection experiment (out of
Stage 3's scope, which is integration + validation, not a new ranking/state comparison).

## A note on debugging this task itself

The first attempts at both the live-SUT sanity check and the regression check failed uniformly with
`ModuleNotFoundError: No module named 'flask'` / SUT-startup timeouts, traced to accidentally
invoking the `python3` interpreter (a Windows Store alias lacking `flask`) instead of `python`
(the interpreter with `flask` installed) for a few ad-hoc shell commands in this task. Confirmed by
running the literal, unmodified `library/mutants-v003/mutants.py` directly under each interpreter.
This was a shell-invocation mistake in this task's own verification commands, not a defect in any
adapter, launcher, or protected file -- re-running with the correct interpreter produced the clean
results above.
