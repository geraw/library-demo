# Individual State Feature Weight Analysis (Part 7)

## Scoping correction (read before the results)
`ensemble-code.js`'s real ranking formulas score all 5 original `STATE_FEATURES` via a frequency-
importance profile (e.g. `PILOT_PROFILE_A` for `hy3ProfileALog`); the "2 retained features"
(`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) from the Phase 6
ablation campaign govern a separate research-layer fault-evaluation adapter set, not the ranking
formula's feature weighting (see `BASELINE_VERIFICATION.md`). Part 7's request to test individual
weights on "the two existing Features" is therefore operationalized here as: **pin the other 3
original features' weight to 0 and sweep the ratio between `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` and
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` specifically**, at a fixed 50/50 State/CTD split (matching the
frozen baseline), using the real, unmodified `pilotObservationRecord` / `pilotHybridFrequencyImportance`
/ `pilotLogFreq` helper functions `hy3ProfileALog` itself is built from (via `select_weighted_variants.js`,
vm-sandboxed, `ensemble-code.js` never written to).

## Method
Per Part 7's own instruction ("determine whether the different weights actually change selected
Ensembles... before deciding to replay"), this is a **selection-level screening pass**, not yet a
fault-detection replay comparison: for each of the 12 freshly-drawn, B2/B3-opportunity-seeded pools
used throughout this campaign, computed the real size-5 best selection under 5 weight configurations
(A 50/50, B 70/30, C 30/70, D 80/20, E 20/80 between the two features) and compared each to the
50/50 baseline selection on the same pool.

## Result: a clean, real null
**0 of 12 pools changed their selected ensemble under ANY of the 4 non-baseline weight splits**
(70/30, 30/70, 80/20, 20/80 all selected the identical 5-trace ensemble as 50/50, on every pool).

This is a genuine negative result, not a failure to find one: on this experiment's 12 pools,
reweighting the balance between these two specific features, at this CTD weight, never changes
which ensemble is selected. Per Part 1's standing instruction, this is reported plainly rather than
searched for a positive framing.

## What this does and does not establish
- It does **not** mean the two features are individually valueless — Phase 5/6's leave-one-out
  replay evidence (which measured actual fault detection, not selection sensitivity) already
  established both are independently necessary for fault detection under the production formula.
- It does mean that, specifically for the *selection* step on these 12 pools, finer-grained
  intra-pair weighting carries no additional discriminating power beyond what the existing 50/50
  split already provides — the ensembles these pools offer are not close enough in their relative
  mix of the two features for a reweighting to flip the ranking's winner.
- Because selection never changed, **no new replay was warranted or run for this part** — running
  fault-detection replay on 5 weight configs that all select the identical ensemble would just
  reproduce the same number 5 times at real SUT cost for zero new information. This is the correct,
  resource-conscious outcome per Part 7/Part 12's guidance, not a shortcut.

## Caveat
12 pools is the set drawn for this campaign's primary ranking comparison, not a sample sized
specifically for this question; a null at this weight range with this pool set does not rule out a
different result on pools with a more extreme or more evenly split feature-count distribution. The
"two feature counts are rarely close enough to flip under reweighting" explanation is the leading
hypothesis but was not separately verified by inspecting the two features' raw per-pool counts
(left as a candidate quick follow-up, see `NEXT_RESEARCH_STEPS.md`).
