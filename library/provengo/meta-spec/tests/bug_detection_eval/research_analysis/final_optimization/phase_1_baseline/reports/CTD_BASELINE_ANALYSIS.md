# CTD Baseline Analysis

## Universe (verified against `ensemble-code.js` source this phase)

`CTD_UNIVERSE_SIZE = 26`, built from `CTD_FEASIBLE_COMBINATIONS_BY_ACTION` across 8 actions
(createBook, createUser, createLoan[6 combos], createHold[6], deleteBook[3], deleteUser[3],
deleteHold[3], deleteLoan[3]). Classification distinguishes VALID / VALID_NONEXISTENT / DELETED
per parameter, read from the submitted request (method+URL+body/parameters), never from the SUT's
response — unchanged throughout this entire research program (`git diff` on `ensemble-code.js`:
empty, every phase).

## Is CTD currently informative enough to distinguish candidates?

Per the prior ranking-function audit (Phase 2/`ranking_audit/`): **in practice, behaves like
roughly 4-5 informative units wearing a 26-unit label** — most of the 26 feasible combinations
are either trivially easy to hit (createBook/createUser's single VALID case) or require
specific deletion/nonexistence sequences that natural sampling rarely produces. This phase did
not re-derive that figure from scratch (out of scope — no new CTD analysis was requested), but it
is consistent with what this phase independently observed: in the Phase 4/5 A/B/C comparison,
**CTD saturates to a constant 1.0 (26/26) in several pools** (e.g. Phase 4 pool_0, where A and C
select the identical ensemble at full CTD saturation — see
`PHASE_4_5_EVIDENCE_RECONSTRUCTION.md`). **PRELIMINARY** carry-forward of a Phase 2 finding,
consistent with new data, not independently re-derived in full this phase.

## Does CTD add information beyond State Features?

**CONFIRMED structurally independent by construction**, re-verified directly from source this
phase (`ctd_term(per_trace_ctd, universe_size)` in both `ranking_framework_v4/src/
select_ensemble.py` and `ranking_framework_v5/src/select_ensemble_hy3.py` takes exactly two
arguments, no `features`/`weights` parameter — there is no code path through which the state
feature configuration (A/B/C) could reach the CTD computation). This means CTD's informativeness
relative to State is a question about the *real model's* behavior, not about any confound in how
these are combined — the two terms are genuinely orthogonal inputs to the ranking formula.

## Missing/weak categories

Not re-investigated this phase (brief for this phase does not ask for a new CTD audit; the
relevant missing-category discussion — e.g. ID-reuse-after-delete — was already covered in
Phase 2/`ranking_audit/RANKING_IMPLEMENTATION_AUDIT.md` and not revisited here). **UNKNOWN**
whether anything has changed since that audit; no evidence contradicts it.

## Recommendation for Phase 2 (of this final-optimization sequence)

Do not touch CTD definitions yet. The data gathered so far does not show CTD actively harming
anything (it is held correctly constant across A/B/C, per the confirmed independence above) — the
open question is whether its 26-unit nominal size is misleading researchers (not code) about how
much information it actually contributes, which is a reporting/interpretation issue, not an
implementation bug. **HYPOTHESIS**: a future phase could usefully measure, from the *existing*
Phase 4/5 pools (no new SUT replay needed), how many of the 26 units are ever hit across all 11
pools combined — this is cheap, read-only, and would directly answer "is CTD discriminative at
the sample sizes we can actually afford," without requiring any new experiment.
