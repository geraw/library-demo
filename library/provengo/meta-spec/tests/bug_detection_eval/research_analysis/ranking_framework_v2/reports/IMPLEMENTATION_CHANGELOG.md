# Implementation Changelog

Branch `ranking-framework-improvements`, created from `parameter-coverage-redesign` @ `b1bf56f`
(confirmed clean — `git status --short --untracked-files=no` was empty before branching).
Master `44adbe9`, backup `parameter-coverage-redesign-backup-ece67d7` — both unchanged throughout.
All work is new files under `research_analysis/ranking_framework_v2/`; **no existing file,
research-owned or protected, was modified**, so no backups were needed (the brief's own backup
requirement is for edits to existing files; this pass only added new ones). Nothing staged,
committed, or pushed.

## Change 1 — Repeated-run ranking-stability probe

**Issue**: the prior two audits this session hypothesized that the optimizer's exact global
optimum at small ensemble sizes hides a tie-breaking effect — i.e. the same function, run twice,
might select a *different* equally-scoring ensemble — but this had never actually been measured
run-to-run; it was inferred from a single run each.

**Files added**: `scripts/run_stability_repeats.sh`, `data/stability/ens_*_rep{1,2,3}.json` (9
new ensemble files), `logs/stability_repeats.log`, `scripts/compare_stability_results.py`.

**Why this is the smallest justified next step**: `provengo ensemble --help` was checked first
— there is no `--seed` flag, so "independent seeds" cannot be requested from the CLI and
`StrictGuidedRun.java` (protected) cannot be touched to add one. The only available lever is
repeated process invocation with identical arguments against the **existing** `fresh_pool.json`
(no new pool generated, per the brief's "use existing candidate pools only" instruction).

**Validation**: ran 3 repeats × 3 functions (`combinedCoverageFunctionV3`, its mathematical twin
`ws1BalancedRankingFunction`, and the clearly-different `mink5RankingFunction`) at size 3 — 9
runs, ~20 minutes total, not the full 8-function × 2-size grid, per "validate on a small sample
first." Result in `RANKING_STABILITY_RESULTS.md`.

## Change 2 — Generic body-value fault detection for F2 and F5

**Issue**: `fault_oracles.py`'s `check_*` functions (all 14, including `check_B1`/`check_F1`/
`check_F6`) are self-contained scripted scenarios — each resets the SUT and runs its OWN
hand-written precondition sequence; none accepts an externally-generated candidate trace. The
existing generic pipeline (`evaluate_candidate_3fault.py`) only works for B1/F1/F6 because their
bug is a **status-code** mismatch, and `replay_driver.py`'s `ExpectationCheck.match` already
compares status codes for every event. F2 and F5 are documented as "Assertion type: BODY
(entity-identifier field)" — the faulty SUT returns the *expected* status code with a *wrong*
body value — which the status-only comparator cannot see, even on a trace that happens to satisfy
the precondition.

**Files added**: `src/fault_pipeline_adapter.py`, `tests/test_fault_pipeline_adapter.py`.

**What it does, concretely**: reuses `replay_driver.py` and `sut_launcher.py` completely
unmodified (both only imported). `replay_full_trace()` already captures each event's full
`actual_body` in its returned log — just never read by the existing generic pipeline — so this
module adds a second, independent comparison on data that infrastructure already produces,
without touching that infrastructure. For each candidate trace it (a) scans for the two-POST
structural precondition shape each fault's docstring describes, (b) if found, replays the full
trace once against the healthy SUT and once against the faulty SUT (fresh subprocess each,
exactly like the existing generic pipeline), (c) compares the relevant response-body field at the
precondition's second action between arms.

