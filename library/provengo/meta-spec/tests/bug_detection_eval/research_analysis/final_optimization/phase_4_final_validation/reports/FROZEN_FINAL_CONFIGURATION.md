# Frozen Final Configuration

Machine-readable file: `data/frozen_config.json` (sha256 of the final version:
`e77ad5d47f002dd19ac624c1230d30d7f34cada9bbda3d51aae0b6c006261b0b`, recorded in
`data/frozen_config.sha256.txt` alongside an earlier intermediate hash kept for the audit trail).
Frozen at `2026-11-29T21:45:42Z`, model revision `b1bf56f`, branch `ranking-framework-improvements`.

One field was revised after the initial freeze (`unmapped_id_error_policy`) -- documented here for
transparency. That revision happened strictly before any Phase-4 pool was generated or any
Phase-4 outcome was observed (it was informed only by re-testing against already-published Phase 3
historical data), so it does not violate the "do not modify after seeing validation outcomes" rule
this phase exists to enforce. See `data/frozen_config.json`'s own `unmapped_id_error_policy` field
for the full reasoning: a candidate pre-filter (`src/trace_validity_filter.py`) was built and
tested, found to correctly catch the confirmed BOOK3-type violation but also flag additional
HOLD-type references that cannot be confidently distinguished from legitimate behavior without
more schema verification than this phase has time to do safely -- so it was rejected in favor of
the brief's own explicit fallback (retain explicit REPLAY_ERROR status).

## Winner (frozen, not changed regardless of this phase's outcome)

- **Ranking function**: `hy3ProfileALogRankingFunction`
- **State features**: Approach A, the 5 original `STATE_FEATURES`
- **CTD**: full original 26-unit CTD, unmodified
- **State/CTD weight**: 50/50 (the function's own native split)
- **Ensemble size**: 5 -- verified from Phase 3's own `FROZEN_VALIDATION_PROTOCOL.md` draft and
  `WEIGHT_OPTIMIZATION_RESULTS.md`/`CTD_CONTRIBUTION_ANALYSIS.md` (all state size=5 throughout;
  re-confirmed directly from Phase 3's source, not merely assumed from other phases' convention).
- **Tie-breaking**: deterministic, lowest lexicographic trace-index tuple among exact (1e-12) ties
- **Source**: unmodified `ensemble-code.js`, called directly via a vm sandbox
  (`select_all_functions.js`, reused from Phase 2 of this campaign) -- no reimplementation gap.

## Runner-up (frozen)

`hy2ProfileBLinearRankingFunction`, Approach A, 60/40 native weight, same tie-break, same size.

## Production reference (frozen, unmodified)

`combinedCoverageFunctionV3` -- the real production ranking function, unmodified.

## Random baseline (included per every prior phase's practice)

Deterministic, pool-id-seeded uniform random size-5 subset (`src/select_random_baseline.js`).

## Fault inventory

10 faults computed by the reused, unmodified adapters: B1, F1, F6, F2, F5, F3, F4, C1, C3, B2.
**Primary metric uses 9 of these** (excludes C1, which has shown `NOT_APPLICABLE` on every
ensemble examined across all phases to date -- re-verified fresh on this phase's own pools before
being relied upon, see `FINAL_WINNER_VALIDATION.md`). C1's status is still recorded and reported,
just not counted in the primary distinct-fault metric's denominator.

## Candidate generation

`provengo.bat --batch-mode sample --overwrite --size 10 --max-length 80 -o <path> .` -- identical
command used by every prior phase this session; no `--seed` flag exists in this CLI version.

## Statistical plan (decided before any fresh pool was generated)

- Unit of analysis: the pool (paired across methods within each pool).
- Primary comparison: winner vs. runner-up.
- Secondary: winner vs. production.
- Tertiary: winner vs. random.
- Stopping rule: fixed at the pre-registered 10 pools; no early stopping, no extension.

## Secondary tracks (frozen before generation, cannot redefine the winner)

- **CTD-weight sensitivity**: winner only, pools 0-4, state weight in {25%, 50% (reused from
  primary), 100%}.
- **Ensemble-size-3**: winner/runner-up/production, pools 0-4.
- **Ensemble-size-10**: declared degenerate and not run -- pools contain exactly 10 traces, so a
  size-10 selection is the entire pool with zero selection freedom (`C(10,10)=1`); every method
  necessarily selects the identical ensemble. This is the brief's own explicitly-permitted outcome.
