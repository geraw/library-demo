# Second Ranking Function Cross-Check (hy3ProfileALogRankingFunction, exploratory 3-pool subset)

Pools 0, 1, 2 — predefined before any Phase 5 pool was generated (see `FROZEN_EXPERIMENTAL_PROTOCOL.md`).
Labeled exploratory throughout per the brief's own fallback for a budget-constrained
second-function check (section 8).

## Result: identical to the primary function's result on the same 3 pools, to the fault

| Pool | mink5 A/B/C detected | hy3ProfileALog A/B/C detected |
|---|---|---|
| pool_0 | F4,F5,F6 (all three) | F4,F5,F6 (all three) |
| pool_1 | F2,F5,F6 (all three) | F2,F5,F6 (all three) |
| pool_2 | F1,F2,F5,F6 (all three) | F1,F2,F5,F6 (all three) |

Both ranking functions select the **same ensembles** on these 3 pools (mink5's Approach-A/C pick
for pool_0 is `[1,2,3,6,9]`; hy3's is also `[1,2,3,6,9]` — and likewise for pool_1 `[0,1,7,8,9]`
and pool_2's A `[0,1,4,8,9]`/C `[0,1,4,5,8]`), which is why the detected-fault sets match exactly.
This is itself informative: on this phase's 10-trace pools, these two mathematically distinct
functions (hard-cap MIN-k + unweighted average vs. log-damped + importance-weighted) converge on
the same optimum often enough that, on this exploratory 3-pool sample, **the choice between them
made no observable difference to real fault detection.**

## Does the feature-configuration null result reproduce under a different formula?

**Yes, exactly, on this subset: C vs. A is 0 wins / 3 ties / 0 losses under hy3ProfileALog too**
— the same complete null as the primary function's full 8-pool result restricted to these same 3
pools (`summary_primary_matched_subset3` in `data/aggregate_results.json` is identical to
`summary_secondary_subset3`, by construction, since both functions picked the same ensembles
here).

## Honest scope limits of this cross-check

- **n=3 only** — far too small on its own to claim the two functions are generally equivalent;
  it only shows they agreed on these 3 particular pools.
- **The extended importance profile for Approaches B/C has no production ground truth** (see
  `select_ensemble_hy3.py`'s module docstring) — Approach A was validated against the real CLI
  (96.854 exact match); B and C were not and cannot be, since no CLI flag exists to run the
  extended 7-feature profile. The formula's *correct application* is tested
  (`test_select_ensemble_hy3.py`), but the *choice* of neutral weight (2.2) remains a disclosed,
  unvalidated judgment call.
- This result should be read as "no evidence the primary function's null result is an artifact
  of that specific formula," not as "confirmed formula-independent" — a stronger claim would need
  the full 8-pool run under both functions, not attempted this phase (budget).
