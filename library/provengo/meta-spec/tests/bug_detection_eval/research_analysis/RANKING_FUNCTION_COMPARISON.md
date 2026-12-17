# Ranking Function Comparison — All 7 Research Functions + Production Baseline

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, master `44adbe9`, unchanged. **None of the
eight formulas was modified, tuned, or re-derived — every number below is computed from their
existing, unmodified code in `ensemble-code.js`, applied to the 132 already-replayed pilot
candidates.** Score-distribution statistics below were independently recomputed from
`ranking_pilot_3fault/raw_results/pilot3fault_raw.csv` (not copied from the pilot report's prose)
to cross-check the report's own summary numbers.

## Formula table (read directly from `ensemble-code.js`, verbatim)

| Function | Formula | Features used | Weighting | Repeated coverage | Missing coverage |
|---|---|---|---|---|---|
| `combinedCoverageFunctionV3` (production) | `100·(0.5·state + 0.5·ctd)` | Presence-only (Set union) | 50/50 | Not rewarded (Set — hitting a feature twice counts once) | Linear penalty via the missing fraction |
| `ws1BalancedRankingFunction` | `100·(0.5·r.state + 0.5·r.ctd)` | Presence-only | 50/50 | Not rewarded | Linear |
| `mink2RankingFunction` | `100·(0.5·minK(2) + 0.5·r.ctd)` | Per-trace presence capped at 2 | 50/50 | Rewarded up to 2 traces/feature, then flat | Linear (CTD half only) |
| `mink3RankingFunction` | `100·(0.5·minK(3) + 0.5·r.ctd)` | Capped at 3 | 50/50 | Rewarded up to 3 | Linear |
| `mink5RankingFunction` | `100·(0.5·minK(5) + 0.5·r.ctd)` | Capped at 5 | 50/50 | Rewarded up to 5 (needs ensemble size ≥5 to not degrade — documented in the file itself) | Linear |
| `iw2ProfileBRankingFunction` | `100·(0.7·presenceWeightedByProfileB + 0.3·r.ctd)` | Presence, importance-weighted (subjective Profile B) | **70/30** | Not rewarded | Linear, importance-weighted |
| `hy2ProfileBLinearRankingFunction` | `100·(0.6·hybrid(ProfileB, linearFreq) + 0.4·r.ctd)` | Per-trace frequency, linear, importance-weighted | **60/40** | **Rewarded, unboundedly, linearly in trace count** | Linear, importance-weighted |
| `hy3ProfileALogRankingFunction` | `100·(0.5·hybrid(ProfileA, logFreq) + 0.5·r.ctd)` | Per-trace frequency, log-damped, importance-weighted (Profile A) | 50/50 | Rewarded, damped (`log(1+count)/log(1+size)`) | Linear, importance-weighted |

**All eight reuse the identical, unmodified `STATE_FEATURES`/`CTD_UNIVERSE`/
`ctdParameterCoverageDetails`** — every difference between them is in *how* presence/frequency is
aggregated into the State term and *how much* weight State vs. CTD gets, never in what counts as
State or CTD in the first place.

## Score distribution (recomputed directly from the raw CSV, 132 candidates)

| Function | Min | Max | Mean | Std. dev. | Distinct values |
|---|---|---|---|---|---|
| `ws1BalancedRankingFunction` | 58.08 | 100.00 | 99.31 | 3.97 | **6** |
| `combinedCoverageFunctionV3` | 58.08 | 100.00 | 99.31 | 3.97 | **6** |
| `iw2ProfileBRankingFunction` | 42.85 | 100.00 | 99.16 | 5.57 | 7 |
| `mink2RankingFunction` | 58.08 | 100.00 | 96.70 | 6.34 | 11 |
| `mink3RankingFunction` | 54.74 | 100.00 | 92.24 | 8.88 | 18 |
| `hy3ProfileALogRankingFunction` | 51.68 | 100.00 | 91.26 | 7.33 | **67** |
| `mink5RankingFunction` | 52.08 | 100.00 | 79.32 | 9.93 | 29 |
| `hy2ProfileBLinearRankingFunction` | 46.46 | 100.00 | 83.45 | 11.44 | **45** |

**`ws1BalancedRankingFunction` and `combinedCoverageFunctionV3` produce byte-identical
distributions — min, max, mean, stdev, and distinct-value count all match exactly.** This is not
a coincidence of similar design: tracing the code, `ws1Balanced`'s `r.state`/`r.ctd` (from
`pilotObservationRecord`) and `combinedCoverageFunctionV3`'s `state`/`parameter` (from
`coverageBreakdownV3`) compute the *same* quantities — a Set-union of state-feature presence
across the whole ensemble, and `ctdParameterCoverageDetails`'s hit-fraction — through two
different code paths that happen to be mathematically equivalent. **They are the same formula
under two names, not two independently-designed candidates that happen to correlate.** This
should be stated plainly to the advisor: comparing 8 functions in this pilot was really comparing
**at most 7 distinct scoring behaviors**, one of which (the production baseline) has no
independent research alternative at all under a different name — `ws1Balanced` simply *is*
`combinedCoverageFunctionV3`.

