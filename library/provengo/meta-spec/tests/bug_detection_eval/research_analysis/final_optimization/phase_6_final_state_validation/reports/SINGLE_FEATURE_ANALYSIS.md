# Are Both Retained Features (M, U) Individually Necessary?

This resolves the question Phase 5 explicitly left open (`FINAL_STATE_FEATURE_RECOMMENDATION.md`:
"this experiment cannot tell us... whether M alone or U alone would be sufficient... no replay was
spent on mask 8 (M alone) or mask 16 (U alone)"). This phase ran both as real-replay mandatory
configs F and G.

## Result: yes, both are necessary -- neither alone reproduces the pair's performance

| Config | Features | Mean | W/T/L vs. A | W/T/L vs. B |
|---|---|---|---|---|
| F: `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` alone | 1 | 3.818 | 1/9/1 | 1/9/1 |
| G: `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` alone | 1 | 3.364 | 1/6/4 | 1/6/4 |
| B: both together | 2 | 3.818 | 0/11/0 | -- |

(Final, complete numbers, n=11/11 for both -- `data/mandatory_results_summary_v2.json`.)

**M alone (F) has the same mean as A/B (3.818) but is not identical pool-by-pool**: it wins 1
(`v5_pool_4`: gains `C3`, 3 vs A/B's 2) and loses 1 (`v5_pool_5`: missing `F1`, 3 vs A/B's 4) --
the mean tying is a cancellation of a real gain and a real loss on different pools, not an
across-the-board match. M-alone's different selection is not simply "a subset of what M+U would
pick," it is a genuinely different choice with its own trade-off.

**U alone (G) loses 4 of 11 pools outright** (mean 3.364, clearly below A/B's 3.818), including
one catastrophic case: `v5_pool_0` drops from 3 detected faults (A/B) to **0** -- U alone's
selection on that pool detects nothing in the 9-fault applicable set at all. This is a severe,
real, replay-confirmed loss, not a marginal one.

## Interpretation

Neither feature is a safe substitute for the pair, but they are not equally good substitutes
either. `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` alone comes much closer to the pair's real performance
(mean 3.818, identical to A/B, via a 1-win/1-loss cancellation) than
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` alone (mean 3.364, a net loser on 4/11 pools with one
severe zero-detection pool) -- consistent with Phase 5's LOO finding that removing M alone cost
more (3/11 pools) than removing U alone (1/11 pool), i.e. M carries more of the pair's weight.
This phase's direct single-feature replay adds the complementary fact: U still contributes real,
necessary, independent signal that M's presence alone cannot replace (most starkly on
`v5_pool_0`, and real even though M-alone's own aggregate mean looks deceptively fine -- a mean
can hide a real per-pool loss behind an unrelated per-pool gain, exactly the kind of pitfall this
whole campaign has repeatedly found score/mean-level summaries prone to).

## Answer to section 12's question 3

**Yes, both retained original features are necessary.** The pair is not reducible to either
feature alone without a real, replay-confirmed loss in at least one development pool each.
