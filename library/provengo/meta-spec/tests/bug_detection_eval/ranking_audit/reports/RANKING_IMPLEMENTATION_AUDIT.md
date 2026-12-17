# Ranking Implementation Audit — Mathematical and Code-Level Correctness

No existing ranking function, `ensemble-code.js`, or any protected file was modified to produce
this report. All findings below are either (a) read directly from the unmodified source, or
(b) independently recomputed from existing raw data via new, read-only scripts in
`ranking_audit/scripts/` (`independent_recompute.py`, `percell_pairwise.py`), never by trusting a
prior report's prose number without checking it against raw data.

## Finding 1 — CONFIRMED: `ws1BalancedRankingFunction` and `combinedCoverageFunctionV3` are the
## exact same formula, not two independently-designed candidates that happen to correlate

**Code-level proof** (read directly, `ensemble-code.js`):
- `combinedCoverageFunctionV3` → `coverageBreakdownV3(ensemble, weights).combined` where
  `state = distinctStateFeaturesHit(ensemble)/5`, `parameter = ctdParameterCoverageFunction(ensemble)/100`,
  `combined = 100·(0.5·state + 0.5·parameter)`.
- `ws1BalancedRankingFunction` → `100·(0.5·r.state + 0.5·r.ctd)` where `r = pilotObservationRecord(ensemble)`,
  `r.state = stateUnion.size/5` (stateUnion built by unioning each trace's
  `pilotStateFeaturesHitByTrace` — same marker/feature-list match rule as `distinctStateFeaturesHit`),
  `r.ctd = ctdParameterCoverageDetails(ensemble).hit.size/26` (literally the same function call
  `combinedCoverageFunctionV3` uses, just not renamed).

Both compute the same two quantities through two different code paths, then apply the identical
50/50 linear combination. This is a structural identity, not a coincidence of similar design.

**Empirical proof** (`independent_recompute.py`, 132 real candidates): `max(|ws1 - V3|)` across
all 132 rows = `1.4e-14` (floating-point noise, not a real difference) — 0 mismatches above
`1e-9`. Score distributions match exactly (min/max/mean/std/distinct-value-count, see
`RANKING_FUNCTIONS_COMPARISON.md`).

**Practical consequence, newly identified in this audit (CONFIRMED by cross-referencing two
existing reports, not previously stated this way in either)**: because the two functions are
numerically identical, any observed behavioral *difference* between `ws1Balanced` and
`combinedCoverageFunctionV3` in a real Provengo run cannot come from the scoring formula — it can
only come from **optimizer tie-breaking** when many candidate ensembles share the same top score,
which happens routinely here because the state/CTD presence terms are heavily saturated (Finding 2).
Direct evidence from the real fault-detection sprint (`real_fault_detection_sprint/reports/RANKING_COMPARISON_REPORT.md`):

| Size | Function | Selected indices | Tool-reported rank |
|---|---|---|---|
| 3 | `combinedCoverageFunctionV3` | `[6,4,8]` | 100.000 |
| 3 | `ws1BalancedRankingFunction` | `[6,2,7]` | 100.000 |
| 5 | `combinedCoverageFunctionV3` | `[6,3,5,9,8]` | 100.000 |
| 5 | `ws1BalancedRankingFunction` | `[4,0,2,5,8]` | 100.000 |

Both tied at the maximum reported score at both sizes, yet the optimizer returned **different
ensembles** — and per `real_fault_detection_sprint/reports/REAL_FAULT_DETECTION_RESULTS.md`, this
divergence had a real consequence: `ws1Balanced`'s selection detected fault F6, `combinedCoverageFunctionV3`'s
did not (both detected F1; neither detected B1). **This is the single most concrete, decision-relevant
finding in this audit**: on the one real sprint run so far, the production baseline's apparent
underperformance relative to its own research siblings is explained by tie-breaking under a
saturated score landscape, not by its formula being mathematically worse than the 7 research
functions — its mathematically-identical twin, run separately, landed on a better tied ensemble by
chance. Labeled **CONFIRMED** for the mechanism (code identity + selection divergence, both
directly observed) and **PRELIMINARY** for whether this generalizes beyond the one pool tested
(n=1 pool; see `STATISTICAL_VALIDITY_REPORT.md`).

## Finding 2 — CONFIRMED: both coverage terms are heavily saturated in every corpus examined

- **State** (`STATE_FEATURES_ANALYSIS.md`, independently re-derivable from `ensemble-code.js`'s own
  `STATE_FEATURES` list + the 132-candidate raw ensembles): all 5 features present in 97.7-100% of
  132 candidates; `LOAN_BLOCKED` in literally 132/132.
- **CTD** (`CTD_FEATURES_ANALYSIS.md`): 20 of 26 units (77%) hit by every one of 132 candidates;
  only 6 units (all `DELETED`-class, sequencing-dependent) ever vary.
- **Direct consequence, confirmed in this audit's own recomputation**: presence-only functions
  (`ws1Balanced`/`combinedCoverageFunctionV3`/`iw2ProfileB`) collapse to 6-7 distinct values across
  132 candidates; frequency-sensitive functions (`hy2`, `hy3`, `mink5`) retain 29-67 distinct
  values. The saturation is not a one-off artifact of one dataset: the independent, earlier
  40-trace screening study (`ROBUSTNESS_RESULTS.md` §3-4) found the same CTD-low-variance /
  state-higher-variance imbalance holding "at every tested size and in every independent subset."
  Two different corpora (40-trace screening pool, 132-candidate 3-fault pilot), two different
  study designs, same structural finding → **CONFIRMED**, not a single-dataset coincidence.

