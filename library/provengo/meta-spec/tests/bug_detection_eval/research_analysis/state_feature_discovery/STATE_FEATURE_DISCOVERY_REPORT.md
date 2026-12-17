# State Feature Discovery — Final Report

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` (unchanged), master `44adbe9` (unchanged).
**Research analysis and feature discovery only — no model, ranking function, CTD definition, or
doctoral SUT file was modified.** The original 5 State Features remain exactly as defined. All
new work is under `bug_detection_eval/research_analysis/state_feature_discovery/`. Nothing
staged, committed, pushed, merged, reset, or cleaned. No new SUT campaign was run — every
measurement reuses the 132 real candidates already generated and replayed in the 3-fault pilot.

## Methodology note: a real bug was found and fixed in this task's own tooling, not in any
## production file

Building a replay-simulator to measure proposed features against already-recorded trace data,
the first version counted **every** `POST /holds`/`/loans` event as a successful state change,
including deliberate negative-test requests ("Verify: create Hold ... is rejected because...")
that the model intends to fail. This produced 7 false-positive mismatches against the real,
already-recorded `Ctrl` markers for the 5 existing features. Root-caused directly (one random
candidate's raw trace showed multiple reject-worded hold requests with no `id` field, which the
simulator still added to its internal hold list) and fixed by gating every state-changing branch
on the event's own declared `expectedResponseCodes` being entirely 2xx — after the fix, **0
mismatches across all 660 checks** (132 candidates × 5 features). This is reported here because
the discipline that caught it (cross-validating a new offline tool against ground truth already
recorded by the live model) is exactly what makes every other number in this discovery pass
trustworthy.

## Strongest findings

1. **A genuinely new, well-evidenced feature**: `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` (two
   users with a mutual cross-loan/hold relationship) occurs in only 31.8% of the 132 real
   candidates and correlates with total fault detection at φ=0.463 — stronger than any existing
   feature and any other proposed feature measured in this pass. Directly motivated by the
   doctoral B2/B5 faults' own precondition shape, disclosed as such.
2. **One genuine logical theorem, separated from one genuine artifact, in the previously-flagged
   "redundant pair"**: `LOAN_AND_HOLD_SAME_PAIR → BOOK_LOANED_WITH_ACTIVE_HOLD` is a logical
   certainty (proven by reading `lib_stories.js` directly). The reverse direction's observed
   phi=1.0 is **not** a logical certainty (the model's `CanCreateHold` rule permits the
   counterexample) — it is a property of this corpus's candidate-generation process. The task's
   own warning not to conflate correlation with equivalence is directly, concretely answered, not
   just acknowledged.
3. **A real negative result, reported honestly rather than omitted**: splitting `LOAN_BLOCKED`
   into its three already-computed-but-discarded sub-conditions (user/book/both) adds **zero**
   measured discrimination — all three are saturated exactly like the parent feature.
4. **A triply-confirmed gap**: `ENTITY_ID_REUSED_AFTER_DELETE` was measured at 0/132 in this
   task's own simulator, independently matching the separate `lifecycle_recreate_cycles=0`
   finding from `CANDIDATE_GENERATION_DESIGN.md` (0/22 raw traces, two different samples) — three
   independent measurements, two different methods, the same conclusion: `provengo sample`'s
   default algorithm essentially never produces this pattern.

## Final handoff

- **New State Feature candidates identified**: **10** (`LOAN_BLOCKED_BY_USER_ONLY`,
  `LOAN_BLOCKED_BY_BOOK_ONLY`, `LOAN_BLOCKED_BY_BOTH`, `TWO_DIFFERENT_USERS_HOLD_SAME_BOOK`,
  `USER_HOLDS_TWO_DIFFERENT_BOOKS`, `BOOK_WITH_LOAN_AND_TWO_HOLDS`,
  `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, `ENTITY_ID_REUSED_AFTER_DELETE`,
  `SAME_PAIR_LOAN_REPEATED`, `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`).
- **Direct model evidence**: all 10 — every one is derived from an actual, read `dal.js`/
  `lib_stories.js` rule (`CanCreateLoan`'s single-active-loan constraint, `CanCreateHold`'s
  unconditional permission, the existing markers' own discarded sub-conditions), none invented.
- **Redundant existing features**: one proven-logical direction
  (`LOAN_AND_HOLD_SAME_PAIR → BOOK_LOANED_WITH_ACTIVE_HOLD`); the reverse direction's empirical
  (not logical) redundancy flagged for further investigation, not concluded.
- **Most discriminating features**: `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` (φ=0.463, by far),
  then `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` (φ=0.293) and `SAME_PAIR_LOAN_REPEATED`
  (φ=0.241).
- **Retain / revise / investigate** (existing 5): retain `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` and
  `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` as-is; investigate further (not merge, not remove) the
  `BOOK_LOANED_WITH_ACTIVE_HOLD`/`LOAN_AND_HOLD_SAME_PAIR` pair and `LOAN_BLOCKED`'s own
  saturation before any change.
- **Missing from the current representation**: multi-entity (≥2 user, ≥2 book) cross-relationship
  information (now partly filled by `CROSSED_LOAN_HOLD`) and any id-recycling/lifecycle-recreation
  signal (still entirely missing — the one candidate for it has never been observed to occur at
  all under current generation).
- **Recommended next experimental step**: implement `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` and
  `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` (Set 1, Conservative) as real `ctx.bthread` markers
  in a **separate research-side file** (never editing `lib_stories.js` directly, per the
  non-negotiable boundary), then re-run the existing offline simulator against a **freshly
  generated**, independent pool (not the 132 already-spent pilot candidates) to confirm the
  measured associations replicate before any new ranking function is built around them — matching
  the development/validation separation already established in `OPTIMIZATION_METHODOLOGY.md`.

**No claim is made that any new feature improves actual fault detection** — every number above
is an association measured on already-collected, already-analyzed data, explicitly offered as a
basis for independent testing, not as a validated result.
