# Infrastructure Reuse Report

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` at sprint start (verified again at the end
of this report — unchanged throughout). Master `44adbe9`, unchanged. Nothing staged, committed,
merged, pushed, reset, or cleaned at any point in this sprint.

## What was reused, verbatim, imported/called but never edited

| Component | Owner | How it was reused |
|---|---|---|
| `fault_oracles.py` (`ORACLES` dict, `check_<ID>` functions, `Client`, `FaultCheckResult`) | Yehoshua's doctoral fault-detection track (built on top of the doctoral SUTs) | Imported directly by `run_diagnostic_fixed_sequence.py` (diagnostic track) and indirectly via `evaluate_candidate_3fault.py` |
| `sut_launcher.py` (`start_literature_v003`, `start_netbox_gitea`, `start_featurefuzz`) | Same track | Imported by the generic detector and the diagnostic script; starts every real SUT subprocess used in this sprint |
| `run_paired_validation.py` | Same track | The paired healthy/faulty validation loop this sprint's diagnostic track is built around (see below — reused by reference, not re-executed, for a data-safety reason explained there) |
| `ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py` (`evaluate_candidate`) | This project's own prior ranking pilot, built on the doctoral infrastructure | Imported directly, **unmodified**, by `src/run_generic_detection.py` — this is the ONLY generic, precondition-agnostic fault detector that exists in this repo, and it is exactly what this sprint uses to evaluate the fresh candidates against B1/F1/F6 |
| `library/mutants-v003/mutants.py`, `original.py` (B1–B6, real literature mutants) | Pre-existing, predates the doctoral track | Launched as real subprocesses by `sut_launcher.start_literature_v003`, never touched |
| `doctoral_sut_copies/library_sut_netbox_gitea.py`, `library_sut_featurefuzz.py` | Yehoshua's doctoral SUTs (hash-verified read-only copies, see `doctoral_sut_copies/PROVENANCE.md`) | Launched as real subprocesses, never touched |
| `library/provengo` CLI (`provengo sample`, `provengo ensemble`) | Gera's production Provengo tooling | Invoked as an external process exactly as documented in `CANDIDATE_GENERATION_DESIGN.md` — `provengo sample --overwrite --size 10 --max-length 80 -o <pool> .` then `provengo ensemble --ranking-function=<fn> --size=<3|5> -s <pool> -o <out> .` |
| `ensemble-code.js`'s 7 research ranking functions + `combinedCoverageFunctionV3` (production) | Gera's model / this project's ranking-function screening pilot | Selected via `--ranking-function=` flag only — the file itself was read for names, never opened for writing |
| `ranking_pilot/scripts/random_candidates.py` | This project's prior pilot | Imported/re-run unmodified to build the fixed-seed random baseline |
| `research_analysis/state_feature_discovery/scripts/simulate_state_features.js` and `STATE_FEATURE_CATALOG.md` | This project's prior feature-discovery task | Read for the exact field-by-field definitions of P5 (`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`) and P8 (`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`), and for its already-fixed "rejected request counted as success" bug pattern — **not required() or executed**, since this sprint's `src/seven_feature_evaluator.js` is a fresh implementation (see `FEATURE_VALIDATION_REPORT.md` for why, and for a real correctness gap found in the process) |

## One naming correction from the sprint brief

The brief names `replay_driver.py` as doctoral infrastructure to reuse. That file exists, but
**not** inside `bug_detection_eval/` — it is a separate, pre-existing research artifact at
`library/provengo/meta-spec/tests/mutation_pilot/replay_driver.py` ("Phase 9B — Minimal isolated
mutation-testing replay driver"), explicitly documented as a research-only artifact never wired
into the production `provengo sample`/`ensemble` pipeline. It is imported by
`fault_oracles.py` (`Client` reuses its `http_request`) and by `evaluate_candidate_3fault.py`
(`replay_full_trace`, `reset_sut`) — i.e. it IS part of the real replay path, just at a different
path than the brief assumed. Flagged here per the instruction to disclose rather than silently
substitute.

## What was explicitly NOT touched (verified)

`interfaces.library.js`, `lib_stories.js`, `dal.js`, the original 5 `STATE_FEATURES`, the CTD
26-unit universe, all 7 research ranking functions, `combinedCoverageFunctionV3`,
`StrictGuidedRun.java`, every doctoral SUT source file, `paired_validation_results.json` (see
below), and every other pre-existing file under `bug_detection_eval/`. All new sprint code lives
under `bug_detection_eval/real_fault_detection_sprint/`.

## One deliberate scope decision: the diagnostic track was NOT re-executed

The brief's Phase F "Specific sequence support" track calls for re-confirming the 12
already-`VALIDATED_DETECTED` faults using their existing fixed trigger sequences. The natural way
to do this is to call `run_paired_validation.py`'s own `main()` — but that function writes its
result to a **fixed path outside this sprint's directory**
(`bug_detection_eval/paired_validation_results.json`), which is pre-existing historical data this
sprint must never overwrite. A backup was taken
(`data/paired_validation_results_HISTORICAL_BACKUP.json`, confirmed byte-identical via `md5sum`
to the live file) as a precaution, but the actual re-run was not attempted: the harness's own
safety classifier declined the action as a potentially destructive write to a file outside this
sprint's scope, which is the correct call here, and this sprint does not route around it. Since
`fault_oracles.py`/`sut_launcher.py`/`run_paired_validation.py` were not modified in this sprint
(confirmed: never opened for writing), there is no reason to expect their deterministic,
fixed-sequence results would differ from the existing `paired_validation_results.json` — so the
diagnostic track in `REAL_FAULT_DETECTION_RESULTS.md` cites that existing, already-real,
already-executed evidence directly, labeled as "not re-executed this sprint," rather than
fabricating a fresh run or silently treating a skipped step as done. This is disclosed, not
hidden, per the brief's own honesty rules.

## End-of-sprint verification

- Branch: `parameter-coverage-redesign` (unchanged).
- `git status` shows only new/untracked files under `real_fault_detection_sprint/` plus the
  pre-existing untracked entries that were present before this sprint started (see
  `FINAL_HANDOFF.md` for the literal `git status` output captured at the end).
- `paired_validation_results.json` never opened for writing this sprint; backup hash matches.
