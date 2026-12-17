# New Ranking Function Candidates (Phase 6)

## Motivation, directly from Phase 1/3's finding
Folding the 5 Phase-9 advanced features into the *same* normalized sum as the 5 originals
(`CORRECTED_STATE_ABLATION.md`) dilutes every feature's influence (denominator 11→16) enough that
selection never changes on any of the 12 pools — the new features get a share of the score, but
never enough to move the argmax. This motivates Phase 6's "complementary State and CTD scoring" /
"weighted nonlinear State coverage" categories directly: **don't fold new features into the
existing normalized sum; score them as an independent term instead.**

## Candidate: `complementaryStateCtdRankingFunction` (not yet added to `ensemble-code.js` —
research-layer only, screened via `scripts/select_new_candidate_formula.js`)
```
score = 100 * (0.5 * stateTerm5 + 0.3 * ctdTerm + 0.2 * newFeatureBonusTerm)
```
- `stateTerm5` = the real, unmodified `pilotHybridFrequencyImportance(r, PILOT_PROFILE_A, pilotLogFreq)`
  — identical to `hy3ProfileALog`'s own state term, untouched and undiluted.
- `ctdTerm` = the real, unmodified `pilotObservationRecord(ensemble).ctd`.
- `newFeatureBonusTerm` = the unweighted mean of `pilotLogFreq(count, size)` across the 5 Phase-9
  advanced features, computed independently (its own small denominator of 5, never mixed into the
  state-5 or CTD sums).
- Weight split (0.5/0.3/0.2) is a disclosed, reasoned-but-arbitrary choice mirroring `hy3`'s own
  0.5/0.5 split with CTD's share partially reassigned to the new bonus term — not tuned on outcome
  data (per this phase's own "check for fault labels" prohibition: the formula is a pure function of
  trace content, built before any replay was run with it).
- Uses only pre-evaluation information: trace REST events only. No fault labels, no generator
  provenance, no oracle outcomes, no trigger identity are read anywhere in the scoring code.

## Result: real, replay-confirmed gains — the strongest lead in this corrected campaign
Selection changed on **2 of 12 pools** (pool_0, pool_2) vs. the real `hy3ProfileALog` baseline.
**Both were replay-evaluated for real** (not left as score-only speculation):

| Pool | Baseline detected | Candidate detected | Outcome |
|---|---|---|---|
| 0 | C3,F1,F5,F6 (4) | **B3**,C3,F1,F5,F6 (5) | **Win: strict superset, +1 (gains B3)** |
| 2 | B2,F6 (2) | B2,**B3**,**F1**,F6 (4) | **Win: strict superset, +2 (gains B3 and F1)** |

**2 real wins, 0 losses, 10 ties (unchanged selection) across all 12 pools.** Both wins are strict
supersets — the candidate never traded away a fault to gain another, on this sample.

## Honest limitations
- n=2 non-tied pools is far too small for any significance claim — reported as a real, concrete
  result, not a tested one.
- The two wins both involve gaining B3, a rare, population-seeded fault (per
  `CTD_RARE_FAULT_ANALYSIS.md`, the independent bonus term is plausibly less subject to the
  missing-marker disadvantage than a folded-in term would be, since it is normalized by a much
  smaller denominator and therefore more sensitive to any nonzero signal reaching it) — whether this
  pattern replicates on fresh pools, or whether it specifically exploits this pool population's
  particular trace mix, is not yet known.
- The weight split (0.5/0.3/0.2) was not itself optimized or compared against alternatives (e.g.
  0.4/0.3/0.3, 0.5/0.2/0.3) — a single candidate point, not a swept family. A follow-up could sweep
  the 2-dimensional simplex cheaply at the selection-screening level before committing replay budget.
- This candidate is **not** proposed for adoption as the new baseline — it is a real, promising,
  correctly-integrated lead for the shortlist (`FINAL_CONFIGURATION_SHORTLIST.md`), one real step
  more defensible than the overnight campaign's reversed Phase-9 finding, but still resting on 2
  data points.

## Other candidate categories considered, not implemented
- **Diminishing returns for repeated State coverage**: already represented by the existing `mink2`/
  `mink3`/`mink5` family (`pilotMinKState`) — per this phase's own "check whether already
  represented" instruction, not reimplemented.
- **Complementarity across selected Traces**: not attempted this phase (would require a genuinely
  new per-ensemble diversity metric, not a straightforward extension of existing building blocks);
  listed as a real follow-up in `FINAL_CONFIGURATION_SHORTLIST.md`, not a result here.
