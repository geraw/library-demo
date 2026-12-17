# All Seven State Features — Inventory and Computation Sources

## The 5 original `STATE_FEATURES` (unchanged from Phase 5's inventory)

Read directly from `ensemble-code.js` (lines 57-71), unmodified:

```js
const STATE_FEATURES = [
    "LOAN_BLOCKED",
    "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"
];
```

Detected at runtime via `Ctrl`/`marker` events (`event.data.lib === "Ctrl"`,
`event.data.verb === "marker"`, `event.data.value` one of the 5 names above), emitted by the real
model/DAL (protected, not read in detail again this phase — unchanged since Phase 5).
`pilotStateFeaturesHitByTrace` (ensemble-code.js:498-504) reconstructs this per trace; this is the
exact mechanism the frozen winner `hy3ProfileALogRankingFunction` uses at runtime.

## The 2 new candidate features (verified, corrected implementation located)

```
CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS
USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK
```

**Authoritative, corrected source**: `real_fault_detection_sprint/src/seven_feature_evaluator.js`.
Its own header comment documents the fix this phase was told to require: an earlier discovery
simulator (`research_analysis/state_feature_discovery/scripts/simulate_state_features.js`, left
untouched) counted **rejected** (negative-test) requests as successful state transitions, and for
`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` specifically did not actually check that the re-loaned
book is a *different* book. `seven_feature_evaluator.js` fixes both: every state transition is
gated on `expectedResponseCodes` being entirely 2xx (`expectsSuccess`), and
`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` explicitly tracks `loanedBooksByUser` and requires the
newly-loaned book to not be one this user has loaned before. `tests/test_seven_features.js` (in
the same sprint directory) asserts this cannot recur. No other, later copy of this logic exists
elsewhere in the tree — this is the one and only corrected implementation, and it is what Phase 6
uses.

Neither new feature has a marker event wired into the trace format at all (the model/DAL was never
extended to emit one) — they can **only** be computed by replaying each trace's own REST events
through `seven_feature_evaluator.js`'s in-memory relationship model. This is a real, disclosed
asymmetry with the 5 originals, not a simplification chosen by this phase.

## Consistency check: does the standalone reimplementation match the real marker mechanism?

Before relying on any single source for all 7 features, this phase checked whether
`seven_feature_evaluator.js`'s REST-replay-based recomputation of the **5 original** features
agrees with `ensemble-code.js`'s own real marker-based `pilotStateFeaturesHitByTrace`, across all
21 pools that exist on disk from prior phases (11 development + 10 Phase-4 fresh) —
`src/verify_seven_feature_consistency.js`, raw output in
`data/seven_feature_consistency_check.json`.

**Result: they do NOT always agree.** 6 of 21 pools show a mismatch, always on `LOAN_BLOCKED`
(once also on `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`), off by exactly 1 trace in either direction:

| Pool | Feature | Marker (real) | Replay (reimpl.) |
|---|---|---|---|
| v4_pool_2 | LOAN_BLOCKED | 7 | 8 |
| v5_pool_1 | LOAN_BLOCKED | 6 | 7 |
| v5_pool_1 | USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 3 | 4 |
| v5_pool_3 | LOAN_BLOCKED | 8 | 9 |
| v5_pool_6 | LOAN_BLOCKED | 7 | 9 |
| p4_pool_1 | LOAN_BLOCKED | 4 | 3 |
| p4_pool_4 | LOAN_BLOCKED | 8 | 7 |

This is a real divergence in `seven_feature_evaluator.js`'s own `LOAN_BLOCKED` reconstruction logic
(most likely which rejected-loan causes are attributed to a pre-existing active loan vs. an
unrelated rejection reason), not a marker bug — the marker is emitted by the real, protected
model/DAL and is definitionally authoritative for what the real production ranking function
observes. **Decision, consistent with "do not modify protected files" and with not needing to debug
a non-protected research tool mid-phase**: this phase does not patch `seven_feature_evaluator.js`.
Instead, `subset_select_7.js` (the selection engine used for every result in this phase) sources
the 5 original features' per-trace hits from the real marker (`pilotStateFeaturesHitByTrace`
directly, zero reimplementation gap, regression-verified below) and sources only the 2 new
features' per-trace hits from `seven_feature_evaluator.js` (the only available source for them).
`seven_feature_evaluator.js` itself is not used anywhere in this phase's selection or scoring path
for the 5 originals.

## Regression check: does the 5-feature-only case reproduce the real production score exactly?

`subset_select_7.js` restricted to mask 31 (the 5 originals, 2 new off) was checked directly
against calling the real, unmodified `hy3ProfileALogRankingFunction` on the same ensemble
(`v4_pool_0`, indices `[0,1,7,8,9]`): both return **100** exactly. Zero reimplementation gap
confirmed for the 5-original case, which is the case that matters most (it is Configuration A,
the baseline every comparison in this phase is measured against).

## Importance weight assigned to the 2 new features (disclosed, arbitrary)

`PILOT_PROFILE_A` (the frozen winner's own importance-weight table) has no entry for either new
feature — it was authored before they existed:

```js
var PILOT_PROFILE_A = {
    LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 3, LOAN_AND_HOLD_SAME_PAIR: 3,
    BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1
};
```

This phase assigns **weight = 1** to each new feature when it is included in a subset — matching
the lowest tier already present (`LOAN_BLOCKED`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`). This is a
disclosed, arbitrary methodological choice, not derived from evidence, exactly parallel to how
`PILOT_PROFILE_A`'s own source comment already discloses its weights as "subjective... not derived
from bug-detection-evidence." The choice affects only the *relative* weight among features that
are jointly included in a given subset (via the normalization `num/den` in the scoring formula,
`den` being the sum of weights of included features) — it does not bias exhaustive search for or
against including either new feature, since every subset containing it is still scored and
compared on equal footing with every subset that does not.

## Feature-subset normalization across cardinalities (brief section 3 requirement)

`scoreWithSubset` in `subset_select_7.js` computes `stateTerm = num/den` where `den` is the sum of
weights of only the features actually included in the subset being scored (never all 7, never a
fixed constant) — so a 2-feature subset's state term is on the same `[0,1]` scale as a 7-feature
subset's, and the state/CTD 50/50 top-level weighting is unaffected by cardinality. The empty
subset (`den=0`) is defined to produce `stateTerm=0`, making it a pure CTD-only control, per brief
section 4's explicit instruction. Verified directly in `data/all128/*.json`: `state_term` for every
subset's output is in `[0,1]`.
