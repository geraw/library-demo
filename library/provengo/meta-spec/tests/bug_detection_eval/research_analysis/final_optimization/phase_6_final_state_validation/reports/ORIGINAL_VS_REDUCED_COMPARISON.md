# Original Five vs. Reduced Two-Feature Configuration (Config B)

## Result: exact tie, 0W/11T/0L, on real SUT replay across all 11 development pools

This independently reconfirms Phase 5's finding (`PER_FAULT_ABLATION_RESULTS.md`'s mask24 result)
with this phase's own freshly-run selection and replay pipeline (not a reuse of Phase 5's own
replays for every pool -- `v4_pool_2`, `v5_pool_1`, `v5_pool_4`, `v5_pool_5` required genuinely
new replays this phase because Config B's selection on those pools, under the 7-feature scoring
engine, was not byte-identical to any (pool, ensemble) pair already cached from Phase 2/4/5).

| | A (original 5) | B (M+U only) |
|---|---|---|
| Mean distinct detected faults | 3.818 | 3.818 |
| Wins | -- | 0 |
| Ties | -- | 11 |
| Losses | -- | 0 |
| Feature count | 5 | 2 |
| Importance-weight assumptions needed | 3 (L,B,P weights) | 0 |

## Why this is stronger evidence than Phase 5's own finding, not just a repeat of it

Phase 5 established this result using its own 5-feature-only selection engine
(`subset_select.js`). This phase's `subset_select_7.js` is a different, independently-written
implementation (built for the 7-feature space, sourcing per-trace hits for the originals from the
real marker exactly as Phase 5 did, but with its own combination/scoring loop) that happens to
select the SAME ensemble as A on all 11 pools for mask 31, and the same-as-B-on-7/B-on-4-pools
pattern Phase 5 found. Getting the identical 0W/11T/0L real-replay outcome from an independently
re-derived selection pipeline is a real (if partial) cross-implementation check on Phase 5's
result, not merely restating it.

## What "Config B is sufficient" does NOT mean

It does not mean `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` or `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` could
each be removed further -- `SINGLE_FEATURE_ANALYSIS.md` shows both are individually necessary
within the pair (removing either alone causes real losses). It also does not mean the original
three (`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`) are proven
useless in general -- only that, on the fault set and pool distribution tested across this entire
campaign (development pools; independent confirmation is in `INDEPENDENT_VALIDATION_RESULTS.md`),
they have contributed zero measurable incremental real detection on top of M+U, now confirmed a
third time (LOO in Phase 5, joint-removal mask24 in Phase 5, and this phase's independent
re-derivation).