## Finding 3 — CONFIRMED (on this corpus, strengthens a prior finding): `iw2ProfileBRankingFunction`
## is RANK-IDENTICAL (not merely correlated) to the baseline, in every one of the 4 track×size cells
## with defined variance

Per-cell pairwise Spearman (`percell_pairwise.py`, new in this audit):

| Cell | ρ(`ws1Balanced`, `iw2ProfileB`) | ρ(`ws1Balanced`, `combinedCoverageFunctionV3`) |
|---|---:|---:|
| track1_natural, size3 | 1.000 | 1.000 |
| track1_natural, size5 | 1.000 | 1.000 |
| track2_fault_relevant, size3 | 1.000 | 1.000 |
| track2_fault_relevant, size5 | undefined (all 3 constant — genuine saturation, not computed as 0) | undefined |

This is a **stronger** instance of the same pattern the earlier robustness study found on a
*different* corpus (40-trace screening pool): there, `IW2_profileB`'s rho vs. the baseline was
high but not exact within independent subsets (mean 0.991, min 0.962). On the 3-fault pilot's
132-candidate corpus, the same relationship is **exactly 1.0 in every defined cell** — i.e., on
this dataset `iw2ProfileB`'s rank order never once disagrees with the baseline's, despite having a
visibly different raw-score distribution (different min, 7 vs. 6 distinct values). This should be
read as: *redundant in rank order, not in raw score* — a weaker but still decision-relevant form
of redundancy than `ws1Balanced`'s exact formula identity (Finding 1). **Label: CONFIRMED for this
specific corpus; the magnitude (exactly 1.0 vs. 0.991) is corpus-dependent, consistent with, not
contradicting, the original robustness study's weaker number on a different dataset.**

## Finding 4 — CONFIRMED: the MIN-k family and the two Hybrid functions are substantially, but not
## perfectly, mutually correlated

Per-cell pairwise Spearman, new in this audit:

| Pair | size3 natural | size5 natural | size3 fault-rel. | size5 fault-rel. |
|---|---:|---:|---:|---:|
| `mink2` vs `mink3` | 0.846 | 0.514 | 0.701 | 0.813 |
| `mink3` vs `mink5` | 0.999 | 0.743 | 0.993 | 0.872 |
| `hy2` vs `hy3` | 0.952 | 0.971 | 0.819 | 0.953 |

`mink3`/`mink5` are near-identical in 3 of 4 cells (ρ≥0.87) but diverge at `size5 natural`
(ρ=0.743) — consistent with `mink5`'s documented, code-commented ceiling-effect caveat
(`ensemble-code.js:623-628`): its k=5 cap behaves differently once the ensemble size itself
reaches 5. `hy2`/`hy3` stay highly correlated (0.82-0.97) across all 4 cells despite using
different importance profiles (A vs. B) and different damping (linear vs. log) — their claimed
"methodologically distinct mechanism" status (per `PILOT_RESULTS.md`/integration guide) is **not
contradicted** by this correlation (both can be mechanistically distinct and empirically similar
on one corpus), but the empirical similarity itself should be disclosed, not left implicit.
**Label: CONFIRMED (direct recomputation); interpretation of "how distinct" is a judgment call,
disclosed as such.**

## Finding 5 — CONFIRMED: no double-counting, no incorrect denominators, no NaN/Infinity risk found

Checked directly against source for all 8 functions (not merely assumed):
- Every per-feature-type denominator (`STATE_FEATURES.length`=5, `CTD_UNIVERSE_SIZE`=26,
  `Σw_i` for both importance profiles) is a compile-time constant, never a value that could be
  zero at runtime — no divide-by-zero path exists in any of the 8 functions.
- `pilotLinearFreq`/`pilotLogFreq` both have an explicit `size > 0 ? ... : 0` guard
  (`ensemble-code.js:570-571`) for the one denominator (`N`, ensemble size) that genuinely could be
  zero (an empty ensemble) — confirmed present, not merely assumed from the function's apparent
  intent.
- No feature or CTD unit is double-counted: `distinctStateFeaturesHit`/`pilotObservationRecord`
  both use `Set`s (state) or a `Set`-backed `hit` collection (CTD), so repeated marker fires or
  repeated classification of the same combination within one ensemble cannot inflate a score.
- No feature across all 8 functions is structurally unable to influence the score (i.e., no dead
  weight term) — every `w_i` in both importance profiles is non-zero, and every state feature
  appears in every formula's state term.

**No confirmed implementation bug was found in this audit.** The issues identified (saturation,
tie-breaking sensitivity, two functions being literally the same formula) are **mathematical /
methodological limitations of the chosen formulas and the underlying coverage representation**,
not coding defects — this distinction is maintained deliberately, per the task's explicit
instruction to separate the two categories.

## Speculative concerns considered and NOT confirmed (disclosed for completeness)

- **Floating-point accumulation error across many events**: checked — all accumulations are
  simple sums over at most 26+5 terms per ensemble; the `1.4e-14` max difference found in Finding 1
  is consistent with ordinary double-precision floating-point noise from computing the same
  quantity via two different summation orders, not a bug. **Not a real concern.**
- **CTD classification race/order-dependency** (the two Rhino-loop-variable-capture bugs the code's
  own comments describe fixing, lines 255-257, 331-334, 355-359, 395-397, 519-522, 579): these are
  already-fixed historical bugs, documented in the code's own comments as past issues, not current
  ones — re-reading the current logic (direct indexing, not intermediate per-iteration consts)
  confirms the fix is in place and no regression of this specific pattern exists anywhere else in
  the 8 ranking functions. **Historical, not current — mentioned only because the brief asked to
  check for exactly this class of bug.**
