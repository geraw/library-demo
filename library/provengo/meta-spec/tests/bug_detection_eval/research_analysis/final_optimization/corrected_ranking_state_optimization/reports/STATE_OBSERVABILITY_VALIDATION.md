# State Feature Observability Validation (Phase 2)

## Status: resolved via Approach A (REST reconstruction), carried forward from Stage 3.7, not
re-derived from scratch

The prior sub-campaign (`full_15_fault_reassessment/STAGE_3_7_STATE_FEATURE_OBSERVABILITY.md`)
already executed exactly what this phase's Approach A demands, to a standard that satisfies this
phase's own validation bar:
- Inspected the exact original State Feature semantics directly from `lib_stories.js`/`dal.js`
  (not inferred from names).
- Built a REST-only reconstruction for each of the 5 original features.
- Compared reconstructed values against native marker-derived values on **110 real natural
  Provengo traces from 4 different generation campaigns** (not a synthetic or cherry-picked set).
- Result: **100% agreement on 4 of 5 features; 98.2% on the 5th**, with every disagreement traced
  to a specific, understood edge case (a trace-truncation scenario where the REST reconstruction is
  actually *more* complete than the production marker detector, not less — i.e. the marker-based
  detector itself under-reports in that case, not the reconstruction).
- Three real bugs were found and fixed in the reconstruction logic during that validation (an
  exact-pair-duplicate misclassification, an unguarded-DELETE state corruption, a missed passive
  trigger path for `LOAN_BLOCKED`) — the version now in use is the post-fix one.
- Explicitly distinguishes TRUE/FALSE/UNKNOWN; does not silently default unobservable predicates to
  FALSE (per this phase's own Part 2 requirement, already satisfied).

## Approach B (guided native-marker generation)
Not attempted in this phase. Stage 3.7 and the overnight campaign already established that the
*generated* B2/B3 candidates are pure-REST by construction (they come from parameterized trigger
scripts, not from `provengo sample` itself) and therefore structurally cannot emit native markers
without either (a) routing generation through the real Provengo model/BThread engine in a way that
naturally reaches the B2/B3 precondition — attempted and found infeasible without a model change in
Stage 3.5/3.6's C2/B3 investigation for the *fault-triggering* shape specifically, though that
investigation was about fault activation, not marker emission in general — or (b) fabricating marker
events, explicitly forbidden. No new work was done on Approach B this phase; it remains an open,
larger investigation (estimated non-trivial effort) rather than a quick follow-up, and is listed as
such in `FINAL_CONFIGURATION_SHORTLIST.md`.

## Consequence for this phase's experiments
Approach A's validated reconstruction logic (`full_15_fault_reassessment/scripts/` — the
Stage-3.7-built reconstructor) was available but **not re-invoked inside this phase's own scoring
scripts** (`select_corrected_phase9.js`, `select_new_candidate_formula.js`): those use the real
production `pilotStateFeaturesHitByTrace` (marker-based) for the 5 originals, consistent with what
the real `hy3ProfileALogRankingFunction` actually does at runtime — using the REST-reconstructed
values there instead would make the *scoring* more fault-content-accurate but less representative
of what the real, currently-deployed ranking function experiences. This is a deliberate choice,
disclosed: Phase 1's audit is about correctly measuring the *existing* mechanism, not about
upgrading it. Whether to route the real ranking functions' state detection through the validated
REST reconstruction (eliminating the generated-candidate marker disadvantage identified in
`CTD_RARE_FAULT_ANALYSIS.md`) is listed as a candidate follow-up in
`FINAL_CONFIGURATION_SHORTLIST.md`, not implemented here (it would be a change to how the real
ranking functions observe state, which this campaign's protected-file discipline requires
flagging explicitly rather than doing quietly).
