# Do the 2 New Candidate Features Provide Incremental Value?

## Answer: no, not in this configuration, not at the current (disclosed, arbitrary) weight

| Config | Features | Selection vs. B | Real detection vs. B |
|---|---|---|---|
| C (B + CROSSED_LOAN_HOLD) | 3 | identical ensemble on **11/11** pools (by construction, see `ALL_128_SUBSETS_ANALYSIS.md`) | 0W/11T/0L (necessarily identical) |
| D (B + RELOANS) | 3 | identical ensemble on 9/11, differs on 2/11 | 0W/11T/0L |
| E (B + both new) | 4 | identical ensemble on 9/11, differs on same 2/11 as D | 0W/11T/0L |
| ALL SEVEN | 7 | identical ensemble to **A** on 11/11 | 0W/11T/0L vs. both A and B |

**`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` changes nothing, ever, in this entire campaign's data.**
Its occurrence rate is low enough (per `ALL_SEVEN_FEATURES_INVENTORY.md`'s consistency check and
`ALL_128_SUBSETS_ANALYSIS.md`'s score table) that adding it to any subset never moves the argmax
ensemble on any of the 11 development pools. Config C's selection is byte-identical to Config B's
on every single pool -- this is not approximate, it is exact, and it means Config C's real
fault-detection result did not require a single additional replay beyond B's own (C necessarily
ties B, which ties A).

**`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` does occasionally move the selected ensemble** (D and
E diverge from B's selection on 2 of 11 pools) -- but even where it changes WHICH 5 traces get
picked, it does not change HOW MANY distinct faults those 5 traces detect: D and E still tie A and
B exactly, 0W/11T/0L. The feature has just enough real signal to occasionally outvote M or U at
weight=1, but not enough to pick a worse-or-better-performing ensemble on this fault set.

## Why this matters for the weight assumption

`ALL_SEVEN_FEATURES_INVENTORY.md` disclosed that the new features' importance weight (1, matching
the lowest existing tier) was an arbitrary, undata-derived choice. This result is informative
about that choice's *consequences*, not just its arbitrariness: at weight=1, the new features are
too weak to systematically redirect selection away from what M+U alone already achieve. A much
higher weight might change this (untested -- out of this phase's scope, which froze the weight
before generation per section 3). This phase cannot and does not claim the new features would
remain inert at every possible weight; it only reports that at the one disclosed, documented
weight actually tested, they add zero real fault-detection value on top of Config B, across 11
development pools.

## Conclusion for section 12's question

Do the two new features provide incremental value, given the three already-redundant original
features are removed? **No** -- not detectably, on this fault set, at this weight, across these
11 development pools. This is a real, replay-confirmed, not merely score-level, negative result.
