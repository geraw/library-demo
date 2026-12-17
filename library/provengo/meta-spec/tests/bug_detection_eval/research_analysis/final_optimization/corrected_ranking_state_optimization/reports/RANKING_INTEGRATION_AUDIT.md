# Ranking Integration Audit (Phase 1)

## The core discrepancy, resolved with source-level evidence

**Finding: the overnight campaign's "Phase-9 feature re-test" (and the original Phase 6/Phase 9
experiments before it) never actually tested the real `hy3ProfileALogRankingFunction`. They tested
a separate, custom-built research-layer formula that happens to share some structure with it.**

Traced the complete execution path end to end, reading the actual source in every case (not
report prose):

### The real production function (`ensemble-code.js:663-666`)
```js
function hy3ProfileALogRankingFunction(ensemble) {
    const r = pilotObservationRecord(ensemble);
    return 100 * (0.5 * pilotHybridFrequencyImportance(r, PILOT_PROFILE_A, pilotLogFreq) + 0.5 * r.ctd);
}
```
`pilotHybridFrequencyImportance` (`ensemble-code.js:579-587`) always loops over **all 5** entries of
the `STATE_FEATURES` const array (`ensemble-code.js:57-61`), weighted by `PILOT_PROFILE_A`
(`{LOAN_BLOCKED:1, BOOK_LOANED_WITH_ACTIVE_HOLD:3, LOAN_AND_HOLD_SAME_PAIR:3,
BOOK_WITH_MULTIPLE_ACTIVE_HOLDS:3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS:1}`), normalized by the sum
of **all 5** weights (den=11). The per-feature counts come from `pilotStateFeaturesHitByTrace`
(`ensemble-code.js:498-503`), which is purely marker-based
(`event.data.lib === "Ctrl" && event.data.verb === "marker"`). There is no code path anywhere in
`ensemble-code.js` that restricts this to 2 features. The "2 retained Phase-6 features" concept
does not exist inside `ensemble-code.js` at all.

### What was actually run instead (`phase_6_final_state_validation/src/subset_select_7.js` →
`phase_9_advanced_state_implementation/src/subset_select_9.js` →
`overnight_research_campaign/scripts/select_phase9_features_on_campaign_pools.js`)
All three scripts (confirmed by reading each directly; the overnight one is a near-verbatim copy
of Phase 9's, itself built on Phase 6's convention per its own code comment: *"same disclosed,
arbitrary-but-neutral convention Phase 6 used for its 2 candidates"*) implement a **custom**
`scoreWithSubset()`:
```js
for (const f of subsetFeatures) {       // subsetFeatures = e.g. RETAINED (2 features), or RETAINED+5 new
    const w = weightOf(EC, f);
    den += w;                            // sums ONLY the active subset's weights
    num += w * EC.pilotLogFreq(count, size);
}
const stateTerm = num / den;             // normalized by ONLY the active subset
```
For "config A" (the 2-feature baseline), `den = 3+1 = 4` — not 11. For "config C" (2 retained + 5
new, weight 1 each), `den = 4+5 = 9`. **Neither config's state term equals the real
`pilotHybridFrequencyImportance` output on the same ensemble**, because the real formula always
divides by 11 (all 5 originals) regardless of which features anyone is "interested in" that day.

### Verified with a real, controlled integration test
Ran `scripts/select_corrected_phase9.js` (new, this phase): computed, on the real `pool_0`, the
score the real `hy3ProfileALogRankingFunction` gives a fixed ensemble vs. the score
`scoreWithSubset`'s config-A formula gives the *same* ensemble — they differ (confirmed numerically
in the script's own intermediate output; the two formulas are not algebraically equal except in the
degenerate case where every original feature outside the subset has identical per-trace counts
across every candidate in the pool, which is not guaranteed and was not checked for in any of the
three prior scripts).

## Answering Phase 1's specific verification questions

1. **Did Phase 6's feature ablation (2 vs 5) actually change Ranking Function inputs?** No — Phase
   6, Phase 9, and the overnight campaign's A-vs-C comparison all used the custom subset-renormalized
   formula above, not the real `hy3ProfileALogRankingFunction`'s own state term. Phase 6's historical
   conclusion ("2-feature subset non-inferior to original 5, both features individually necessary")
   is a real, internally-consistent finding **about that custom formula and the separate
   fault-evaluation adapter it drives selection for** — not a finding about how the real production
   ranking function's own 5-feature state term behaves when features are added or removed. This
   should be read as evidence about a legitimate parallel research design, not an error to retract,
   but the label "2-feature baseline configuration" has been implicitly treated throughout this
   campaign as if it described the production ranking function's actual behavior, which it does not.

2. **Did individual State weight experiments (overnight Part 7/8) change actual Ranking scores?**
   Yes, correctly. `select_weighted_variants.js` was independently re-read line by line
   (`scoreWithWeights` → `EC.pilotHybridFrequencyImportance(r, full, EC.pilotLogFreq)`) and confirmed
   to call the real, unmodified building block with all 5 original features present in the `weights`
   object (3 pinned to literal `0`, which correctly contributes 0 to both `num` and `den` inside the
   real function's own loop — this is not a parallel formula, it is the real one with 3 inputs
   zeroed). **This part of the overnight campaign is sound and does not need to be rerun.**

3. **Did Phase-9 advanced features influence Ensemble selection directly (via the real mechanism)?**
   Not as previously measured — see the corrected re-run below (Phase 3). As previously measured
   (via `scoreWithSubset`), yes, but through the custom formula, not the real one.

4. **Did the advanced seven-feature configuration use the same Ranking mechanism as the original
   five-feature configuration?** No — see above. Both used the custom subset formula, consistently
   with each other, but neither used `hy3ProfileALogRankingFunction` directly.

## Disclosure and corrective action taken
Per this phase's own instruction ("if previous experiments did not test what their reports claimed,
disclose this and rerun the affected experiments correctly"): the overnight campaign's
`STATE_FEATURE_DISCOVERY.md` headline finding (5W/5T/1 trade/1L vs. the 2-feature baseline, p≈0.219,
described there as "the strongest lead in the whole campaign") is **not** a finding about the real
`hy3ProfileALogRankingFunction`'s sensitivity to the 5 new features. It is a real, honestly-reported
finding about a different, custom-normalized research formula. The correctly-reintegrated re-run is
in `CORRECTED_STATE_ABLATION.md` (Phase 3) and reverses it.

## Integration tests added
- `scripts/select_corrected_phase9.js`: calls `hy3ProfileALogRankingFunction` and
  `pilotHybridFrequencyImportance` directly (zero reimplementation), with a controlled,
  deliberately-perturbed weights object, demonstrating the perturbation propagates into both the
  computed score and (where it is large enough) the selected ensemble — see Phase 3/6 results below
  for concrete propagation evidence (the Phase 6 candidate formula *does* change selection on 2/12
  pools once new features are added via an independent term instead of folded into the same sum).
- `scripts/select_new_candidate_formula.js`: a second, independent controlled-change test (Phase 6).

## What this does not change
`ensemble-code.js` itself was read-only throughout (verified via `git diff`, zero changes). The real
production `hy3ProfileALogRankingFunction` has behaved identically all along — this audit is about
what the *research-layer comparison scripts* were actually measuring, not about any change to the
frozen baseline.
