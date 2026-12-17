# Ensemble Size Experiment Plan (not executed this phase — plan only, per brief section 17)

## Why this phase does not run it

Brief section 17 explicitly excludes launching the full Ensemble Size 3/5/10 study this phase.
This document is the plan for a future phase, informed by what this phase's size-5 data already
suggests is worth testing.

## What this phase's data already motivates

`FEATURE_LEVEL_ANALYSIS.md` found that 3 of the 5 original features are saturated at
`count=5/5` in every pool's selected ensemble **at size 5 specifically**. `mink5RankingFunction`
is documented in `ensemble-code.js` itself as "Validated at ensemble size 5... below size 5 the
k=5 threshold cannot saturate... it degrades toward plain per-feature frequency." This means:

- **At size 3**: `min(count,5)` can never exceed 3 for any feature (count is capped by ensemble
  size), so even the "saturated" original features cannot reach the same 1.0 ceiling they reach
  at size 5 — the whole saturation picture this phase found may not generalize downward.
- **At size 10**: with only 10-trace pools, size 10 means selecting the *entire pool* — there is
  no selection problem left to study at all (`C(10,10)=1`), which is why `NEXT_RESEARCH_STAGE.md`
  (Phase 4) already flagged size 10 as degenerate for a 10-trace pool. Any real size-10 study
  needs larger pools (e.g. 20+ traces), not just a different `--size` flag value.

## Proposed next experiment (specification only)

**Research question**: Does the relative ranking of Approach A/B/C (and of `mink5` vs.
`hy3ProfileALog`) change across ensemble sizes 3, 5, and (with a larger pool) 10?

**Design**:
1. Generate pools of **20 traces** (not 10) so that size 3, 5, and 10 are all non-degenerate
   selection problems on the *same* pool (reuse, don't regenerate per size).
2. Run the existing `select_ensemble.py`/`select_ensemble_hy3.py` machinery unmodified except for
   the `size` argument (already a parameter, not hardcoded — no new code needed for this part).
3. For each of the (A,B,C) × (size 3,5,10) × (≥5 pools) combinations, record score, selected
   ensemble, and (budget permitting) real fault-detection outcome via the existing adapters.
4. Pools are still the statistical unit; size becomes a second factor, so this is a 3×3 factorial
   per pool, not a simple paired comparison — plan the analysis (e.g., a repeated-measures
   framework or at minimum per-size paired tables) before running it, not after.
5. **Explicitly test** whether `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` and
   `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (the two original features that do NOT saturate at size 5 in
   this phase's data) behave differently at size 3 (where saturation is capped lower) versus size
   10 (where more traces could plausibly saturate them too) — this is the single most direct test
   of whether this phase's size-5-specific saturation finding is a size-5 artifact or a deeper
   property of the feature definitions themselves.

**Budget estimate** (from this phase's own measured costs): pool generation ~20-30s each at
20-trace size (untested — may scale worse than linearly; benchmark 1 pool first before committing
to a count); replay ~90-150s per approach-evaluation, same regardless of ensemble size (replay
cost is dominated by SUT/oracle interaction per trace, not by the optimizer's search space). A
3-size × 3-approach × 5-pool run is 45 approach-evaluations ≈ 70-110 minutes of real replay alone
— budget at least two sessions' worth of time, or reduce to 2 sizes (3 and 5; defer the
larger-pool size-10 study to its own phase) if time is constrained, and disclose that reduction
the same way this phase disclosed its own pool-count reduction.

**Do not run this before deciding, from `PRIMARY_ABC_VALIDATION_RESULTS.md`'s n=8 result, whether
Approach C is even worth carrying into a size-sensitivity study** — if the n=8 primary result
here is null or inconclusive, a sizing study of a configuration that may not matter is not the
most valuable next experiment (see `RESEARCH_CONCLUSIONS.md`'s recommended next step, which may
supersede this plan).
