# Final Configuration Shortlist

**Everything below is support by development/model-selection evidence (11 reused pools). None of
it is independently validated.** See `FINAL_VALIDATION_PROTOCOL.md` for what that would require.

## Leading configuration

1. **Ranking Function**: `hy3ProfileALogRankingFunction` -- highest mean distinct-fault detection
   under Approach A across the full available evidence (3.818 here, n=11; also Phase 2's strongest
   function at n=6 complete-coverage, 3.83 mean, 3W/3T/0L vs. production). Never worse than
   `hy2ProfileBLinearRankingFunction` across 11 pools (1W/10T/0L).
2. **State Feature configuration**: **A (original 5)** -- not C. Although C is selection-identical
   to A on every pool tested (so *either* is equally supported by this evidence), A is simpler,
   requires no extended-importance-profile assumption for the 2 new features (a disclosed,
   necessary-but-unvalidated judgment call), and has a real CLI-formula counterpart with no
   research-layer parameterization needed.
3. **CTD configuration**: current full 26-unit CTD, unchanged -- the Reduced-CTD alternative
   (`CTD_UNIT_LEVEL_ANALYSIS.md`) is well-motivated but untested for fault impact; do not switch
   without testing it first.
4. **State/CTD weighting**: hy3's **native 50/50** -- the weight grid found no better alternative
   in {100,75,60,50,40,25}%, so there is no basis to deviate from the real CLI's own formula.
5. **Ensemble Size**: **5** -- the only size this phase's evidence covers (see
   `ENSEMBLE_SIZE_EXPERIMENT_PLAN.md` from Phase 2 for why 3 and 10 are not yet ready).
6. **Tie-breaking**: deterministic lowest-lexicographic-index among exact score ties (Strategy B
   from `ranking_framework_v3`'s tie-breaking work) -- neutral, reproducible, does not use fault
   outcomes to choose among ties, as required.

### Complete formula

```
freq(count, size) = log(1 + count) / log(1 + size)                         [size > 0, else 0]

state_term = [ Σ_f  w_A[f] * freq(count_f, size) ]  /  [ Σ_f  w_A[f] ]     for f in the 5 original
             STATE_FEATURES; w_A = PILOT_PROFILE_A =
             {LOAN_BLOCKED: 1, BOOK_LOANED_WITH_ACTIVE_HOLD: 3, LOAN_AND_HOLD_SAME_PAIR: 3,
              BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 1}

ctd_term   = |distinct feasible CTD combinations hit by the ensemble| / 26

score(ensemble) = 100 * (0.5 * state_term + 0.5 * ctd_term)

Ensemble selected = argmax over all size-5 subsets of the candidate pool, score(ensemble);
                     ties broken by lowest lexicographic trace-index tuple.
```

This is exactly `hy3ProfileALogRankingFunction` as already implemented, unmodified, in
`ensemble-code.js` (`--ranking-function=hy3ProfileALogRankingFunction`) -- the leading
configuration requires **no code change** to the production ranking-function set, only a
recommendation to prefer it as the default over `combinedCoverageFunctionV3`.

## Runner-up

`hy2ProfileBLinearRankingFunction`, Approach A, native 60/40 weight, same tie-break:

```
freq(count, size) = count / size                                          [size > 0, else 0]
state_term = [ Σ_f  w_B[f] * freq(count_f, size) ] / [ Σ_f  w_B[f] ]      w_B = PILOT_PROFILE_B =
             {LOAN_BLOCKED: 2, BOOK_LOANED_WITH_ACTIVE_HOLD: 1, LOAN_AND_HOLD_SAME_PAIR: 2,
              BOOK_WITH_MULTIPLE_ACTIVE_HOLDS: 1, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS: 4}
ctd_term   = (same as above)
score(ensemble) = 100 * (0.6 * state_term + 0.4 * ctd_term)
```

Why keep a runner-up at all, given hy3 never lost: the margin is small (1 win out of 11 pools) and
both are the same *family* of mechanism (importance-weighted frequency damping + CTD) --
`mink5RankingFunction` (hard MIN-k capping, unweighted) remains worth tracking separately as a
mechanistically distinct backup per Phase 2's shortlist, not re-tested for the weight/CTD axes
this phase (out of scope -- Experiment A/B/D were scoped to the 2 primary functions only, per the
brief's section 6).

## Not claimed

Global optimality, 99% certainty, or that this beats every conceivable alternative formula. Only:
among the functions, feature sets, CTD configurations, and weights actually tested on these 11
development pools, this is the best-supported combination.
