# Original State Feature Inventory

Read directly from `library/provengo/meta-spec/ensemble-code.js` (lines 57-71), not reconstructed
from any report's prose, per this phase's brief section 4.

## The 5 original `STATE_FEATURES` (exact identifiers, source order)

```js
const STATE_FEATURES = [
    "LOAN_BLOCKED",
    "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"
];
```

| # | Identifier | Source comment context |
|---|---|---|
| 1 | `LOAN_BLOCKED` | Hand-picked "suspicious state feature" marking an interesting business-rule state. |
| 2 | `BOOK_LOANED_WITH_ACTIVE_HOLD` | Same. |
| 3 | `LOAN_AND_HOLD_SAME_PAIR` | Same. |
| 4 | `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | Same. |
| 5 | `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | Same. |

A sixth marker, `HOLD_CREATABLE`, is explicitly **excluded** from `STATE_FEATURES` by the source's
own comment ("excluded because it has no restricting condition and cannot discriminate between
scenarios") -- it is not part of the original five and is out of scope for this ablation.

## How coverage is calculated

`distinctStateFeaturesHit(ensemble)` (ensemble-code.js:64-71): unions, across every event in every
trace of the ensemble, any event where `event.data.lib === "Ctrl"`, `event.data.verb === "marker"`,
and `event.data.value` is one of the 5 `STATE_FEATURES` names. The per-ensemble state score used by
the production function and most pilot functions is `distinctStateFeaturesHit(ensemble) /
STATE_FEATURES.length` -- a *binary, ensemble-level* union (reaching a feature twice counts once).

The frozen winner, `hy3ProfileALogRankingFunction`, instead uses `pilotObservationRecord`'s
**per-trace** reconstruction (`pilotStateFeaturesHitByTrace`, lines 498-504): for each feature it
counts how many of the ensemble's *individual traces* independently reach it
(`perFeatureTraceCount[f]`, 0..5), then applies `PILOT_PROFILE_A`'s importance weight and a
log-damped frequency function (`pilotLogFreq(count, size) = log(1+count)/log(1+size)`) per feature,
and normalizes by the total weight of the included features. This repetition-sensitive design is
exactly why this ablation's "removing a feature" experiment is interpretable per-feature rather than
only at the binary-union level: a feature's contribution depends on how many traces reach it, not
just whether any trace does.

## `PILOT_PROFILE_A` importance weights (the frozen winner's profile)

```js
var PILOT_PROFILE_A = {
    LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 3, LOAN_AND_HOLD_SAME_PAIR: 3,
    BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1
};
```

Note the weights are **not** correlated with this ablation's own selection-impact findings below:
`LOAN_BLOCKED` and `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` carry the *lowest* subjective importance
weight (1) yet, empirically, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` turns out to be one of the two
most selection-impactful features (see `FEATURE_REDUNDANCY_ANALYSIS.md`). `PILOT_PROFILE_A`'s own
source comment already discloses these weights are "subjective... not derived from
bug-detection-evidence" -- this ablation is the first time that disclosed gap is checked against
real data.

## Per-feature trace-count in the frozen winner's own selected ensemble, across 11 development pools

(Full five-feature configuration, `hy3ProfileALogRankingFunction`'s actual optimum at each pool;
value = how many of the 5 selected traces independently reach that feature.)

| Pool | LOAN_BLOCKED | BOOK_LOANED_WITH_ACTIVE_HOLD | LOAN_AND_HOLD_SAME_PAIR | BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS |
|---|---|---|---|---|---|
| v4_pool_0 | 5 | 5 | 5 | 5 | 5 |
| v4_pool_1 | 5 | 5 | 5 | 2 | 4 |
| v4_pool_2 | 5 | 5 | 4 | 2 | 4 |
| v5_pool_0 | 5 | 5 | 5 | 1 | 3 |
| v5_pool_1 | 5 | 5 | 5 | 3 | 3 |
| v5_pool_2 | 5 | 5 | 5 | 4 | 5 |
| v5_pool_3 | 5 | 5 | 5 | 4 | 5 |
| v5_pool_4 | 5 | 5 | 4 | 3 | 4 |
| v5_pool_5 | 5 | 5 | 5 | 3 | 2 |
| v5_pool_6 | 5 | 5 | 5 | 3 | 4 |
| v5_pool_7 | 5 | 5 | 5 | 4 | 5 |

**Immediately visible, CONFIRMED from raw data (not inference)**: `LOAN_BLOCKED` and
`BOOK_LOANED_WITH_ACTIVE_HOLD` are reached by **all 5 selected traces in every one of the 11
pools** -- zero variance, zero Pearson correlation definable (undefined, not merely low, per
`data/pairwise_correlation.json`). `LOAN_AND_HOLD_SAME_PAIR` is reached by 5/5 in 9 of 11 pools and
4/5 in the other 2. `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (range 1-5) and
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (range 2-5) have real, pool-dependent variance and are
moderately correlated with each other (Pearson r = 0.616) -- when one is hard to saturate in a
given pool, the other tends to be too.

This single table already previews the ablation's central finding (detailed in the other reports):
the original five features are not five equally-informative dimensions. Three sit at or near
ceiling in essentially every development pool tested; two carry the pool's actual variance.
