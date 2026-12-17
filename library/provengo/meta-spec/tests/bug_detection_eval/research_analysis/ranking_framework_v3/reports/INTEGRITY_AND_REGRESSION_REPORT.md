# Integrity and Regression Report — Phase 3

## Git state

```
branch: ranking-framework-improvements   (unchanged since Phase 2 created it)
HEAD:   b1bf56f                          (unchanged — "fix: adapt StrictGuidedRun to single-event-actions model")
master: 44adbe9380a2ca97f8a23eabbc450e506f8e0a9b             (unchanged)
backup: parameter-coverage-redesign-backup-ece67d7 = ece67d799c9f9548669b1c8b0df36418b60977a5  (unchanged)

git status --short --untracked-files=no   -> (empty: no tracked file changed)
git diff --cached                          -> (empty: nothing staged)
```

Nothing staged, committed, or pushed at any point this phase.

## Protected-file integrity (byte-identical `git diff`, zero lines each)

- `library/provengo/meta-spec/ensemble-code.js`
- `library/provengo/spec/js/dal.js`
- `library/provengo/spec/js/lib_stories.js`
- `library/provengo/spec/js/interfaces.library.js`
- `library/provengo/meta-spec/tests/bug_detection_eval/fault_oracles.py`
- `library/provengo/meta-spec/tests/bug_detection_eval/sut_launcher.py`
- `library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py`
- `library/benchmark-v001/java/StrictGuidedRun.java`
- `library/ess-experiment/src/StrictGuidedRun.java`

The original 5 State Features, the original 26-unit CTD universe, all 7 research ranking
functions, and the production ranking function (all defined in `ensemble-code.js`) are therefore
confirmed unchanged. Doctoral SUT implementations under `doctoral_sut_copies/` were only imported
(`sut_launcher.py`'s own starters), never opened for writing, by any script this phase.

## Historical data integrity

No file under `real_fault_detection_sprint/`, `ranking_audit/`, `next_research_audit/`, or
`ranking_framework_v2/` was modified — only read. All new files from this phase live exclusively
under `research_analysis/ranking_framework_v3/`.

## Unit test results (all pure-logic, no SUT; run at the end of this phase to confirm no
regression from earlier work)

| Suite | Result |
|---|---|
| `ranking_framework_v2/tests/test_fault_pipeline_adapter.py` (Phase 2's F2/F5 logic — regression check) | 12/12 pass |
| `ranking_framework_v3/tests/test_trace_observer.py` | 7/7 pass |
| `ranking_framework_v3/tests/test_state_fault_adapters.py` | 12/12 pass |
| `ranking_framework_v3/tests/test_tie_breaking.py` | 11/11 pass |
| **Total** | **42/42 pass, 0 failures** |

No test was skipped, weakened, or deleted to make it pass. No failing test from this phase exists
undocumented — every failure encountered during development (3 in `test_state_fault_adapters.py`
on first run, caused by the `endswith()` path-matching bug described in
`WRITE_READ_OBSERVATION_IMPLEMENTATION.md`; 2 in `test_tie_breaking.py`, caused by the "id" field
being skipped in an early draft of `trace_entity_touch_set`) was fixed before being reported here,
and the fix is described in `IMPLEMENTATION_CHANGELOG.md` rather than silently dropped.

## Real-SUT validation summary (infra-error accounting)

Across all real-SUT replay runs this phase (positive controls + natural-trace adapter validation
+ the tie-breaking fault-detection experiment): **0 infra errors** in every run that completed,
and **1 transient infra failure** (a `TimeoutError` starting a `featurefuzz` SUT under heavy
concurrent CPU load from the simultaneously-running 70-run stability batch), which the
tie-breaking experiment script now catches and records as an explicit per-family infra note
rather than crashing or silently miscounting it as NOT_DETECTED — see
`TIE_BREAKING_FAULT_DETECTION_RESULTS.md`.

## Environment note (not a code defect)

Several early validation attempts failed with `ModuleNotFoundError: No module named 'flask'`
because this shell's `python3` resolves to the Windows Store Python 3.10 build (no Flask
installed), not the project's working Python 3.14 install. All validation in this phase's reports
used the 3.14 interpreter explicitly once this was diagnosed (see `ORACLE_VALIDATION_RESULTS.md`).
This is a shell-PATH artifact of this session, not a project configuration problem.
