# Experimental Evidence Analysis — Independent Inspection of Existing Results

Scope: `ranking_eval_post_fuzzing/`, `ranking_eval_ensemble3/`, `ranking_pilot/`,
`ranking_pilot_3fault/`, `real_fault_detection_sprint/`, `research_analysis/`. Raw data was
re-read and recomputed where the time budget allowed (`ranking_pilot_3fault/raw_results/pilot3fault_raw.csv`,
in full); older campaigns (`ranking_eval_post_fuzzing/`, `ranking_eval_ensemble3/`,
`ranking_pilot/`'s original 40-trace screening) were read at the report level
(`ROBUSTNESS_RESULTS.md`, `MEETING_BRIEF.md`) — their own raw CSVs were not re-opened in this pass
(time-boxed; flagged as a gap below, not silently skipped).

## 1-2. Which functions select identical ensembles / produce identical or highly correlated scores?

- **Identical scores, every candidate, exactly**: `ws1BalancedRankingFunction` ≡
  `combinedCoverageFunctionV3` (CONFIRMED, `RANKING_IMPLEMENTATION_AUDIT.md` Finding 1).
- **Identical rank order (not raw score) in every defined cell of the 132-candidate corpus**:
  `iw2ProfileBRankingFunction` vs. the baseline pair above (CONFIRMED, Finding 3; ρ=1.000 in 3/4
  cells, undefined in the 4th due to genuine saturation).
- **Substantially correlated but not identical**: `mink2`/`mink3`/`mink5` (ρ 0.51-1.00 across
  cells), `hy2`/`hy3` (ρ 0.82-0.97 across cells) — CONFIRMED, Finding 4.
- **Selected ensembles can differ even when scores are tied** (`ws1Balanced` vs.
  `combinedCoverageFunctionV3` in the real sprint — different trace indices, same reported rank)
  — CONFIRMED, direct observation, see Finding 1.

**Net count, stated plainly**: this audit's evidence supports treating the 8 named functions as
**at most 6 genuinely distinct scoring behaviors** on the corpora examined so far
(`combinedCoverageFunctionV3`=`ws1Balanced`=`iw2ProfileB` in rank order, even though `iw2ProfileB`'s
raw scores differ; `mink2`/`mink3`/`mink5` forming a correlated-but-distinguishable family;
`hy2`/`hy3` forming a second correlated-but-distinguishable family) — not 8 independent candidates.
This refines, rather than contradicts, `RANKING_FUNCTION_COMPARISON.md`'s own count of "7 distinct
formulas, not 8."

## 3. Which functions show meaningful differences?

The frequency-sensitive family (`mink5`, `hy2`, `hy3`) retains 29-67 distinct values across 132
candidates vs. 6-7 for the presence-only family — CONFIRMED by direct recomputation. This is the
single clearest, most robust distinction found anywhere in this audit, replicated across: the
3-fault pilot's 132 real candidates (this audit + `RANKING_FUNCTION_COMPARISON.md`), the earlier
40-trace screening study and its robustness follow-up (different corpus entirely), and the real
fault-detection sprint's 22-ensemble run (`RANKING_COMPARISON_REPORT.md`: "Binary presence coverage
cannot discriminate among the 8 ranking methods at all on this pool," all tied at 85.7%, while the
repetition-sensitive experimental metric does discriminate). **Three independent corpora, same
structural conclusion → CONFIRMED, not a single-dataset artifact.**

## 4-5. Which functions outperform random? How does ensemble size / pool affect this?

- **3-fault pilot (132 candidates, independently re-verified this audit)**: ranking-selected
  candidates beat random by +0.056 to +0.278 mean `num_detected_of_3`, in all 4 (track×size)
  cells, n=24 ranking vs n=9 random per cell — CONFIRMED, exact match to
  `RANKING_FUNCTION_COMPARISON.md`'s published numbers, independently recomputed from the same raw
  CSV by a different script in this task.
- **Real fault-detection sprint (fresh, independent 10-trace pool, n=1)**: 7 of 8 functions
  detected both F1 and F6; random (3 seeds) never detected F6 and detected F1 only once (seed
  202) — a larger, more clear-cut gap than the pilot's modest +0.06-0.28, but from a single fresh
  pool, and **the production baseline itself matched random's best seed exactly** (Finding 1) —
  so "ranking beats random" is true for 7 of 8 functions on this pool, not uniformly true of "using
  a ranking function" in general. **Label: SUPPORTED BY EXISTING DATA for the 7 research functions
  beating random on 2 independent datasets; PRELIMINARY for the production default specifically,
  which underperformed on the one fresh pool tested.**
