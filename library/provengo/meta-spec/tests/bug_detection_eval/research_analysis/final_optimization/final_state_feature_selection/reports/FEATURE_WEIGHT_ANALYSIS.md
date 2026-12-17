# State Feature Weight Analysis (Section 8)

## Scope, per Section 8's own "do not perform unrestricted weight optimization" instruction

This section investigates whether weighting changes the VALUE conclusion for any subset already
identified as promising in `EXHAUSTIVE_SUBSET_ANALYSIS.md`/`INDIVIDUAL_FEATURE_CONTRIBUTION.md` —
it does not re-run a full weight sweep from scratch, reusing the prior campaign's real, already-run
sweep where it answers the same question.

## Reused result: equal vs. profile-based vs. unequal weighting between the 2 retained features

The immediately preceding overnight campaign already ran this exact comparison correctly (verified
sound by `corrected_ranking_state_optimization/RANKING_INTEGRATION_AUDIT.md`'s independent
line-by-line check of `select_weighted_variants.js` — the one script in that audit found to be
correctly integrated, not needing a rerun): 50/50, 70/30, 30/70, 80/20, 20/80 between
`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` and `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`, at fixed 50/50
State/CTD, real `pilotHybridFrequencyImportance` call. **Result: 0/12 pools changed selection under
any split.** Not rerun here — reusing a real, already-correctly-integrated finding, per this
section's own reuse discipline.

## New this campaign: does the `complementary` architecture's 0.5/0.3/0.2 weight split matter?

The prior campaign's `NEW_RANKING_FUNCTIONS.md` explicitly flagged this as swept-never: "the weight
split (0.5/0.3/0.2) was not itself optimized or compared against alternatives... a single candidate
point, not a swept family." This campaign's own `EXHAUSTIVE_SUBSET_ANALYSIS.md` sweep used the
SAME fixed 0.5/0.3/0.2 split throughout (Section 6 explicitly says "keep State/CTD weights and
unrelated parameters fixed within each comparison" and "do not compare incompatible architectures
as if the only difference were the feature subset" — varying both subset AND weight simultaneously
would violate that). **This campaign did not sweep the weight split either** — a real, disclosed
gap, not a result. Per Section 8's own "use a limited, justified search space... avoid overfitting
to the 12 overnight pools" instruction, and given the complementary architecture's only two real
replay-confirmed wins so far rest on n=2 (see `INDIVIDUAL_FEATURE_CONTRIBUTION.md`), sweeping its
weight split now — before more replay evidence exists on whether the *architecture itself* is worth
keeping — risks exactly the overfitting this section warns against. Deferred to
`FINAL_STATE_SELECTION_DECISION.md`'s "further investigation needed" list, not attempted here.

## Rarity-aware weighting: considered, not implemented

Section 8 asks whether a "previously weak" feature becomes useful under rarity-aware weighting.
The two rarest features on this population (`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`,
`ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT`, both 3.3% trace
frequency per `STATE_FREQUENCY_AND_SATURATION.md`) are exactly the two with the clearest
*independent* (non-weighting) elimination/retention evidence already: the first has a real-replay
zero-value finding (Phase 6) and this campaign's own leave-one-out found 0/12 sensitivity under
either architecture (`INDIVIDUAL_FEATURE_CONTRIBUTION.md`); the second is the one feature this
campaign's own `lib_stories.js:74-86` comment-grounded reasoning (`STATE_SEMANTIC_ANALYSIS.md`)
most strongly supports keeping regardless of frequency. Up-weighting either by rarity would not
change either conclusion on the evidence already in hand — not tested numerically, but the
qualitative case for "rarity-aware weighting would not reverse either decision" is grounded in real
evidence already gathered this campaign, not asserted from nothing.

## Separating selection from weight-optimization conclusions, per Section 8's explicit instruction

No feature's final classification in `FINAL_STATE_SELECTION_DECISION.md` rests on an assumption
about weighting that was not actually tested. Where weighting was tested (the 2-retained-feature
sweep), the result (0/12, null) is reported as exactly that — a null under THIS weight range on
THESE 12 pools, not a proof that weighting can never matter (the original campaign's own caveat,
carried forward unchanged: "a different result on pools with a more extreme feature-count
distribution" remains untested).
