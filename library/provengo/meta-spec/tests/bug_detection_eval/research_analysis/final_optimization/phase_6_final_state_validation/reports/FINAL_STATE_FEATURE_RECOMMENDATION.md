# Final State Feature Recommendation

## Decision: **Outcome B** -- adopt the reduced two-feature configuration

`{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}` replacing the original
five `STATE_FEATURES`. This is the first phase in this entire campaign where a reduced
configuration clears **both** the development-evidence bar and genuinely independent
confirmation, per the brief's own section 10 decision rule and the standing instruction never to
declare a feature redundant from saturation or a single small experiment alone.

## Why B, not C/D/E (the two new features), not F/G (a single retained feature), not A

- **vs. the three removed originals** (`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`,
  `LOAN_AND_HOLD_SAME_PAIR`): zero measurable real-detection contribution across Phase 5's LOO +
  joint-removal evidence AND this phase's independent re-derivation (`ORIGINAL_VS_REDUCED_COMPARISON.md`)
  -- now the most triangulated finding in the whole campaign (4 independent real-replay
  experiments across 2 phases, all agreeing).
- **vs. the 2 new candidate features**: adding either or both to B changes nothing in real
  detection on development pools (0W/11T/0L for C, D, and E vs. both A and B --
  `NEW_FEATURE_INCREMENTAL_VALUE.md`). Not promoted to independent validation themselves because
  they add no development-pool signal to validate.
- **vs. single-feature configs F/G**: both lose real detection relative to the pair on
  development pools (`SINGLE_FEATURE_ANALYSIS.md`) -- the pair is the minimal sufficient unit,
  not either half.
- **vs. retaining A**: B is simpler (2 features vs. 5), requires zero importance-weight
  assumption for removed features, ties A exactly on development pools, and is **non-inferior to
  A on 15 genuinely independent pools** under a pre-registered margin
  (`INDEPENDENT_VALIDATION_RESULTS.md`) -- with a nominally positive point estimate (+0.067 mean
  faults), not negative.

## What would have blocked this recommendation (and did not happen)

Per section 10's explicit instruction not to force a reduced configuration: if independent
validation had shown even one clear, non-noise loss pattern, or if the sample size could not
support a non-inferiority claim, this report would recommend Outcome E (inconclusive) or D
(retain A) instead. Neither occurred -- the independent result (3W/10T/2L, mean diff +0.067,
non-inferiority bound −0.185 clearing the −0.5 margin) is a genuine pass, not a borderline or
engineered one.

## Section 12 -- direct answers to all 12 Final Response questions

**1. Which of the seven State Features should we retain?**
`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` and `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`. Drop
`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`. Do not add either new
candidate feature at this time.

**2. Are the three potentially redundant original features safe to remove?**
Yes, on the evidence gathered across this campaign (two independent real-replay experiments in
Phase 5, reconfirmed by this phase's independently-derived selection engine, and consistent with
15 fresh independent pools showing no detection loss attributable to their absence).

**3. Are both retained original features necessary?**
Yes. `SINGLE_FEATURE_ANALYSIS.md`: `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` alone loses real detection on
1/11 development pools (and gains on a different 1/11 -- a real, non-zero trade-off, not a safe
substitute); `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` alone loses on 4/11, including one pool
dropping to zero detections entirely.

**4. Do the two newly developed features provide incremental value?**
No, not detectably, at the current (disclosed, arbitrary weight=1) configuration, across 11
development pools, on top of the 2-feature baseline (`NEW_FEATURE_INCREMENTAL_VALUE.md`). This is
not evidence they could never add value at a different weight or with a different formula
structure -- untested, out of this phase's frozen scope.

**5. Which subsets were evaluated using actual fault detection?**
The 11 mandatory/extra configs (A, B, C, D, E, F, G, H, EMPTY_CTD_ONLY, ALL_SEVEN) via real SUT
replay on all 11 development pools (`DEVELOPMENT_FAULT_DETECTION_RESULTS.md`), plus A and the
challenger (B) on 15 independent pools. The remaining ~117 of 128 subsets were evaluated only at
the score/selection level (`ALL_128_SUBSETS_ANALYSIS.md`) -- exhaustive real replay of all 128
subsets x 11 pools (1408 replays) was explicitly out of this phase's budget, consistent with
every prior phase's same scoping decision.

**6. What is the strongest development configuration?**
B (and, equivalently on development data, C/D/E/ALL_SEVEN, which all tie B and A exactly) --
all reach the maximum development-pool mean (3.818) achieved by any tested configuration. B is
preferred among this tied group for parsimony.

**7. How many fresh independent pools were completed?**
15, as pre-registered (within the brief's 10-20, preferably 15-20, range). Verified independent
of all 21 prior pools (0 overlap, 0 internal duplicates).

**8. Did the challenger preserve or improve actual fault detection?**
Preserved, and nominally improved: mean 3.733 vs. A's 3.667 on independent pools (+0.067), with
3 wins, 10 ties, 2 losses. Not statistically significant (p=1.0) -- read as "preserved" for any
confident claim, "possibly slightly improved" only as an unconfirmed point estimate.

**9. Was non-inferiority established, or does uncertainty remain?**
Non-inferiority was established under the pre-registered 0.5-fault margin (one-sided 95% lower
bound on the mean difference: −0.185, clearing −0.5). Genuine uncertainty remains about whether
the true difference is exactly zero, slightly positive, or slightly negative -- n=15 with 10 ties
has limited power to resolve that finer question, and this report does not claim to.

**10. What is the final recommended State Feature configuration?**
`{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}` (Outcome B), with
`hy3ProfileALogRankingFunction`, full 26-unit CTD, 50/50 weight, size 5, deterministic tie-break
-- otherwise identical to the already-validated Phase 4 winning configuration.

**11. Is any further State Feature investigation necessary?**
Not to act on this recommendation. Worth doing later, as genuinely separate future work: (a)
testing the 2 new candidate features at a higher importance weight than the disclosed arbitrary
1, since weight=1 may simply be too low for RELOANS' real (if modest) signal to matter; (b) a
full fault-level Shapley decomposition (never completed in this campaign, 352 replays); (c)
re-examining `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` specifically, since it was the one new
feature that did move selection on a few pools even at weight=1, unlike `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`
which never did.

**12. What limitations remain?**
(a) The non-inferiority conclusion rests on n=15 pools with a pre-registered but still
judgment-based margin (0.5); a different, larger study could tighten or weaken this conclusion.
(b) The 2 new features' weight assignment was an arbitrary, disclosed methodological choice, not
derived from data -- results about their "incremental value" are conditional on that choice. (c)
Exhaustive 128-subset real replay (1408 replays) was never run; conclusions about subsets outside
the 10 tested configs rest on score-level math only. (d) The three dropped features' redundancy
is established only for the specific 10-fault inventory and pool-generation process used
throughout this campaign -- not a claim of global irrelevance to any possible fault or future SUT
behavior.
