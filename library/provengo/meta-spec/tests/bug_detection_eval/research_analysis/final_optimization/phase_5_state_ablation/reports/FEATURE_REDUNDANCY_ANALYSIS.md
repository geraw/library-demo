# Feature Redundancy Analysis

Scope: mathematical/selection-level redundancy among the 5 original `STATE_FEATURES`, computed
from Experiments A (leave-one-out) and B (exhaustive 32-subset), across all 11 development pools.
Actual fault-detection evidence (the only thing that can upgrade a redundancy finding to ESSENTIAL/
REDUNDANT per the brief's section 12 rigor) is reported separately in `PER_FAULT_ABLATION_RESULTS.md`
and synthesized in `FINAL_STATE_FEATURE_RECOMMENDATION.md`.

## Selection-impact (leave-one-out), full five vs. minus-one, 11 pools

| Removed feature | Pools where the selected ensemble CHANGES (out of 11) |
|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | **0 / 11** |
| `LOAN_BLOCKED` | 1 / 11 |
| `LOAN_AND_HOLD_SAME_PAIR` | 2 / 11 |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 6 / 11 |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 7 / 11 |

Cross-validated two independent ways: directly via the 6-config LOO run (`data/loo_summary.json`)
and via the equivalent 4-feature masks inside the full 32-subset sweep (`data/subset32_summary.json`,
masks 29/30/27/23/15 = "all except one") -- both give identical counts.

**Removing `BOOK_LOANED_WITH_ACTIVE_HOLD` never once changes which ensemble the frozen winner
selects, across all 11 independent development pools tested.** This is the single strongest
selection-level redundancy signal in this ablation. `LOAN_BLOCKED` is nearly as redundant (1/11).

## Why: per-feature trace-count saturation (from `ORIGINAL_STATE_FEATURE_INVENTORY.md`)

`LOAN_BLOCKED` and `BOOK_LOANED_WITH_ACTIVE_HOLD` are reached by all 5 selected traces in every one
of the 11 pools (variance = 0 -- Pearson correlation with anything is undefined, not merely
"low", because a constant series has no variance to correlate). `LOAN_AND_HOLD_SAME_PAIR` is
reached by 5/5 in 9 pools and 4/5 in 2. These three features are so easy to satisfy within this
project's natural candidate traces that the optimizer essentially never has to trade them off
against anything -- there is almost always a 5-trace combination that maxes out all three
simultaneously, so they cannot discriminate between a good and a mediocre ensemble.

## Pairwise correlation (per-feature trace-count in the selected ensemble, across the 11 pools)

| Pair | Pearson r |
|---|---|
| `LOAN_BLOCKED` & any other feature | undefined (zero variance in `LOAN_BLOCKED`) |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` & any other feature | undefined (zero variance) |
| `LOAN_AND_HOLD_SAME_PAIR` & `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 0.257 (weak) |
| `LOAN_AND_HOLD_SAME_PAIR` & `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 0.000 (none) |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` & `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | **0.616 (moderate)** |

**Important distinction**: "undefined correlation" for `LOAN_BLOCKED`/`BOOK_LOANED_WITH_ACTIVE_HOLD`
does NOT mean "redundant because correlated with everything" -- it is the opposite mechanism.
These two features are saturated (constant, always satisfied), not collinear with another feature's
*varying* signal. A constant has no correlation to compute, by definition. The redundancy claim for
these two rests on the LOO selection-impact evidence above and on saturation, not on a correlation
coefficient -- consistent with the brief's own warning (section 9/12: "distinguish logical
implications from correlations observed in a particular candidate corpus" and "these labels must be
based on evidence, not just saturation or correlation").

`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` and `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` show real, moderate
correlation (r=0.616) with each other -- when one is hard to saturate in a pool, the other tends to
be too (plausibly because both require multi-entity interaction patterns -- holds/loans spanning
more than one user or book -- that a given candidate pool either happens to generate or doesn't).
This is a complementarity/overlap signal worth tracking, but r=0.616 is moderate, not the kind of
near-1.0 collinearity that alone would justify dropping either feature.

## Logical vs. empirical redundancy

Nothing in `interfaces.library.js`/`dal.js`/`lib_stories.js` logically guarantees
`BOOK_LOANED_WITH_ACTIVE_HOLD` always co-occurs with another feature (not inspected further here,
per the brief's protected-file boundary -- this ablation does not modify or re-derive those files'
logic, only observes marker behavior through the unmodified `ensemble-code.js` state-detection
code). The redundancy observed here is **empirical, specific to this project's natural
candidate-generation corpus** (the 11 development pools, `provengo sample` with its default
scenario distribution) -- not a logical guarantee that would hold under a differently-biased
trace generator. This distinction matters for the final recommendation's confidence label.
