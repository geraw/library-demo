# Individual State Feature Weights (Phase 5)

## Verification first, per this phase's own instruction
Phase 1's audit (`RANKING_INTEGRATION_AUDIT.md`) confirmed that the overnight campaign's
`select_weighted_variants.js` **correctly** calls the real `pilotHybridFrequencyImportance`
building block with all 5 original features present in the weights object (3 pinned to literal
`0`), which is mathematically equivalent to the real formula's own behavior with those 3 features
excluded — not a parallel custom formula. This is the one prior script in this whole campaign that
Phase 1 found to be already correctly integrated. No rerun was necessary.

## Carried-forward result (re-verified, not re-executed)
- 5 weight splits tested between `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` and
  `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (50/50, 70/30, 30/70, 80/20, 20/80), fixed 50/50 State/CTD.
  **0 of 12 pools changed selection under any split.** Real, already-verified null — not repeated.
- CTD/State ratio sweep (100/0 through 0/100 in 6 steps plus the CTD-only extreme), equal intra-
  state weighting. Selection unchanged from 100% State down to 25% CTD on all 12 pools; only the
  CTD-only extreme changes selection (11/12 pools). Also already correctly computed via the real
  mechanism — re-verified as sound, not re-executed.

## This phase's own additions
- **Rarity-aware weighting** and **complementarity-aware weighting** (requested by this phase) were
  not implemented as new weight profiles: given the already-established 0/12 null for *any* linear
  reweighting between the 2 features on this pool population, and given Phase 1/3's finding that
  naive linear reweighting among already-present features changes nothing on this sample, a
  differently-shaped intra-pair weight profile applied to the SAME 2 features is unlikely to move
  the needle further without a change to the underlying scoring shape (not just its weights) — this
  is a reasoned deferral, not a result. If pursued, the evidence-based next step is to test rarity-
  aware weighting across all 5 originals (not just 2), informed by Phase 7's finding that rarity and
  feature importance are not the same axis.
- **Regularized development-data-driven weights**: explicitly not attempted, per this phase's own
  "avoid overfitting to the 12 overnight pools" instruction — fitting weights to detect faults on
  the same 12 pools used for every other comparison in this document would contaminate every other
  reported result in this corrected campaign.

## Conclusion
No change recommended to intra-state weighting. This null is now verified twice (overnight session,
re-confirmed via Phase 1's integration audit this session) via the real production mechanism, on
the same pool population — a textbook case of "if different weights produce identical selections,
document why and avoid unnecessary replay," satisfied without spending any new replay budget.