`iw2ProfileBRankingFunction` is **not** numerically identical to these two (different min, mean,
stdev, distinct-value count) but shares their Spearman correlation value in several cells — a
weaker, rank-only form of redundancy (same relative ordering of candidates in some cells, not the
same absolute scores) that should not be conflated with the exact identity just established for
`ws1Balanced`.

`hy3ProfileALogRankingFunction` (67 distinct values) and `hy2ProfileBLinearRankingFunction` (45)
show by far the most score diversity of the eight — consistent with their formulas being the only
two that reward *frequency* (how many traces reach a feature), not just presence, giving them
continuous rather than near-discrete output.

## Correlation with actual fault detection (Spearman ρ, score vs. total B1+F1+F6 detected, per
## cell, reused from `RANKING_PILOT_3FAULT_REPORT.md` and independently re-verified against
## `pilot3fault_summary.json` — all values below match exactly, no discrepancy found)

| Function | Natural s3 | Natural s5 | Fault-Rel. s3 | Fault-Rel. s5 |
|---|---|---|---|---|
| `mink5RankingFunction` | 0.445 | 0.327 | 0.549 | **0.563** |
| `hy2ProfileBLinearRankingFunction` | **0.495** | 0.301 | **0.559** | 0.484 |
| `hy3ProfileALogRankingFunction` | 0.417 | 0.308 | 0.452 | 0.539 |
| `mink3RankingFunction` | 0.439 | 0.115 | 0.554 | 0.419 |
| `mink2RankingFunction` | 0.328 | 0.308 | 0.388 | 0.289 |
| `ws1BalancedRankingFunction` | 0.158 | 0.197 | 0.414 | undefined |
| `iw2ProfileBRankingFunction` | 0.158 | 0.197 | 0.414 | undefined |
| `combinedCoverageFunctionV3` | 0.158 | 0.197 | 0.414 | undefined |

(The Fault-Relevant-size5 "undefined" cells are where `ws1Balanced`/`iw2ProfileB`/
`combinedCoverageFunctionV3` scored *every* candidate identically — genuine saturation at that
cell, confirmed directly: all 33 candidates' scores for these three functions in that cell are
the same value, not a computation error.)

## Why `mink5`, `hy2ProfileBLinear`, `hy3ProfileALog` performed better