**A bug caught before any live replay, by checking real data instead of assuming an encoding**:
the first draft read `data.parameters.{userId,bookId}` expecting `"@{TYPE<n>}"` RTV placeholder
strings (as `replay_driver.py`'s own docstring describes for URL-path and body substitution) and
found **zero** precondition pairs in every one of 20 existing pool files — not because the
precondition never occurs, but because `data.parameters` actually carries **plain model-local
integers** (confirmed by reading real trace JSON directly: `{"bookId": 2, ...}`, never
`{"bookId": "@{BOOK2}"}`); the placeholder syntax is used only in `data.body` (the real wire
payload) and in URL paths. Fixed by reading the plain integer directly (excluding the
≥1,000,000 "VALID_NONEXISTENT" marker range, matching `ensemble-code.js`'s own
`CTD_NONEXISTENT_ID_THRESHOLD`) and deriving the `id_map` lookup key the same way
`replay_driver.py` itself does. After the fix, the precondition is found in 166–175 of 230
scanned traces, not 0. See `FAULT_PIPELINE_INTEGRATION.md` for the full account.

**A second bug caught by re-reading the oracle's own precondition, not just its action shape**:
F2's initial implementation accepted any "same user, two different-book holds" pair as applicable
— but `check_F2`'s actual documented precondition additionally requires both books to already be
on loan **to a different user** beforehand ("two OTHER users each loan a different book; u holds
both"). Without that check, F2 showed 49/230 applicable traces that were really just the weaker,
insufficient hold-hold shape. Fixed by adding `_book_loaned_by_other_before()` and applying it
only to F2 (F5's true precondition has no such extra requirement — confirmed from `check_F5`'s own
docstring, which is exactly "two different users hold the same book").

**Validation — unit tests (pure logic, no SUT)**: 12/12 pass in
`tests/test_fault_pipeline_adapter.py`, including the corrected plain-integer encoding, the
NONEXISTENT-marker exclusion, and the tightened F2 precondition (both "shape satisfied" and
"shape satisfied but loan precondition missing" cases).

**Validation — real SUT replay (small sample, not a full campaign)**:
- F5 on `real_fault_detection_sprint/data/fresh_pool.json` trace 0 (has the precondition):
  **DETECTED** — faulty arm's second hold returned the first holder's real id (908878), healthy
  arm returned the correct second holder's id, exactly matching `check_F5`'s documented bug.
  12.5s elapsed, 0 infra errors.
- F2 on `ranking_pilot_3fault/pools/track1_natural/size3_pool1.json` trace 4 (has the *full*,
  corrected precondition): **NOT_DETECTED** — faulty arm's second hold body correctly returned
  the second book's real id. 5.8s elapsed, 0 infra errors. This is a genuine negative, not a
  mechanism failure (the detector distinguishes "bug present" from "bug absent" correctly, as the
  F5 positive and this F2 negative show side by side) — plausibly because this fault's minimal
  hand-scripted trigger (`check_F2`: 3 users, 2 books, 4 calls, nothing else) is much shorter than
  a natural 75-80 event trace, and other interleaved operations between the loan and hold calls
  may perturb whatever internal state the bug depends on. Documented as an open question, not
  resolved here.

**Scope deliberately not attempted**: F3, F4, B2, B4, B5, B6, C1 (STATE-type — a *follow-up
read's* content, not the write's own response body) and C3 (BODY+STATE). Adapting these needs a
materially bigger mechanism (matching a later read event's query parameters against an earlier
write, not just comparing one response body) — explicitly deferred, not silently skipped; see
`FAULT_PIPELINE_INTEGRATION.md`.

## Change 3 — State-feature DAL re-verification (no code change)

**Issue**: the brief requires correctness claims about `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`
to be checked against actual DAL/model behavior, not re-cited from the prior sprint's own report.

**What was done**: read `library/provengo/spec/js/dal.js`'s loan lifecycle directly
(`hasLoanForUser`/`hasLoanForBook`, `createLoanEntity`/`deleteLoanEntity`) rather than re-reading
`seven_feature_evaluator.js`'s own comment. Confirmed the DAL enforces exactly one active loan per
user at a time (`hasLoanForUser` is a boolean gate; `Loan.All` holds at most one entity per user
while active) and that create/delete loan entities map 1:1 to the evaluator's `activeLoans` Map
semantics. The fix cited by the prior fork (requiring the newly-loaned book to not be one this
user has loaned before, not merely "any reloan after any return") is **CONFIRMED** consistent
with this model — no further change made, per the brief's "preserve the original five State
Features... do not modify the original DAL" and because no inconsistency was found. Full account
in `STATE_FEATURE_VALIDATION.md`.

## Explicitly not done in this pass

- No new candidate traces or pools were generated (brief section 3: "use existing candidate pools
  only").
- No expensive full experiment was launched (brief section 8).
- F2/F5 were validated on individual traces, not run across full ensembles/pools at scale — that
  is the natural next step, written up in `UPDATED_EXPERIMENT_PROTOCOL.md`, not executed here.
- STATE-type and BODY+STATE-type fault adapters (F3, F4, B2, B4, B5, B6, C1, C3) were not built.

## Final integrity check

```
git branch --show-current          -> ranking-framework-improvements
git log -1 --oneline                -> b1bf56f (unchanged)
git status --short --untracked-files=no   -> (empty: no tracked file changed)
git diff parameter-coverage-redesign -- ensemble-code.js dal.js fault_oracles.py \
    sut_launcher.py replay_driver.py                     -> (empty: byte-identical)
```
