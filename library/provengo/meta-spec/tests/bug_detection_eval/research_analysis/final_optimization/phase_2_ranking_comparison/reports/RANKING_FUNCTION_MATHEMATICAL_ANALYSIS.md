# Ranking Function Mathematical Analysis

Source: `library/provengo/meta-spec/ensemble-code.js` (read-only this phase; `git diff` confirms
zero modification throughout). All data below was computed by calling the REAL, unmodified
functions in a vm sandbox (`src/select_all_functions.js`) over all 11 existing pools (3 from
Phase 4, 8 from Phase 5) — there is no hand-reimplementation of any formula in this report's data,
removing the usual "does the reimplementation match the original" validation gap entirely.

## Inventory (8 functions = production + 7 research candidates)

All 8 share the same underlying building blocks: `pilotObservationRecord` (per-ensemble state
union fraction + CTD fraction + per-feature trace counts) and `ctdParameterCoverageDetails`
(unmodified, same for every function). They differ only in how they turn per-feature trace counts
into a "state term", and in their state/CTD weighting:

| Function | State term | Weights (state/CTD) | Family |
|---|---|---|---|
| `combinedCoverageFunctionV3` (production) | plain union / \|F\| | 0.5/0.5 | Union |
| `ws1BalancedRankingFunction` | plain union / \|F\| | 0.5/0.5 | Union |
| `iw2ProfileBRankingFunction` | binary presence, Profile-B weighted | 0.7/0.3 | Union (weighted) |
| `mink2RankingFunction` | mean of min(count,2)/2 per feature | 0.5/0.5 | MIN-k (k=2) |
| `mink3RankingFunction` | mean of min(count,3)/3 per feature | 0.5/0.5 | MIN-k (k=3) |
| `mink5RankingFunction` | mean of min(count,5)/5 per feature | 0.5/0.5 | MIN-k (k=5, unanimous at size 5) |
| `hy2ProfileBLinearRankingFunction` | linear frequency, Profile-B weighted | 0.6/0.4 | Frequency |
| `hy3ProfileALogRankingFunction` | log-damped frequency, Profile-A weighted | 0.5/0.5 | Frequency |

**Mathematically proven identical** (re-derived from source, not cited): `ws1BalancedRankingFunction`
≡ `combinedCoverageFunctionV3` — both compute `100*(0.5*union_frac + 0.5*ctd_frac)` from the same
`pilotObservationRecord`/`ctdParameterCoverageDetails`. **CONFIRMED.**

`iw2ProfileBRankingFunction` is mathematically distinct (binary-presence, Profile-B weights,
0.7/0.3) — it is **not** a reimplementation of the union formula. Its empirical collapse onto the
same behavior (below) is a property of this candidate corpus at this ensemble size, not a formula
identity.

## Why the three families behave so differently (empirical, n=11 pools, exhaustive enumeration)

The key mathematical driver is **saturation of the state term**, not the state/CTD weighting ratio:

- **Union family** (`combinedCoverageFunctionV3`/`ws1Balanced`/`iw2ProfileB`): the state term only
  asks "did *any* trace in the ensemble hit feature f at least once?" With only 5 original
  features and a 10-trace pool, almost every 5-trace combination covers all 5 features at least
  once (the features are not individually rare in this corpus) — so the state term saturates at
  1.0 for the overwhelming majority of combinations, and the *entire* function collapses onto
  whatever the CTD term alone discriminates. `iw2ProfileB`'s binary presence term saturates for
  exactly the same reason (it only asks the same yes/no question, just weighted); its 0.7 weight
  on a saturated term doesn't change which combinations tie, only the tied score's value.
- **MIN-k family** (`mink2`/`mink3`/`mink5`): the state term instead asks "how many *distinct*
  traces hit f, capped at k?" This stops rewarding a trace that merely repeats a feature others
  already hit, and keeps rewarding the ensemble for spreading hits across *more* traces up to k.
  At k=5 with a 5-trace ensemble, this term can only reach 1.0 if literally every one of the 5
  selected traces independently hits every feature — a much harder, much rarer condition than
  "at least one trace hits it" — so `mink5` almost never saturates (mean 1.9/252 ties = 0.8% of
  the search space, vs. 204/252 = 81% for the union family). `mink3`/`mink2` sit in between by
  construction (a lower k saturates more easily).
- **Frequency family** (`hy2ProfileBLinear`/`hy3ProfileALog`): rewards full per-feature trace
  frequency (not just presence, not just a capped count), additionally damped (linear or log) and
  weighted by a subjective importance profile. This is the least saturating representation of all
  (mean ties 1.3 and 1.6 respectively) because almost no two 5-trace combinations produce the
  exact same *continuous* frequency profile across all 5 weighted features simultaneously.

This is a cleaner, size-5-specific explanation of a problem Phase 3/4 had already identified at
size 3 (where all 8 functions tied on every repeat) — at size 5, the saturation problem is **not**
inherent to a 5-original-feature/26-CTD-unit universe in general, it is specific to formulas that
only ask a *binary* presence question. Switching to any frequency- or redundancy-sensitive
treatment of the same underlying features essentially resolves it. **CONFIRMED**, n=11.

## Score saturation table (exact-tie count out of C(10,5)=252 combinations, mean/min/max over 11 pools)

| Function | Mean ties | Min | Max | Mean % of search space |
|---|---:|---:|---:|---:|
| `combinedCoverageFunctionV3` | 204.0 | 116 | 244 | 81.0% |
| `ws1BalancedRankingFunction` | 204.0 | 116 | 244 | 81.0% |
| `iw2ProfileBRankingFunction` | 204.0 | 116 | 244 | 81.0% |
| `mink2RankingFunction` | 113.5 | 36 | 201 | 45.0% |
| `mink3RankingFunction` | 37.5 | 6 | 97 | 14.9% |
| `mink5RankingFunction` | 1.9 | 1 | 6 | 0.8% |
| `hy2ProfileBLinearRankingFunction` | 1.3 | 1 | 3 | 0.5% |
| `hy3ProfileALogRankingFunction` | 1.6 | 1 | 4 | 0.6% |

The union-family triple's saturation statistics are **identical to 1 decimal place** across all
three functions and all 11 pools — not merely similar. See `PRIMARY_RANKING_COMPARISON.md` for the
selection-identity data this is computed from.

## Mathematical properties worth preserving for future formula design

1. **Redundancy capping (MIN-k) or continuous frequency weighting breaks binary-presence
   saturation** — the single most actionable finding here. Any new formula should avoid a
   pure union/presence state term if discrimination at ensemble size 5 matters.
2. **k=5 is not special in principle** — it happens to equal this experiment's ensemble size,
   making it "unanimous" (every trace must hit every feature). A future size-sweep should test
   whether `mink3`/`mink2`-style partial capping generalizes better across sizes than an
   always-unanimous k=ensemble-size choice.
3. **The importance-profile weighting (Profile A/B) is explicitly documented in source as
   "subjective ... not derived from bug-detection evidence."** Its presence or absence did not
   change which family a function fell into in this data — `iw2ProfileB` (weighted presence)
   still saturates like unweighted union; `hy2`/`hy3` (weighted frequency) still discriminate like
   unweighted frequency would. The profiles are a secondary tuning knob, not the primary lever.
4. Do not conflate **mathematical distinctness** with **empirical distinctness on a given
   corpus** — `iw2ProfileB` is proof that a formula can be genuinely different on paper and still
   behave identically to the baseline on real data at a given size, for a documented structural
   reason (saturation), not by coincidence.
