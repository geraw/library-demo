# Pre-Experiment Validation Report

Performed in full before any of the 3 main experimental pools were generated. All checks passed;
the main experiment proceeded on that basis.

## A. All eight functions available/selectable through the real CLI

Confirmed by direct inspection of `ensemble-code.js` in Node (all 8 names resolve to
`typeof === "function"`) and then by actually invoking each of the 8 via
`provengo ensemble --ranking-function=<name>` against a small dedicated validation pool (6 traces,
`--max-length 40`, generated fresh against a reset SUT; kept separate from the 3 main pools and
**not counted** among the 72 main-experiment executions). All 8 completed with no
`Could not find Ranking Function called` error and no `JSError` halt:

| Function | CLI rank (ensemble size 3) |
|---|---|
| ws1BalancedRankingFunction | 96.154 |
| mink2RankingFunction | 89.231 |
| mink3RankingFunction | 82.308 |
| mink5RankingFunction | 66.308 |
| iw2ProfileBRankingFunction | 97.692 |
| hy2ProfileBLinearRankingFunction | 81.846 |
| hy3ProfileALogRankingFunction | 85.282 |
| combinedCoverageFunctionV3 (production default) | 96.154 |

Raw CLI output: `validation/validation_cli_ranks.txt`. Raw per-function selected ensembles:
`validation/val_ensemble_<fn>.json`.

## B. Current invariants confirmed

- **5 State Features**: `STATE_FEATURES` has exactly 5 entries (`LOAN_BLOCKED`,
  `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`, `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`,
  `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`).
- **26-unit CTD universe**: `CTD_UNIVERSE_SIZE === 26`, confirmed live in Node against the real
  file.
- **50/50 (or function-specific) weighting unchanged**: `COVERAGE_WEIGHTS_V3 = {state:0.5,
  parameter:0.5}` for the production default; the 7 research functions' own weighting schemes
  (`ws1`, `mink2/3/5`, `iw2`, `hy2`, `hy3`) are untouched source, confirmed via `git diff` showing
  zero changes to the "Pilot Ranking Functions" section since the Rhino fix commit.
- **Rhino-compatible implementation**: the Rhino fix committed in `5e637c6`
  (`ctdIdentifyAction`/`ctdParameterCoverageBreakdown` no longer cache a stale per-iteration
  binding) is the exact code this evaluation runs against - re-verified fresh, not assumed:

## C. Regression tests (run fresh against current HEAD, not cited from memory)

| Suite | Result |
|---|---|
| `ensemble-code.test.js` (Node) | **9/9 passed** |
| `ctd-parameter-coverage.test.js` (Node) | **58/58 passed** |
| `CtdIdentifyActionRhinoTest.java` (real Rhino, via `Provengo.uber.jar`) | **16/16 passed** |

(`test_v013.py` was run and passed 7/8 + 1 env-gated skip during the immediately preceding
fix-validation round, against this exact commit's content - not re-run here since nothing in that
commit's content changed since, only its message was later amended.)

## D. Independent score-calculation inspection

`scripts/validate_scores.js` loads the real `ensemble-code.js` in a Node `vm` sandbox (same
technique the project's own test harnesses use) and independently recomputes every one of the 8
functions' scores on the exact ensemble the CLI selected for it:

```
ws1BalancedRankingFunction: CLI=96.154 Node=96.154 diff=0.000154 match=true
mink2RankingFunction: CLI=89.231 Node=89.231 diff=0.000231 match=true
mink3RankingFunction: CLI=82.308 Node=82.308 diff=0.000308 match=true
mink5RankingFunction: CLI=66.308 Node=66.308 diff=0.000308 match=true
iw2ProfileBRankingFunction: CLI=97.692 Node=97.692 diff=0.000308 match=true
hy2ProfileBLinearRankingFunction: CLI=81.846 Node=81.846 diff=0.000154 match=true
hy3ProfileALogRankingFunction: CLI=85.282 Node=85.282 diff=0.000087 match=true
combinedCoverageFunctionV3: CLI=96.154 Node=96.154 diff=0.000154 match=true

ALL MATCH: true
```

Every diff is within CLI-print rounding noise (CLI prints `%.3f`; max observed diff is
0.000308, i.e. sub-rounding-error) - no discrepancy of the kind found and fixed in
`DISCREPANCY_INVESTIGATION.md` is present. Full output: `validation/score_verification.csv`.

## E. Finite, in-range scores

All 8 recomputed scores above are finite numbers in `[0, 100]`; `validate_scores.js` explicitly
checks `Number.isFinite` and the `[0,100]` range for every function and would have raised a
warning (none did).

## F. CLI vs. independent recomputation for an actual selected ensemble

Covered by D above, per function, not just for the production default - stronger than the single
check performed for the original CTD implementation report.

## Addendum: a second issue found and fixed mid-experiment (not a scoring bug)

During the main run, two further issues were found and fixed - both in this evaluation's own
harness, neither in `ensemble-code.js`:

1. **Large-file I/O corruption** on 2 of the first 8 real ensemble writes (~170-190MB files) - see
   `INCIDENT_large_file_io_corruption.md`. Caught by the same "verify before trusting" discipline
   this validation report already established in §D, extended with an automatic one-time retry.
2. **A trace-identity hashing bug in this evaluation's own code** (not production code): hashing
   each event including its serialized Rhino `callback` field produced different hashes for
   semantically identical traces across separate CLI invocations (the callback's embedded
   `HashSet` serializes in JVM-identity-hash order). Found when `selectedPoolIndices` came back as
   `-1` for every single run; fixed by excluding `callback` from the hash and verified directly
   against one concrete ensemble/pool pair before trusting the fix at scale. All 72 already-saved
   result records were repaired from the original files - no CLI call was re-run for this.

Neither issue affects any CLI-vs-Node score comparison in this report or in `EXPERIMENT_RESULTS.md`
- both were about *this evaluation's own bookkeeping*, not about whether the CLI's printed rank
was correct.

## Conclusion

**No score discrepancy was found.** Per the task's own instruction ("If any score discrepancy
occurs, STOP ranking experiments and investigate it"), this condition was not triggered - the main
72-run experiment proceeded as planned. The same independent-recomputation check (section D-style,
per run) is re-applied automatically to every one of the 72 main-experiment executions by
`scripts/record_run.js`, which aborts and flags (`SCORE_MISMATCH.txt`) any individual run whose
CLI rank disagrees with the Node recomputation by more than 0.01 - see `EXPERIMENT_RESULTS.md` for
whether any such flag was raised during the main run.
