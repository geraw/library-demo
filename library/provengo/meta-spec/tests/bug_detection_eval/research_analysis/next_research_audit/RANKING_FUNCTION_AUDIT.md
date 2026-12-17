# Ranking Function Audit — Independently Re-Derived from Source

All formulas below are transcribed directly from `library/provengo/meta-spec/ensemble-code.js`
(read in full this session, lines 1-666), not copied from any prior report. Shared primitives:
`STATE_FEATURES` (5 names, `:57-61`), `distinctStateFeaturesHit` (ensemble-wide union, `:64-71`),
`CTD_UNIVERSE_SIZE` = 26 (`:349`), `ctdParameterCoverageDetails(ensemble).hit` (set of CTD units
hit, `:352-377`), and the pilot-only `pilotObservationRecord(ensemble)` (`:516-538`), which builds
`{state, ctd, perFeatureTraceCount, size}` — `state`/`ctd` are the *same* two set-based coverage
fractions as above, just computed per-trace-then-unioned instead of ensemble-wide-directly (the
result is identical; verified by inspection, `:517-531` unions per-trace sets into the same kind of
`Set` that `distinctStateFeaturesHit` builds directly).

## 1. Per-function formula table

| # | Name | Location | Formula | State term | CTD term |
|---|---|---|---|---|---|
| Production | `combinedCoverageFunctionV3` | `:470` | `100 × (0.5·state + 0.5·ctd)` | binary presence, ensemble-wide union | fraction of 26 units hit |
| 1 | `ws1BalancedRankingFunction` | `:606` | `100 × (0.5·state + 0.5·ctd)` | same | same |
| 2 | `mink2RankingFunction` | `:612` | `100 × (0.5·MINK(2) + 0.5·ctd)` | MIN(count,2)/2 per feature, averaged | same |
| 3 | `mink3RankingFunction` | `:618` | `100 × (0.5·MINK(3) + 0.5·ctd)` | MIN(count,3)/3 per feature, averaged | same |
| 4 | `mink5RankingFunction` | `:629` | `100 × (0.5·MINK(5) + 0.5·ctd)` | MIN(count,5)/5 per feature, averaged | same |
| 5 | `iw2ProfileBRankingFunction` | `:641` | `100 × (0.7·IW(ProfileB) + 0.3·ctd)` | weighted binary presence (Profile B weights) | same |
| 6 | `hy2ProfileBLinearRankingFunction` | `:652` | `100 × (0.6·HY(ProfileB, linear) + 0.4·ctd)` | weighted linear per-trace frequency | same |
| 7 | `hy3ProfileALogRankingFunction` | `:663` | `100 × (0.5·HY(ProfileA, log) + 0.5·ctd)` | weighted log-dampened per-trace frequency | same |

`MINK(k)` (`pilotMinKState`, `:546-552`): for each of the 5 features, `min(traceCount, k)/k`,
averaged over 5. Bounded in [0,1] for any k≥1, **but only saturates at ensemble size ≥ k** — at
`--size 3` with k=5, `min(count,5)` can never exceed 3, so `mink5` degrades toward `mink3`-like
behavior below its validated size (the source comment at `:625-628` states this explicitly:
"Validated at ensemble size 5... below size 5 the k=5 threshold cannot saturate"). CONFIRMED by
reading the source; this is a declared limitation, not a bug.

`IW(profile)` (`pilotImportanceWeightedPresence`, `:557-565`): Σ(weight if feature hit at least
once) / Σ(all weights). Binary per feature — a feature hit by 1 trace counts the same as hit by
all 5.

`HY(profile, freqFn)` (`pilotHybridFrequencyImportance`, `:579-587`): Σ(weight × freqFn(count,
size)) / Σ(weights), where `freqFn` is either `pilotLinearFreq = count/size` (`:570`) or
`pilotLogFreq = log(1+count)/log(1+size)` (`:571`) — the log form explicitly dampens the marginal
value of additional repeats, the linear form does not.

Importance profiles (`:592-599`) are **declared in the source itself as subjective, "judgment
calls, not derived from bug-detection evidence."** This is a CONFIRMED, source-documented
limitation, not an audit finding — the file's own comment at `:589-591` says so.

## 2. Mathematical equivalence — re-derived, not assumed

**`ws1BalancedRankingFunction` ≡ `combinedCoverageFunctionV3` (CONFIRMED, exact).** Both compute
`100 × (0.5 × state_fraction + 0.5 × ctd_fraction)` where `state_fraction` is the ensemble-wide
union of the same 5 markers and `ctd_fraction` is the same `ctdParameterCoverageDetails(...).hit`
set size over the same 26-unit universe. The two code paths (`coverageBreakdownV3` vs.
`pilotObservationRecord`) differ only in whether the state union is built directly
(`distinctStateFeaturesHit`) or per-trace-then-merged (`pilotStateFeaturesHitByTrace` × N, unioned)
— a set union is independent of how it is partitioned before merging, so the two code paths are
guaranteed to produce the same number for any input. **This is a stronger claim than "ranks
identically on existing data" — it is a proof from the code that they cannot ever differ**, for any
ensemble, not just the ones tested so far.

**`iw2ProfileBRankingFunction` is NOT mathematically identical to production** (different term:
weighted-binary-presence at 70/30, vs. plain-binary-presence at 50/50) **but is empirically
rank-identical to it on the existing corpus.** `ranking_pilot_3fault` (`RANKING_PILOT_3FAULT_REPORT.md:83-91`)
found identical Spearman ρ for `ws1Balanced`/`iw2ProfileB`/production in every cell, and explicitly
attributes this to all three selecting near-identical ensembles from small pools
(`ranking_eval_ensemble3/CROSS_EVALUATION.md`), not to a formula coincidence. **CONFIRMED as a
correlation/selection-overlap finding, distinct from — and weaker than — the `ws1Balanced` proof
above.** This distinction (mathematical equivalence vs. identical rankings on one corpus) is the
exact one this brief's Part 2 asks to be kept separate, and the prior `ranking_audit` fork's
one-line summary ("rank-identical... without being formula-identical") is re-confirmed here from
first principles, not copied.

