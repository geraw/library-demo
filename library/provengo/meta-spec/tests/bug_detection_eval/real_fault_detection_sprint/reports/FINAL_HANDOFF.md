# Final Handoff

All paths below are relative to
`library/provengo/meta-spec/tests/bug_detection_eval/real_fault_detection_sprint/` unless stated
otherwise.

## 1. Did we successfully reuse the doctoral infrastructure?

Yes. `fault_oracles.py`, `sut_launcher.py`, and `ranking_pilot_3fault/scripts/evaluate_candidate_3fault.py`
(the only generic detector) were imported and called, never edited. One naming correction: the
brief's `replay_driver.py` lives at `tests/mutation_pilot/replay_driver.py`, not inside
`bug_detection_eval/` — documented in `INFRASTRUCTURE_REUSE_REPORT.md`.

## 2. Were the new State Features implemented and validated?

Yes, both (`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`),
in `src/seven_feature_evaluator.js`, 15/15 unit tests passing, including the required
rejected-request regression guard. A real correctness bug was found and fixed during testing
(the second feature wasn't actually checking "different book") — see `FEATURE_VALIDATION_REPORT.md`.

## 3. Was a genuinely fresh candidate pool generated?

Yes — 10 traces, `provengo sample`, 36s, hashes recorded, generated before any ranking/coverage/
fault-detection step ran. See `FRESH_CANDIDATE_REPORT.md`.

## 4. Which ranking methods were compared?

All 8 existing (7 research + production `combinedCoverageFunctionV3`), 4 new experimental
formulas (binary/repetition-sensitive/MIN-2/interaction-aware, computed only after selection),
and a 3-seed fixed-seed random baseline. Sizes 3 and 5, identical fresh pool for every method.
`RANKING_COMPARISON_REPORT.md`.

## 5. How many real faults were actually detected?

**B1: 0/22. F1: 18/22. F6: 14/22** (natural-candidate track, generic detector). Separately, the
12-fault diagnostic track's existing evidence (cited, not re-run this sprint) stands at 12/14
testable faults VALIDATED_DETECTED (B2/B3 remain reachable-not-detected; C2 unreachable).
`REAL_FAULT_DETECTION_RESULTS.md`.

## 6. Which faults were applicable?

B1/F1/F6 on the natural-candidate track (the only 3 with a generic, trace-content-agnostic
detector). B4,B5,B6,F2-F5,C1,C3 are NOT_EVALUATED on that track (no generic detector exists yet)
and were instead confirmed only via the separate diagnostic track's existing evidence. B2, B3, C2
are excluded from both tracks (reachable-not-detected / structurally unreachable).
`FAULT_ORACLE_APPLICABILITY.md`.

## 7. Did any ranking method outperform random selection?

Yes, for 7 of the 8 methods — they detected both F1 and F6 consistently, while random never
detected F6 (0/6) and detected F1 in only 1 of 3 seeds. **The one exception: the current
production function `combinedCoverageFunctionV3` matched random's best seed exactly** (F1 only,
missed F6) — disclosed prominently, not smoothed into a blanket "ranking wins" claim.

## 8. What are the strongest scientifically defensible findings?

1. Research ranking functions beat random on this pool for F1/F6 detection; the production
   function does not share that edge here.
2. `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` was completely absent (0/10) from this independently-
   generated fresh pool — a second data point consistent with its already-known uneven
   distribution, not a new contradiction.
3. The new `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` feature had a real, disclosed
   implementation bug, now fixed and pinned by a regression test — correctness was established
   before any performance claim.
4. Binary/presence coverage ties every ranking method at the ceiling available on this pool;
   repetition-sensitive and MIN-2 formulas are the ones that actually discriminate between
   methods — consistent with, not independent proof of, the historical finding.

## 9. What should the student present to Gera?

`ADVISOR_MEETING_REPORT.md` (English) / `HEBREW_MEETING_SUMMARY.md`, built around finding #7
above (the production-function gap) as the most actionable, concrete result — it points directly
at a candidate for follow-up investigation (why does `combinedCoverageFunctionV3` miss F6 here
when every other scored function catches it, despite tying on 7-feature coverage?).

## 10. What remains incomplete

- The diagnostic (fixed-sequence) 12-fault track was **cited, not re-executed**, this sprint —
  declined by the harness's safety check as a risk to historical data; infra files confirmed
  unmodified, so no reason to expect different numbers, but this is a citation, not a fresh run.
- Generic detectors for the other 9 validated faults were not built (explicitly out of this
  sprint's 3-hour scope per the brief's own Phase H guidance) — the single highest-leverage next
  step.
- Only 1 fresh pool was generated (not 3 per cell, as the historical pilot used) — a time-budget
  reduction, disclosed in `STATISTICAL_VALIDITY_REPORT.md`, not hidden.
- `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`'s discrimination value could not be assessed on this
  pool (0/10, no variance) — would need a larger or differently-sampled pool.
- The sprint's `data/` directory is **~3.4GB** (provengo's own serialized-callback field inflates
  every trace; see `FRESH_CANDIDATE_REPORT.md`) — flagged for the student to decide whether to
  prune before committing anything, since nothing in this sprint was staged or committed.

## 11. Where are all reports and raw results

- Reports: `reports/*.md` (all 11 required reports present, this file included).
- Raw data: `data/` (fresh pool, 16 ranking ensembles, 6 random ensembles,
  `generation_start.txt`, historical backup of `paired_validation_results.json`).
- Results: `results/*.json` (feature crosscheck, coverage comparison, ranking comparison, 22
  per-ensemble fault3 results, `generic_detection_summary.json`).
- Logs: `logs/` (fresh-pool generation, ensemble generation, generic-detection run).
- Code: `src/` (seven_feature_evaluator.js, experimental_ranking_functions.js,
  coverage_comparison.js, ranking_comparison.js, run_generic_detection.py,
  run_diagnostic_fixed_sequence.py [written, not run — see §10]); `tests/` (15 unit tests,
  historical crosscheck).

## 12. Protected files and git state

- Branch: `parameter-coverage-redesign`, HEAD `b1bf56f` — unchanged throughout (confirmed by
  `git log -1` re-run at the end, same commit as at sprint start).
- Master: `44adbe9` — untouched.
- `git diff --quiet` confirms **zero modification** to the tracked protected files:
  `interfaces.library.js`, `lib_stories.js`, `dal.js`, `ensemble-code.js`, `StrictGuidedRun.java`.
  This is a real git-verified check (these files are tracked).
- `fault_oracles.py`, `sut_launcher.py`, `run_paired_validation.py`, every doctoral SUT file, and
  `paired_validation_results.json` are **untracked** (pre-existing, not part of git history), so
  `git diff` cannot independently verify them — the honest basis for "unmodified" here is that no
  Edit/Write tool call in this sprint targeted any of those paths (checkable against this
  session's own tool-call history), plus an explicit md5sum match for
  `paired_validation_results.json` against a backup taken before any risk of touching it
  (`data/paired_validation_results_HISTORICAL_BACKUP.json`).
- Nothing staged (`git diff --cached --stat` empty), nothing committed, nothing pushed, nothing
  merged, no branch switch, no reset, no clean, at any point.
- `git status --short` repo-wide shows 25 untracked top-level entries, the same set present
  before this sprint started (the pre-existing untracked research trees), with no new untracked
  entries outside `bug_detection_eval/real_fault_detection_sprint/` (already covered by the
  single pre-existing `?? .../bug_detection_eval/` entry).
