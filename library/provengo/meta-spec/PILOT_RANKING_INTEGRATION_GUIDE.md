# Pilot Ranking Functions - Integration Guide

Seven candidate ranking functions from the ranking-function screening pilot and its robustness
follow-up (`tests/ranking_function_screening/`) are now available in `ensemble-code.js`, under
the "Pilot Ranking Functions" section near the end of the file. This guide covers how to select
and run them, what each one computes, and how to reproduce the integration tests.

**This is a screening-and-integration result, not a bug-detection result.** No function here is
claimed to find more bugs than another or than the production default - that evaluation is a
separate, later step using the PhD researcher's mutation-testing track.

## 1. How to select a ranking function

`provengo ensemble` picks whichever top-level function in `meta-spec/*.js` is named by
`--ranking-function=<name>`. The production default, `combinedCoverageFunctionV3`, is unchanged
and still runs if you omit the flag. The seven new, independently-selectable names are:

| Name | Formula family |
|---|---|
| `ws1BalancedRankingFunction` | Weighted State + CTD (balanced baseline) |
| `mink2RankingFunction` | MIN-k state redundancy (k=2) |
| `mink3RankingFunction` | MIN-k state redundancy (k=3) |
| `mink5RankingFunction` | MIN-k state redundancy (k=5, unanimous) |
| `iw2ProfileBRankingFunction` | Importance-weighted state presence |
| `hy2ProfileBLinearRankingFunction` | Hybrid frequency + importance |
| `hy3ProfileALogRankingFunction` | Hybrid frequency + importance (log-damped) |

## 2. How to run Provengo with it

From `library/provengo/` (same working directory as any other `provengo` command), with a
samples file already generated:

```
provengo sample --overwrite --size=10 --max-length=40 .
provengo ensemble --ranking-function=mink2RankingFunction --size=5 -o out.json .
```

Replace `mink2RankingFunction` with any of the seven names above (or leave the flag off entirely
to keep using `combinedCoverageFunctionV3`). `--size` sets the ensemble's trace count - the pilot
and robustness studies validated these functions mainly at size 5 (this repo's
`config/provengo.yml` default), with sizes 3-4 also checked in the robustness study (see
Section 6, limitations).

## 3. Mathematical definition of each function

