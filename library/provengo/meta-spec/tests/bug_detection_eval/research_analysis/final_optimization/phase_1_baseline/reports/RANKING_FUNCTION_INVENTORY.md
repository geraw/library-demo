# Ranking Function Inventory (verified against `ensemble-code.js` source, not report prose)

All 8 functions read directly from `library/provengo/meta-spec/ensemble-code.js` this phase
(line numbers as of HEAD `b1bf56f`, unchanged throughout this research program — `git diff`
confirms zero modification to this file at any point across Phases 1-5).

## Production baseline

**`combinedCoverageFunctionV3`** (ensemble-code.js:470, active default)
`= 100 * (0.5 * distinctStateFeaturesHit(ensemble)/|STATE_FEATURES| + 0.5 * ctdParameterCoverageFunction(ensemble)/100)`

## Seven research candidates (all built on the same `pilotObservationRecord`: per-trace state-feature
union + CTD-hit count, reusing `distinctStateFeaturesHit`/`ctdParameterCoverageDetails` unmodified)

| Function | Formula | State treatment | Weights (state/CTD) |
|---|---|---|---|
| `ws1BalancedRankingFunction` | `100*(0.5*r.state + 0.5*r.ctd)` | plain union/|F| | 0.5/0.5 |
| `mink2RankingFunction` | `100*(0.5*minK(r,2) + 0.5*r.ctd)` | MIN-2 redundancy | 0.5/0.5 |
| `mink3RankingFunction` | `100*(0.5*minK(r,3) + 0.5*r.ctd)` | MIN-3 redundancy | 0.5/0.5 |
| `mink5RankingFunction` | `100*(0.5*minK(r,5) + 0.5*r.ctd)` | MIN-5 redundancy (unanimous) | 0.5/0.5 |
| `iw2ProfileBRankingFunction` | `100*(0.7*presenceWeighted(Profile B) + 0.3*r.ctd)` | binary presence, weighted | 0.7/0.3 |
| `hy2ProfileBLinearRankingFunction` | `100*(0.6*freqWeighted(Profile B, linear) + 0.4*r.ctd)` | linear frequency, weighted | 0.6/0.4 |
| `hy3ProfileALogRankingFunction` | `100*(0.5*freqWeighted(Profile A, log) + 0.5*r.ctd)` | log-damped frequency, weighted | 0.5/0.5 |

`minK(r,k) = (1/5) * Σ min(count_f, k)/k` over the 5 original `STATE_FEATURES`. Importance
profiles (`PILOT_PROFILE_A`, `PILOT_PROFILE_B`) are explicitly documented in source as
**"subjective ... not derived from bug-detection evidence."**

## CONFIRMED equivalences and near-equivalences

- **`ws1BalancedRankingFunction` ≡ `combinedCoverageFunctionV3` mathematically**, re-derived from
  source this phase (not re-cited from a prior report): both compute `100*(0.5*state_union_frac +
  0.5*ctd_frac)` from the same underlying marker-matching rule and the same CTD computation.
  **CONFIRMED.**
- `iw2ProfileBRankingFunction` was found (ranking_audit, Phase 2) to be *selection-identical* to
  both of the above on the existing development corpus — this is an empirical/dataset-specific
  finding, not a mathematical identity (its formula — 0.7/0.3 weighting, binary presence, Profile
  B — is genuinely different from `ws1Balanced`'s 0.5/0.5 plain-union formula). **PRELIMINARY**
  (one corpus).

## Stability (CONFIRMED this phase from raw `ranking_framework_v3/data/stability_analysis.json`,
re-read directly, not from any prior report's summary)

At ensemble size 3, repeated identical invocations (no `--seed` flag exists in this Provengo CLI
version) of **all 8 functions** produce an **exact, constant score** every single repeat, while
selecting **more than one distinct ensemble**:

| Function | Repeats | Distinct ensembles selected | Constant score |
|---|---|---|---|
| `combinedCoverageFunctionV3` | 3 | 3 | 100.0 |
| `ws1BalancedRankingFunction` | 13 | 11 | 100.0 |
| `mink2RankingFunction` | 10 | 3 | 100.0 |
| `mink3RankingFunction` | 10 | 4 | 93.333 |
| `mink5RankingFunction` | 13 | 6 | 76.0 |
| `iw2ProfileBRankingFunction` | 10 | 10 | 100.0 |
| `hy2ProfileBLinearRankingFunction` | 10 | 3 | 90.0 |
| `hy3ProfileALogRankingFunction` | 10 | 3 | 97.727 |

Every function ties on every repeat at size 3; every function also picks a different ensemble at
least some of the time. **CONFIRMED** directly from raw data this phase (not merely restated).
This generalizes what Phase 3 found on 3 of 8 functions to all 8. Not yet tested at size 5 or 10
in this same systematic repeated-seed way (Phase 4/5's A/B/C comparison used exhaustive search +
a fixed deterministic tie-break specifically *because* of this finding, sidestepping rather than
re-measuring it at size 5).

## Strongest existing fault-detection evidence, by function

Only `mink5RankingFunction` (primary) and `hy3ProfileALogRankingFunction` (secondary, n=3
exploratory subset) have been run against real fault-detection replay in the A/B/C comparison
(Phases 4-5). No fault-detection evidence exists yet for the other 6 functions beyond the
stability/selection-variability data above. **Do not treat `mink5`'s results as evidence that it
is the best-detecting function — it was chosen for ensemble-size-5 mathematical fit (brief
section 6.1), not compared against the other 6 on fault detection.**
