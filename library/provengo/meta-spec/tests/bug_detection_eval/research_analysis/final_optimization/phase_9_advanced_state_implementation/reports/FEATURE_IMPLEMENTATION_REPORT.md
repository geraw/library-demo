# Feature Implementation Report — Phase 9

Implements, in the research layer only, the 5 candidate State Features Phase 7 (business-logic
discovery) and Phase 8 (reachability triage) identified and prioritized. Source:
`src/advanced_feature_evaluator.js`. No protected file (production model, DAL, ESS,
`ensemble-code.js`, the 2 existing retained State Feature definitions, historical results) was
touched — confirmed by `git diff` on every protected path (see `INTEGRITY_AND_REGRESSION_REPORT.md`).

## Approach: ported, not re-derived

Per the brief's explicit instruction not to infer semantics from identifiers alone, every predicate
below is a **direct JS port** of Phase 8's already-validated Python implementation
(`phase_8_reachability_triage/scripts/reachability_scan.py`, function `evaluate_trace`), which
itself was built from the real business-logic evidence Phase 7 gathered (`dal.js`,
`lib_stories.js`, `interfaces.library.js`) and hand-traced against raw event logs
(`phase_8_reachability_triage/reports/TRACE_EVIDENCE.md`). This is a cross-language re-expression
of already-validated logic, not a fresh implementation from scratch — `EXISTING_TRACE_VALIDATION.md`
confirms the port is exact on every trace both tools could process.

Same success/rejection gate as the existing, unmodified `seven_feature_evaluator.js` and Phase 8's
scanner: a REST event only causes a state transition when its own `expectedResponseCodes` declare
success (entirely 2xx). This is the exact fix for the historical bug class this campaign has
documented twice already (the original discovery simulator's bug, and `USER_RELOANS_AFTER_RETURN_
DIFFERENT_BOOK`'s "different book" bug) — a rejected request is a deliberate negative test and must
never register as a real relationship change.

## The 5 features implemented

1. **`DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`** — a `DELETE /books/{id}` or `DELETE /users/{id}`
   request whose own `expectedResponseCodes` declare rejection, issued while that exact entity has
   both an active loan AND an active hold simultaneously (`dal.js:218-219/238-239`).
2. **`USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`** — one `userId` with ≥2 currently active
   holds on ≥2 distinct `bookId`s simultaneously (`dal.js:242-244`, no per-user hold cap exists).
3. **`HOLD_CREATED_WHILE_BOOK_ON_LOAN`** — a successful hold on book X created while X already has
   an active loan by a *different* user than the holder (`interfaces.library.js:546-588`,
   `dal.js:158-170`; different-user scoping avoids overlap with the existing
   `LOAN_AND_HOLD_SAME_PAIR`).
4. **`HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`** (reverse-order sibling of #3) — a
   successful hold created while book X is free, resolved the first time a *different* user
   successfully loans X afterward. Counted once per hold instance (tracked per hold, not per book),
   so a later second loan of the same book does not double-count.
5. **`ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT`** — the full
   3-step sequence: reject (both blockers present) → reject (exactly one blocker remains, an
   explicit intervening rejection) → succeed (no blockers remain), on the same entity
   (`lib_stories.js:74-86`'s own `recheckAfterEveryRelationChange` logic). Phase 8 resolved the open
   "1-marker-vs-3" design question in favor of this STRICT variant; the LOOSE variant (endpoints
   only, no required intervening one-blocker rejection) is computed alongside for reference only,
   per Phase 8's own disclosed subset relationship (every STRICT hit is also a LOOSE hit).

## Implementation notes

- All 5 (+ LOOSE reference) are implemented in one module, `evaluateTrace(trace) -> {feature: bool}`,
  structurally identical to the existing `seven_feature_evaluator.js`'s per-trace evaluation pattern
  (same REST-event replay, same in-memory relationship model, same success gate), for consistency
  with how the 2 currently-retained features' companion candidates were implemented in Phase 6.
- No marker/bthread event exists in the trace format for any of these 5 (same situation as the 2
  existing new candidates from earlier phases) — the only available source is this REST-replay
  evaluator, exactly as `subset_select_9.js` discloses when assigning weights.
- `strictOk` tracking (the "exactly one blocker, explicit rejection" condition for feature #5)
  requires a prior `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` hit on the same entity key before it can
  arm — this directly encodes the 3-step sequence rather than approximating it from the LOOSE
  endpoints alone, resolving the approximation Phase 8's own scanner comment flagged as a
  simplification in its STRICT computation. (On cross-check, Phase 9's and Phase 8's STRICT counts
  are identical on the testable corpus — see `EXISTING_TRACE_VALIDATION.md` — so this was not in
  practice a source of divergence, but the Phase 9 implementation is written to compute the exact
  sequence, not approximate it.)

## Correctness: not claimed from code review alone

Every feature has corresponding unit tests (`UNIT_TEST_RESULTS.md`) covering positive, negative,
boundary, multi-entity, invalid/rejected-operation, ordering, duplicate-event, and
missing-prerequisite cases, each built from a manually traced synthetic sequence. Additionally,
every feature's behavior on real traces was cross-checked against Phase 8's independently-built
Python implementation over the full available corpus (`EXISTING_TRACE_VALIDATION.md`) — this is a
much stronger correctness signal than either check alone, since the two implementations were
written independently (different language, different author context) from the same validated
predicate definitions.