Every function reads an observation record `{state, ctd, perFeatureTraceCount}` built once per
ensemble by `pilotObservationRecord` (Section 4), then applies a pure formula. `S` = `state`
(fraction of the 5 state features reached by the ensemble's union, in [0,1]). `P` = `ctd`
(fraction of the 72 CTD units reached, in [0,1]). `c_i` = `perFeatureTraceCount[i]` (how many of
the ensemble's traces independently reach state feature `i`, 0..ensemble size).

- **`ws1BalancedRankingFunction`**: `100*(0.5*S + 0.5*P)`. Simple balanced baseline; same weights
  as `combinedCoverageFunctionV3`.
- **`mink2RankingFunction`** / **`mink3RankingFunction`** / **`mink5RankingFunction`**:
  `100*(0.5*((1/5)*sum_i min(c_i,k)/k) + 0.5*P)` for k=2, 3, 5 respectively. Each state feature's
  credit saturates once `k` of the ensemble's traces independently reach it - rewards redundancy
  up to k, not just presence.
- **`iw2ProfileBRankingFunction`**: `100*(0.7*IWP + 0.3*P)`, where
  `IWP = sum_i(w_i * [c_i>=1]) / sum_i(w_i)` and the weights `w_i` (`PILOT_PROFILE_B` in the code)
  are a SUBJECTIVE "cross-entity emphasis" judgment - `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`
  weighted highest (4), the others 1-2. Not derived from any bug-detection evidence.
- **`hy2ProfileBLinearRankingFunction`**: `100*(0.6*HY + 0.4*P)`, where
  `HY = sum_i(w_i * (c_i/N)) / sum_i(w_i)`, `N` = the ensemble's actual trace count, weights from
  `PILOT_PROFILE_B`. Full per-feature frequency credit (not just presence), linearly normalized
  by ensemble size.
- **`hy3ProfileALogRankingFunction`**: `100*(0.5*HY + 0.5*P)`, where
  `HY = sum_i(w_i * log(1+c_i)/log(1+N)) / sum_i(w_i)`, weights from `PILOT_PROFILE_A`
  ("hold-interaction emphasis" - the three hold-centric features weighted 3, the others 1).
  Diminishing-returns frequency credit instead of HY2's linear credit.

Full derivation, hypotheses, and the pilot/robustness evidence behind each choice (including why
these specific 7 of 20 candidates were kept) are in `tests/ranking_function_screening/PILOT_RESULTS.md`
and `tests/ranking_function_screening/robustness/ROBUSTNESS_RESULTS.md`.

## 4. How the State and CTD components are calculated

Unchanged from the production code already in `ensemble-code.js` - the integration reuses it,
never reimplements it:

- **State**: `pilotObservationRecord` reads the same `Ctrl`/`marker` events
  `distinctStateFeaturesHit` already reads, against the same 5-item `STATE_FEATURES` list, but
  keeps each trace's hit-set separate (`pilotStateFeaturesHitByTrace`) before unioning, so it can
  also report `perFeatureTraceCount` - how many traces independently reached each feature. A
  feature firing its marker multiple times within one trace still counts once for that trace
  (same Set-based dedup `distinctStateFeaturesHit` and `markStateFeatureOnce` already rely on).
- **CTD**: calls `ctdParameterCoverageDetails(ensemble)` directly - the exact same 72-unit,
  symmetry-reduced universe and classification logic `combinedCoverageFunctionV3` uses. No new
  CTD logic was written for this integration.

## 5. How to reproduce the integration tests

```
cd library/provengo/meta-spec
node --check ensemble-code.js
node tests/ensemble-code.test.js
node tests/ctd-parameter-coverage.test.js
node tests/pilot-ranking-integration.test.js
node tests/ranking_function_screening/ranking_functions.test.js
node tests/ranking_function_screening/robustness/robustness_checks.test.js
```

`pilot-ranking-integration.test.js` checks: all seven names resolve to callable top-level
functions (the exact lookup `--ranking-function=<name>` performs); range/determinism on a
synthetic ensemble; exact agreement with the pilot's own pure formulas
(`ranking_function_screening/ranking_functions.js`) on equivalent observations; exact agreement
with the offline pilot pipeline on a REAL 5-trace raw ensemble (skipped gracefully, not failed, if
the large gitignored raw pool file isn't present on the machine); zero/full-coverage boundary
checks. A real CLI execution was also performed for all seven functions plus the unchanged
`combinedCoverageFunctionV3` (`provengo sample` + `provengo ensemble --ranking-function=<name>`
against the live SUT) - each produced a valid genetic-optimizer-selected ensemble with a real
rank score; see the integration commit's accompanying report for the exact commands and observed
output.

## 6. Known limitations

- **No bug-detection evidence** was used to choose or weight any of these seven functions -
  that is explicitly a separate, later step.
- **`mink5RankingFunction`**'s k=5 threshold cannot saturate below ensemble size 5 - at smaller
  `--size` values it degrades toward plain per-feature frequency (documented and measured in the
  robustness report).
- **`iw2ProfileBRankingFunction`**'s independence from the balanced baseline did not replicate
  within single independent trace pools in the robustness study - it is the weakest-supported of
  the seven, kept only because no alternative importance profile tested was any less redundant.
- **The Hybrid functions' frequency term is normalized by the ensemble's actual trace count**
  (not a fixed constant), a deliberate generalization beyond the pilot scripts (which only ever
  used ensembles of exactly 5 traces, so this distinction was invisible there) needed to keep the
  score bounded in [0,100] for any `--size`.
- **Importance weight profiles (`PILOT_PROFILE_A`/`PILOT_PROFILE_B`) are subjective** judgment
  calls, documented as such in both the code comments and the pilot report - not empirically
  validated.
- `combinedCoverageFunctionV3` remains the production default; switching the default itself is
  out of scope for this integration and was not done.
