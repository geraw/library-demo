# Ranking Comparison Report

All numbers from `results/ranking_comparison_result.json`, computed by `src/ranking_comparison.js`
over the 22 natural-track ensembles (8 ranking methods + 3 fixed-seed random baselines, sizes 3
and 5), the same fresh 10-trace pool for every method. This report covers **selection/coverage
behavior only** — actual fault detection is in `REAL_FAULT_DETECTION_RESULTS.md`; nothing here
assumes coverage implies detection.

## Full table

| Size | Method | Random? | Selected indices | Tool-reported rank | Gen. time (s) | 7-feat. config-D coverage | Binary (exp#1) | Repetition-sensitive (exp#2) | MIN-2 (exp#3) | Interaction-aware (exp#4) |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | combinedCoverageFunctionV3 (production) | no | [6,4,8] | 100.000 | 85 | 0.857 | 85.7 | 57.1 | 64.3 | 61.9 |
| 3 | ws1BalancedRankingFunction | no | [6,2,7] | 100.000 | 67 | 0.857 | 85.7 | 71.4 | 85.7 | 71.4 |
| 3 | mink2RankingFunction | no | [6,2,8] | 100.000 | 73 | 0.857 | 85.7 | 71.4 | 85.7 | 71.4 |
| 3 | mink3RankingFunction | no | [0,2,7] | 93.333 | 77 | 0.857 | 85.7 | 66.7 | 71.4 | 71.4 |
| 3 | mink5RankingFunction | no | [0,2,7] | 76.000 | 90 | 0.857 | 85.7 | 66.7 | 71.4 | 71.4 |
| 3 | iw2ProfileBRankingFunction | no | [4,2,9] | 100.000 | 90 | 0.857 | 85.7 | 52.4 | 64.3 | 71.4 |
| 3 | hy2ProfileBLinearRankingFunction | no | [6,0,2] | 90.000 | 92 | 0.857 | 85.7 | 71.4 | 85.7 | 71.4 |
| 3 | hy3ProfileALogRankingFunction | no | [2,7,8] | 97.727 | 85 | 0.857 | 85.7 | 66.7 | 71.4 | 71.4 |
| 3 | random seed 101 | **yes** | [3,5,9] | n/a | n/a | 0.429 | 42.9 | 23.8 | 35.7 | 14.3 |
| 3 | random seed 202 | **yes** | [6,7,9] | n/a | n/a | 0.857 | 85.7 | 52.4 | 64.3 | 61.9 |
| 3 | random seed 303 | **yes** | [0,3,8] | n/a | n/a | 0.571 | 57.1 | 52.4 | 57.1 | 28.6 |
| 5 | combinedCoverageFunctionV3 | no | [6,3,5,9,8] | 100.000 | 103 | 0.857 | 85.7 | 40.0 | 64.3 | 61.9 |
| 5 | ws1BalancedRankingFunction | no | [4,0,2,5,8] | 100.000 | 90 | 0.857 | 85.7 | 48.6 | 71.4 | 71.4 |
| 5 | mink2RankingFunction | no | [6,2,7,9,8] | 100.000 | 79 | 0.857 | 85.7 | 60.0 | 85.7 | 71.4 |
| 5 | mink3RankingFunction | no | [6,0,2,5,7] | 96.667 | 72 | 0.857 | 85.7 | 54.3 | 85.7 | 71.4 |
| 5 | mink5RankingFunction | no | [6,0,2,7,8] | 92.000 | 72 | 0.857 | 85.7 | 65.7 | 85.7 | 71.4 |
| 5 | iw2ProfileBRankingFunction | no | [6,2,5,9,1] | 100.000 | 144 | 0.857 | 85.7 | 37.1 | 78.6 | 71.4 |
| 5 | hy2ProfileBLinearRankingFunction | no | [6,0,2,7,8] | 84.400 | 105 | 0.857 | 85.7 | 65.7 | 85.7 | 71.4 |
| 5 | hy3ProfileALogRankingFunction | no | [6,0,2,7,8] | 96.854 | 121 | 0.857 | 85.7 | 65.7 | 85.7 | 71.4 |
| 5 | random seed 101 | **yes** | [0,3,5,8,9] | n/a | n/a | 0.571 | 57.1 | 37.1 | 57.1 | 28.6 |
| 5 | random seed 202 | **yes** | [1,6,7,8,9] | n/a | n/a | 0.857 | 85.7 | 42.9 | 71.4 | 61.9 |
| 5 | random seed 303 | **yes** | [0,3,4,8,9] | n/a | n/a | 0.571 | 57.1 | 45.7 | 57.1 | 28.6 |

## Observations (coverage-level only, no fault outcome used anywhere above)

1. **Every one of the 8 ranking methods reaches exactly 0.857 (6/7) config-D coverage, at both
   sizes, on this pool** — the ceiling available, since `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`
   is 0/10 on this specific pool (`FEATURE_VALIDATION_REPORT.md` §5) and therefore unreachable by
   ANY ensemble drawn from it. This single-pool ceiling effect is the same phenomenon the
   historical 132-candidate pilot already documented for the original 5 features
   (`STATE_FEATURES_ANALYSIS.md`) — this sprint's fresh, independent pool shows the same pattern
   recurring with the 7-feature set.
2. **Binary presence coverage cannot discriminate among the 8 ranking methods at all on this
   pool** (all tied at 85.7%) — exactly the failure mode the historical "ceiling effect" finding
   predicted. The **repetition-sensitive** and **MIN-2** experimental scores DO discriminate
   (e.g. size-3: `ws1BalancedRankingFunction`/`mink2RankingFunction` at 71.4/85.7 vs.
   `iw2ProfileBRankingFunction` at 52.4/64.3) — consistent with, not independent proof of, the
   historical finding that repetition-sensitive formulas correlate better with actual detection
   than presence-only ones.
3. **Random can match the ranking ceiling by chance** (seed 202 ties every ranking method's
   config-D coverage at both sizes) **but can also fall far short** (seed 101: 0.429/0.571 vs.
   0.857 for every ranking method). Averaged over the repetition-sensitive metric (the one metric
   that isn't saturated here): ranking methods average **64.6** (size 3) / **55.5** (size 5)
   across their 7 methods, vs. random's **42.9** (size 3) / **41.9** (size 5) across its 3 seeds —
   a real, modest, direction-consistent edge for ranking over random **on this one pool**, with
   n=7 vs n=3 — not a statistically defensible claim on its own (see
   `STATISTICAL_VALIDITY_REPORT.md`).
4. **`mink2RankingFunction` and `ws1BalancedRankingFunction` select different trace indices at
   size 3 ([6,2,8] vs. [6,2,7]) yet land on identical experimental scores** (71.4/85.7/71.4) —
   two different-but-equally-good selections given this feature set, not evidence of one being
   better than the other.
5. **Generation cost is a few minutes per ensemble regardless of method** (67–144s observed,
   dominated by `provengo`'s own serialization of the pool file — see `FRESH_CANDIDATE_REPORT.md`
   §"Note on file size" — not by which ranking function is used); no method is meaningfully
   cheaper or more expensive to run than another at this scale.

## Experimental alternatives — explicit formulas used (see `src/experimental_ranking_functions.js`)

1. **Seven-feature binary coverage**: fraction of the 7 features reached by any trace in the
   ensemble.
2. **Repetition-sensitive coverage**: average, over the 7 features, of (traces in the ensemble
   where it fires) / (ensemble size).
3. **MIN-2 seven-feature coverage**: average, over the 7 features, of min(count, 2)/2 — a
   7-feature analogue of `ensemble-code.js`'s own `mink2RankingFunction`.
4. **Interaction-aware coverage**: fraction of the 21 possible feature PAIRS that co-occur within
   a single trace somewhere in the ensemble (rewards multi-entity scenarios in one trace, not
   scattered single-feature hits across traces).

None of these four were used to select which traces went into any ensemble — they were computed
only afterward, over the already-generated ensembles, exactly as the brief requires.
