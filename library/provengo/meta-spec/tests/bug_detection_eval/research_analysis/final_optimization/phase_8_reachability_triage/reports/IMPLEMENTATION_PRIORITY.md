# Implementation Priority Recommendation — Phase 8

Recommended 3-5 candidates to proceed to implementation (Phase 9), based on business
significance (from Phase 7), observed reachability (this phase), novelty/independence from the 2
retained features (this phase's overlap analysis), and feasibility.

## Recommended: 5 candidates

### 1. `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`
Highest business significance (Phase 7 rank 1 — targets a named AND/OR boundary-condition fault
class), abundant reachability (614 hits, 161/162 pools), and real independence from the retained
features (8.5% of hits occur with neither retained feature active). Lowest implementation
complexity among the delete-related candidates (a single-event marker, no sequence tracking).
**Implement first.**

### 2. `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`
Lowest implementation risk (direct structural mirror of the already-implemented, already-validated
`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`), abundant reachability (412 hits, 156/162 pools). Its
independence from the retained set is the lowest of the 5 recommended here (only 1.5% of hits occur
without a retained feature also firing) — flagged honestly, not hidden; Phase 7 itself predicted
this as the most likely redundancy risk in the set. Recommended anyway because it is the cheapest
possible real-replay test of that exact prediction: a single pilot implementation can confirm or
refute "fan-out is just fan-in in disguise" at near-zero engineering cost, and this phase's
reachability data removes all uncertainty about whether it would even be exercised.

### 3 & 4. `HOLD_CREATED_WHILE_BOOK_ON_LOAN` + `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` (as a pair)
Both abundantly reachable (212/68 and 293/137 pools respectively) and — critically — this phase's
pairwise check shows they are **not** near-duplicates at the trace level (only 110 of 955 traces
hit both; 285 hit one but not the other). This directly de-risks Phase 7's own concern that they
"may prove behaviorally identical" at the *scenario* level, though whether a real SUT's code
distinguishes them is still untested. Implement together, as Phase 7 specified, so the ordering
comparison is the actual first experiment run on them.

### 5. `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` (STRICT variant)
Highest novelty (the only sequence/temporal-transition candidate with direct authorial evidence of
intent, per Phase 7), confirmed reachable at a real, non-trivial count (61 hits, 59/162 pools) with
a hand-verified example proving the implementation concept is sound against a real trace. Recommend
the **STRICT** (full 3-step) variant specifically, not LOOSE, because STRICT is the one that
actually matches the catalog's intended "reject → reject-again → succeed" scientific question;
LOOSE conflates it with simpler two-blocker-cleared-at-once cases that `DELETE_BLOCKED_BY_BOTH`
already partially captures. This resolves Phase 7's open "one marker or three sub-markers" design
question in favor of: one marker, scored on the STRICT definition.

## Not recommended for this round, with reasons

- **`LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` / `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR`**:
  abundantly reachable (439/417 hits) and genuinely distinct from each other, but Phase 7's own
  analysis already flags these as **verification-style** features whose "value" cannot even in
  principle be tested against the model/trace data alone (the DAL cannot violate the invariant by
  construction) — any real signal can only come from a SUT replay difference, which is a step
  beyond what reachability triage can inform. Not excluded for low value, but because this phase's
  tools cannot add anything beyond confirming the scenario occurs (which it clearly does) — defer
  to the same implementation batch as the others, but do not expect this phase's reachability
  numbers alone to be the deciding evidence.
- **`USER_RELOANS_SAME_BOOK_AFTER_RETURN`**: abundantly reachable (339 hits) and a clean logical
  complement of an existing corrected feature, but Phase 7 itself flagged a real risk that it
  exercises the identical "recreate with same natural key" code path regardless of which book is
  involved — i.e. it may turn out to behave exactly like the un-fixed buggy version of the existing
  feature. Worth testing eventually (cheap, since the code is a one-line condition flip), but not
  in the first batch of 5 given the stronger independence signal from the recommended set.
- **`SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN`**: cannot be implemented yet — 0 observed
  occurrences means there is nothing to validate reachability against; targeted pool generation
  (reduced deletion-event sampler weight) must happen first, and that generation step is out of
  this phase's read-only scope.

## Summary table

| Rank | Candidate | Reachability | Independence from retained | Business significance |
|---|---|---|---|---|
| 1 | `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | abundant | 8.5% | highest |
| 2 | `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | abundant | 1.5% (lowest) | high, lowest risk |
| 3 | `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | abundant | 14.6% | high |
| 4 | `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | abundant | 5.8% | high (paired w/ #3) |
| 5 | `ENTITY_DELETE_SUCCEEDS_...REMOVED` (STRICT) | confirmed, moderate volume | 8.2% | highest novelty |
