# Independent Validation Protocol (Phase 9) — PRE-REGISTERED, NOT YET EXECUTED

## Status
This protocol is a design-only deliverable. **No confirmatory data collection was performed in this
phase.** Per this phase's own explicit allowance ("if methodological blockers remain unresolved,
continue useful development experiments but do not label them confirmatory evidence"): the one
candidate strong enough to be worth confirming (`complementaryStateCtdRankingFunction`) only exists
as of this same session's Phase 6 work, rests on 2 data points, and has not yet had its own weight
split swept (`FINAL_CONFIGURATION_SHORTLIST.md` item 2) — running an expensive confirmatory campaign
on an unswept, 2-data-point candidate before that cheap screening step would waste replay budget
and risks needing a second confirmatory run anyway once the split is tuned. This protocol is
written so that it can be executed as soon as that prerequisite is done.

## Shortlist to include
1. **Original historical baseline**: `combinedCoverageFunctionV3` (Production).
2. **Strongest corrected State configuration**: the real, unmodified `hy3ProfileALogRankingFunction`
   (the frozen current baseline — Phase 1/3 found no state-feature change beats it defensibly).
3. **Strongest Ranking Function**: `mink3RankingFunction` (cleanest non-tied record vs. Production
   and hy3 in this corrected campaign, `RANKING_FUNCTION_COMPARISON.md`).
4. **Strongest combined configuration**: `complementaryStateCtdRankingFunction` (Phase 6), *after*
   its weight-split screening step.

## Pre-registered parameters (to be frozen with a timestamp+hash before any fresh pool is drawn)
- **Exact formulas**: the 4 functions above, exact source as of this report's git state (hash of
  `ensemble-code.js` plus the new candidate's script, both currently byte-identical/unmodified to
  what this report cites).
- **State Features and weights**: as each function's own formula defines them (not independently
  varied in this confirmatory round — that was this campaign's development-phase work, not
  confirmatory).
- **CTD configuration**: full 26-unit universe, unchanged.
- **Sampling regime**: a genuinely fresh population, independent seed, same Stage-3.7-validated
  10%-per-family B2/B3 generator-seeding ratio (not re-derived here — re-validate the ratio's
  real occurrence rate on the new draw before trusting it, per Stage 3.7's own discipline).
- **Ensemble size**: 5 (frozen since Phase 4).
- **Primary endpoint**: distinct real faults detected per ensemble (14-fault inventory; C2 excluded,
  `NOT_APPLICABLE` everywhere, never a miss).
- **Minimum practically meaningful effect**: not yet set numerically — see sample-size justification
  below; this protocol defers the exact margin to be set once the Phase-6 candidate's weight-split
  screening (prerequisite) gives a less noisy first-estimate effect size to size against.
- **Sample size justification**: NOT yet computed to a specific number. The brief's own instruction
  ("do not assume 20 pools are sufficient; justify using observed paired effect sizes and
  uncertainty") cannot be honestly satisfied yet — the only observed effect size available
  (2 wins / 0 losses / 10 ties out of 12) is too small and too population-confounded
  (`SAMPLING_INDEPENDENCE_ANALYSIS.md`) to extrapolate a defensible power calculation from. This is
  disclosed as an open gap, not filled with a placeholder number.
- **Statistical tests**: sign test on non-tied pairs, as used throughout this corrected campaign;
  Wilcoxon signed-rank as a secondary test if the eventual sample size and effect distribution
  support it (not decided yet).
- **Multiple-comparison handling**: 3 pairwise comparisons against the baseline (Production, mink3,
  complementary-candidate) — a Bonferroni-corrected alpha of 0.05/3 ≈ 0.0167 per comparison is the
  provisional plan, to be fixed before data collection, not after.
- **Stopping rule**: collect the full pre-registered pool count in one batch; no interim looks, no
  early stopping on a favorable interim result (per this campaign's standing discipline).

## What is explicitly NOT done
No fresh pools generated. No new replay beyond this phase's own 2 confirmatory-development replays
(already folded into `NEW_RANKING_FUNCTIONS.md`, explicitly labeled development evidence, not
confirmatory). `INDEPENDENT_VALIDATION_RESULTS.md` is correspondingly not produced with results —
see that file for the explicit statement of why.