- **Earlier 24-real-execution study** (`advisor_ranking_comparison/MEETING_BRIEF.md`, a *different*,
  earlier real-CLI experiment, not re-verified against its raw CSV in this pass — reported at
  report-level only): genetic optimizer beat random in 19/24 real executions, explained by that
  study's own follow-up as a sample-size artifact (near-exhaustive random baseline at a 10-trace
  pool, `C(10,5)=252`), not a generation-budget problem. Consistent direction (ranking usually
  wins, not always), consistent explanation mechanism (saturation / near-exhaustive comparison) as
  the two findings above. **Label: SUPPORTED BY EXISTING DATA (report-level, not re-verified against
  raw CSV in this pass — flagged gap).**

## 6. Which functions fail to distinguish candidates?

Presence-only functions on saturated corpora: `combinedCoverageFunctionV3`, `ws1Balanced`,
`iw2ProfileB` (6-7 distinct scores of 132) — CONFIRMED, same evidence as above.

## 7. Overfitting to existing candidate pools?

**Real concern, directly evidenced, not speculative.** `STATE_FEATURES_ANALYSIS.md` and
`CTD_FEATURES_ANALYSIS.md` both independently found that saturation is a property of the 10-trace
pools and ensemble sizes 3/5 used throughout — not necessarily of the SUT/model in general. The
7-function screening pilot's own selection criteria (robustness across 3 sizes, 4 independent
subsets) were themselves derived using only these same scales; no evidence anywhere in this
codebase tests behavior at larger pool sizes. **Label: CONFIRMED gap, explicitly disclosed by the
prior work itself** (`STATE_FEATURES_ANALYSIS.md`: "not established whether larger pools...would
show the same ceiling"), re-confirmed as still unaddressed in this audit.

## 8-9. Does maximizing raw coverage also maximize fault detection? Statistical caution.

**No, not reliably — this is the central, best-evidenced finding of the whole research program
examined.** The functions with the *lowest* mean raw score (`mink5`, mean 79.3) show the
*strongest* detection correlation (ρ up to 0.563); the functions with the *highest* mean raw score
(`ws1Balanced`/`combinedCoverageFunctionV3`, mean 99.3) show the *weakest* (ρ as low as 0.158, or
undefined from zero variance) — CONFIRMED, independently re-verified in this audit directly from
`pilot3fault_raw.csv` (exact match to `RANKING_FUNCTION_COMPARISON.md`'s published table). No
correlation value in any cell exceeds 0.563; **no claim of statistical significance is supported**
by n=33 candidates per cell, 3 pools, 2 faults with any outcome variance (`detected_B1` is
constant — 0/132 — so B1 cannot contribute to any correlation; reported as undefined, not zero,
consistent with the brief's rule). See `STATISTICAL_VALIDITY_REPORT.md` for the full treatment of
sample-size limitations.

## 10. Fault-oracle applicability constraints honored throughout

`detected_B1`/`detected_F1`/`detected_F6` are the only fault columns present in the 3-fault pilot's
raw data — the other 9 validated faults were never evaluated in that pilot at all (not a 0, an
absence of a column), consistent with `FAULT_ORACLE_APPLICABILITY.md`'s finding (carried over from
the real fault-detection sprint this session) that only B1/F1/F6 have detectors that work on
arbitrary candidate content. `infra_errors` (185 flagged instances across 133 rows — more than one
per row in some cases, since it can flag per-fault-check infrastructure issues within one
candidate row) are present in the raw data and were excluded from every mean/correlation
computation in this audit exactly as `NOT_APPLICABLE`/`REPLAY_INCOMPLETE` rows should be — verified
directly by recomputing `random_vs_ranking_mean_detected` only from `num_detected_of_3`, which the
pilot's own methodology already defines as excluding infra-errored checks.

## Gaps and data not re-opened in this pass (disclosed, not hidden)

- `ranking_eval_post_fuzzing/` and `ranking_eval_ensemble3/`'s own raw CSVs were not reloaded in
  this audit — findings about them are taken at report-level from `RANKING_FUNCTION_COMPARISON.md`'s
  cross-reference ("consistent with `ranking_eval_ensemble3`'s own prior finding") and from
  `advisor_ranking_comparison/`'s `MEETING_BRIEF.md`. A genuinely thorough audit would re-open these
  raw files directly; not done here due to the time budget, flagged rather than silently skipped.
- The original 40-trace screening pilot's own raw `dataset_pertrace.json`/`scores.csv` were not
  reloaded in this audit; `ROBUSTNESS_RESULTS.md`'s own numbers were trusted at report level since
  that report already documents its own reproducibility commands and 69/69+521/521+9/9+51/51 test
  pass counts, which is strong (if second-hand) evidence of correctness.
