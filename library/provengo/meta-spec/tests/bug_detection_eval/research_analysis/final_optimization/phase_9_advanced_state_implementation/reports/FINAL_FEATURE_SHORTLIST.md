# Final Feature Shortlist and Scientific Conclusion — Phase 9

## Which features are correctly implemented

All 5: `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`, `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`,
`HOLD_CREATED_WHILE_BOOK_ON_LOAN`, `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`,
`ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT`. Evidence: 30/30
unit tests passing across all required categories (`UNIT_TEST_RESULTS.md`), AND an exact match
against an independently-built Python implementation (Phase 8's scanner) on every one of the 865
traces both tools could process (`EXISTING_TRACE_VALIDATION.md`) — a materially stronger
correctness bar than either check alone.

## Which provide genuinely new information (mathematically, vs. the 2 retained features)

4 of 5 show meaningful novel-fraction (hits occurring while neither retained feature is also hit):
`HOLD_CREATED_WHILE_BOOK_ON_LOAN` (14.6%), `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` (8.5%),
`ENTITY_DELETE_..._STRICT` (8.2%), `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` (5.8%).
`USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` is the weakest on this measure (1.5% novel,
phi=0.749 against the retained `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` — see
`FEATURE_OVERLAP_ANALYSIS.md`'s flagged discussion).

## Which are redundant

**None, by the dual-criterion test this campaign uses** (high pairwise correlation AND low novelty
— `redundancy_flags: []` in `data/quality_analysis_result.json`). `USER_WITH_MULTIPLE_ACTIVE_HOLDS_
DIFFERENT_BOOKS` is flagged for *discussion*, not declared redundant, consistent with the standing
rule never to call a feature redundant from a single weak signal.

## Which deserve actual fault-detection evaluation

All 5 received it this phase (individually, jointly as `C`, and the top-2 as `D`) — this question
is now answered for the development-pool stage, not merely proposed.

## Which improve fault detection: **none, on this evidence**

Real SUT replay across all 11 development pools, all 8 configurations (A/5×B/C/D): **every single
configuration tied the baseline exactly** (0W/11T/0L vs. `A`, identical mean, identical detected-
fault identity in all 70 pool×config cells examined — `FAULT_DETECTION_COMPARISON.md`). This holds
even where selection genuinely changed (up to 7/11 pools for config `D`) — a real, confirmed
instance of changed ranking behavior with unchanged fault-detection outcome, not a null result from
a computation error.

**This is a clean negative result, reported as such.** The brief explicitly asks not to force a
positive conclusion, and not to retain the baseline reflexively either — on the development-pool
evidence gathered this phase, there is no basis to change the current 2-feature baseline.

## Which configuration should proceed to independent validation

**None is recommended for promotion to independent validation at this time.** Unlike Phase 6's
candidates (which showed real development-pool selection AND fault-detection changes, warranting
the investment of fresh independent pools), none of these 5 candidates, individually or combined,
showed ANY fault-detection difference on 11 real development pools — there is no positive signal
here for independent validation to confirm or refute. Spending the fresh-pool budget Phase 6's
protocol calls for would not be evidence-justified at this point.

## Final recommendation: **retain the existing 2-feature configuration** (`BOOK_WITH_MULTIPLE_
ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`)

No code change is needed. This is Outcome "retain existing configuration because the evidence does
not support a change" (closest to the brief's option E, "retain... because the evidence remains
inconclusive" — though here the evidence is not inconclusive so much as a clean null; there was no
scenario in which any candidate detected something the baseline missed).

## What would change this conclusion

- A larger or differently-composed pool set might expose a difference this phase's 11 development
  pools happen not to show (these are the same 11 pools used by every phase since Phase 2 — a
  pool-set-specific blind spot cannot be ruled out without fresh pools).
- `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` (Phase 7/8's 6th candidate, never reachable in any of
  955 existing traces) was explicitly out of this phase's scope and remains untested; targeted
  generation (lowering the sampler's deletion-event weight, per Phase 8's own diagnosis) is still a
  live, unexplored option for a future phase.
- The 2 survival/aliasing siblings and `USER_RELOANS_SAME_BOOK_AFTER_RETURN` (Phase 7's remaining
  prioritized candidates, deferred by Phase 8 for reasons unrelated to this result) were also out of
  this phase's scope.

## Limitations

- No fresh independent pools were generated or used this phase (by design — the brief's structure
  puts independent validation after a development-stage decision to promote a candidate, which did
  not occur here).
- Only 7 of 21 (pool, ensemble) pairs required new replay; the other 14 were reused from the
  master cache under the standing exact selection-identity dedup rule. This is efficient and
  correct, but means this phase generated comparatively little *new* raw replay evidence beyond
  confirming selections and chasing the handful of actual changes.
- The `D` config's selection was chosen by a development-only proxy (selection-change count) before
  seeing outcomes, exactly as instructed — but this phase's own result shows that proxy did not, in
  fact, predict a fault-detection difference here, a useful calibration point for how much weight
  to give that proxy in future phases.