## 3. Tie-breaking vs. formula quality — independently checked

`ranking_eval_post_fuzzing/CORRECTION_hy2_optimizer_finding.md` is the single most important
existing artifact for this question, and it **was wrong in its original form and was itself
corrected** before this audit (dated 2026-11-18, found during this research program's own
follow-up review — not found by this audit, but independently re-verified here by reading the
correction's own root-cause trace). The original claim ("HY2 underperforms the exhaustive
baseline") was caused by a **CSV-quoting bug in the evaluation's own analysis script**
(`exhaustive_baseline.js` wrote quoted, comma-containing index fields; `optimizer_vs_exhaustive.js`
re-split on every comma including inside the quotes, shifting every later column). The corrected
table (`CORRECTION_hy2_optimizer_finding.md:43-54`) shows **all 8 functions reach the exact
exhaustive global optimum on all 3 pools, every time** at the (10-trace pool, 5-trace ensemble,
252-ensemble search space) configuration used. **CONFIRMED**: at this configuration, there is no
optimizer-quality difference between any of the 8 functions — the search space is small enough
that genetic search is not meaningfully exercised at all (`FINAL_RECOMMENDATIONS.md:30-33,48-56`
draws the same conclusion and recommends a harder configuration before trusting any further
differences).

This directly qualifies the immediately-prior session's `real_fault_detection_sprint` finding that
production "tied random's best seed" on one fresh pool, and `ranking_audit`'s explanation that this
traced to "optimizer tie-breaking on a saturated score." **That mechanism is plausible and
consistent with the post-fuzzing correction above** (saturation at full coverage is a real,
independently-documented phenomenon at small pool sizes), **but it was asserted from n=1 pool in
the sprint and remains PRELIMINARY, not CONFIRMED**, pending the repeated-run experiment this audit
recommends in `NEXT_EXPERIMENT_PROTOCOL.md`.

## 4. Correlation and redundancy, from `ranking_pilot_3fault`'s real fault-detection data

Re-reading `RANKING_PILOT_3FAULT_REPORT.md` §4 directly (not the prior fork's summary of it):

- `ws1Balanced`/`iw2ProfileB`/`combinedCoverageFunctionV3` (production) show **identical** Spearman
  ρ (score vs. total-faults-detected) in every one of the 4 cells where defined, and **undefined**
  (constant score — full saturation) in Fault-Relevant-size-5. These three are, per the report's
  own honest framing (`:86-91`), "the same data point three times over" — **CONFIRMED redundancy
  for the purpose of this specific correlation analysis**, not a claim that production should be
  retired.
- `mink5RankingFunction` and `hy2ProfileBLinearRankingFunction` show the strongest ρ in 3 of 4
  cells each (0.445-0.563 range) — the best-supported functions for F1/F6 detection specifically.
  **SUPPORTED BY EXISTING DATA** (n=33 per cell, descriptive, not significance-tested, exactly as
  the source report itself states at `:93-99`).
- Ranking-selected candidates beat random selection's mean detected-fault-count in **all 4 cells**
  (`:106-120`), a modest but consistent +0.056 to +0.278 difference. **CONFIRMED as a direction**,
  explicitly not claimed as significant by the source report, and not re-claimed as significant
  here.

## 5. Weaknesses and edge cases found

- **Saturation at small pool/ensemble sizes** is real and documented twice independently
  (`ranking_eval_post_fuzzing` exhaustive-baseline correction; `ranking_pilot_3fault`'s undefined-ρ
  cells) — not a speculative concern. CONFIRMED.
- **`mink5` below ensemble size 5** degrades by construction (source comment, §1 above) —
  CONFIRMED, not yet empirically quantified how much (HYPOTHESIS for the size of the effect).
- **No normalization issue, no double-counting, no NaN/divide-by-zero found** on inspection of the
  7 formulas — every denominator (`STATE_FEATURES.length`, `CTD_UNIVERSE_SIZE`, `Σweights`) is a
  compile-time constant, never zero. No implementation bug found in any of the 8 functions
  themselves (CONFIRMED by code reading this session — this contradicts nothing; it is a
  genuinely clean finding).
- **Importance-profile weights are subjective by the source's own admission** — any claim that
  `iw2ProfileB`/`hy2ProfileBLinear`/`hy3ProfileALog` are "right" about which features matter most is
  HYPOTHESIS, not CONFIRMED, until weighted against real fault-detection association data per
  feature (see `STATE_FEATURE_AUDIT.md`).

## 6. Does production deserve to remain baseline?

**PRELIMINARY, leaning keep-for-now.** Production is mathematically identical to `ws1Balanced` and
behaviorally indistinguishable from `iw2ProfileB` on existing data — so retiring or replacing it
is not urgent on quality grounds (it isn't "worse," it's "one of three things that currently
behave the same"). Its apparent underperformance in the immediately-prior sprint is better
explained by tie-breaking at saturation (§3) than by the formula. The actionable item is not
"replace production" but "stop citing `ws1Balanced` as independent confirmation of anything
production does" (§2) and "resolve the tie-breaking question before any formula comparison is
trusted again" (see `NEXT_EXPERIMENT_PROTOCOL.md`).