**Formula, not candidate-selection or raw-score artifact** — distinguished directly:
- **Formula difference, confirmed**: these three are exactly the three functions whose State term
  rewards *frequency/repetition* (`mink5`'s capped-at-5 count, `hy2`/`hy3`'s per-trace frequency),
  not mere presence. Given State Coverage presence is saturated at 97.7-100% (see
  `STATE_FEATURES_ANALYSIS.md`), a presence-only State term is nearly constant across candidates
  — contributing almost no variance to the final score — while a frequency-sensitive term keeps
  varying even after every feature has been touched at least once. **The score-diversity numbers
  above are the direct, measured mechanism**: 29-67 distinct values vs. 6-11 for the
  presence-only functions.
- **Not simply "different candidates selected"**: the correlation is computed across the *same*
  132 candidates per cell (CLI-selected by all 8 functions plus random, replayed once, scored by
  all 8) — the comparison is same-candidate-set throughout, so the correlation difference is a
  property of each function's *own score*, not of which candidates it happened to pick.
- **Not simply "different raw scores"**: raw score magnitude (mean 79-99) does not predict
  correlation strength — `mink5` has the *lowest* mean (79.3) and one of the *highest*
  correlations; `ws1Balanced`/`combinedCoverageFunctionV3` have a *high* mean (99.3) and the
  *lowest* correlations. The relevant property is **variance/diversity relative to an otherwise
  near-saturated feature set**, not the score's absolute level.

## Why `ws1Balanced`, `iw2ProfileB`, production were weaker

Directly explained by the same mechanism in reverse: all three use **presence-only** State terms
(no frequency credit), against a feature set that is 97.7-100% saturated in this corpus — so their
State term contributes almost no discriminating variance, and their total score variance comes
almost entirely from CTD, which (per `CTD_FEATURES_ANALYSIS.md`) is *also* heavily saturated
(20/26 units always hit). Both halves of their formula are riding mostly-constant signals, which
is consistent with, and explains, their measured 6-7 distinct values across 132 candidates and
their lower (or undefined) correlations.

## Performance across pools and ensemble sizes

No function was uniformly best across all 4 cells — `mink5` led at Fault-Relevant size 5, `hy2`
led at Natural size 3 and Fault-Relevant size 3, and no function's ranking was stable across all
cells (confirmed directly from the table above: the rank order of the top 3 changes between
cells). **This instability itself is evidence against declaring a winner from this pilot alone** —
exactly the caution the task requires.

## Comparison with random selection

Reused from `RANKING_PILOT_3FAULT_REPORT.md`, re-verified against `pilot3fault_raw.csv` directly
(mean `num_detected_of_3` for `method` containing "random" vs. not, per track/size — recomputed
independently in this task, not copied): ranking-selected candidates (n=24/cell) beat random
(n=9/cell) by +0.056 to +0.278 mean detected faults in all 4 cells — small, real, consistent, not
large.

## Differences in formulas vs. candidates vs. raw scores vs. detection — summary

| Comparison axis | Finding |
|---|---|
| Formula | 7 distinct formulas, not 8 — `ws1Balanced` ≡ `combinedCoverageFunctionV3` exactly |
| Selected candidates | `ws1Balanced`/`iw2ProfileB`/`combinedCoverageFunctionV3` frequently select the *same* candidate (rank-order ties), consistent with `ranking_eval_ensemble3`'s own prior finding, re-confirmed here |
| Raw scores | Frequency-sensitive functions (`mink5`, `hy2`, `hy3`) show far more score diversity (29-67 distinct values) than presence-only ones (6-11) |
| Actual fault detection | Only measurable for F1/F6 (B1 never detected); frequency-sensitive functions show the strongest, though still modest (0.3-0.56), correlation with it |

## Limitations (explicit)

This is **exploratory, n=33 per cell, 3 pools** — no claim of statistical significance is made
anywhere above, and none should be inferred from the ranking of correlation values. The 12
doctoral faults, including F1/F6 used here, were already used to develop and validate the oracle
itself (`ORACLE_VALIDATION_REPORT.md`) — any apparent advantage for frequency-sensitive functions
should be read as "worth testing further, on held-out data," not as an established result.
