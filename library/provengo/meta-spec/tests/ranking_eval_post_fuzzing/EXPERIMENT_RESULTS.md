# Experiment Results — Post-Fuzzing Ranking Function Evaluation

72/72 planned real executions completed (3 pools x 8 functions x 3 repetitions), zero permanent
failures, zero genuine CLI-vs-independent-recomputation score mismatches. Two data-quality issues
were found and fixed *during* the run and are documented separately, in full, because both are
directly relevant to trusting the numbers below:

- `INCIDENT_large_file_io_corruption.md` — 2 of the first 8 CLI-written ensemble files (~170-190MB
  each) had trailing I/O garbage; both were caught by a JSON-parse check before being trusted, and
  succeeded cleanly on a one-time automatic retry. Not a scoring/Rhino/ranking-function bug.
- A bug in **this evaluation's own** trace-identity hashing (not in `ensemble-code.js`): hashing
  each event including its serialized Rhino `callback` field produced a different hash for the
  "same" trace between the pool file and the ensemble file (the callback's embedded `HashSet`
  serializes in JVM-identity-hash order, which differs between separate CLI invocations). Fixed by
  excluding `callback` from the hash; verified on a concrete example (ensemble trace matched pool
  index 2 once `callback` was excluded, confirming the trace content itself was always correct -
  only the identity-matching was broken). All 72 records were repaired in place from the original
  saved files - no CLI call was re-run for this fix.

## 1. Coverage: saturated for most functions

| Function | n | state_mean | ctd_mean | ownScore_mean | ownScore_std |
|---|---|---|---|---|---|
| ws1BalancedRankingFunction | 9 | 100 | 100 | 100 | 0 |
| mink2RankingFunction | 9 | 100 | 100 | 100 | 0 |
| mink3RankingFunction | 9 | 100 | 100 | 98.89 | 1.57 |
| mink5RankingFunction | 9 | 100 | 100 | 90.67 | 2.49 |
| iw2ProfileBRankingFunction | 9 | 100 | 100 | 100 | 0 |
| hy2ProfileBLinearRankingFunction | 9 | 100 | 100 | 88.40 | 5.99 |
| hy3ProfileALogRankingFunction | 9 | 100 | 100 | 95.32 | 1.65 |
| combinedCoverageFunctionV3 (production) | 9 | 100 | 100 | 100 | 0 |

**State Coverage and CTD Coverage are 100% for every one of the 72 runs, for every function.**
At this difficulty level (26-unit CTD universe, 10-trace pools, 5-trace ensembles,
`--max-length 80`), raw coverage does not distinguish any function from any other - full
coverage is reachable by all of them. This is itself a finding (Integrity Check #4/#5 apply
directly): it does **not** mean the functions are equivalent, only that *this configuration* is
too easy to separate them on coverage alone. The real separation shows up in each formula's own
internal score (next section), which encodes more than raw coverage (repetition/balance terms).

Full per-feature/per-unit detail: `coverage_breakdown.csv`.

## 2. Score correlation (do functions "agree" on which ensembles are good?)

`score_correlation.csv` / `plots/04_score_correlation_heatmap.png`. Three functions
(`ws1BalancedRankingFunction`, `iw2ProfileBRankingFunction`, `combinedCoverageFunctionV3`) scored
**exactly 100 on every one of the 72 real selected ensembles** - their correlation with anything
else is mathematically undefined (reported as `"constant"`, not 0 or NaN-as-zero) and shown blank
in the heatmap, not as "no correlation".

Among the four functions that actually vary (MINK2/3/5, HY2, HY3), correlations are **positive
and substantial** (0.67-0.97), e.g. MINK5 vs HY2 r=0.97, MINK5 vs HY3 r=0.97, MINK3 vs HY3 r=0.88.
MINK2 is the least correlated with the others (0.67-0.82) - the closest thing to a distinct signal
among the research functions.

## 3. Ensemble selection: real diversity, with a nuance

`ensemble_overlap.csv`, `unique_ensemble_summary.json`, `plots/03_ensemble_overlap_heatmap.png`.

- Pool 1: 16 unique ensembles out of 24 runs (max duplicate count 4). Pool 2: 20/24 (max dup 2).
  Pool 3: 18/24 (max dup 4). Different functions do select meaningfully different 5-trace subsets
  from the same 10-trace pool - this is not one function dominating all the others' choices.
- **Important nuance, found directly in the data**: within a single pool, all 3 repetitions of
  the *same* function always reached the *same score* (24/24 pool-function cells had zero score
  variance across reps) but selected **different specific ensembles every single time** (0/24
  cells had the same trace-set across all 3 reps). In other words: for this configuration, the
  genetic optimizer is empirically score-deterministic but not ensemble-deterministic - there are
  multiple distinct 5-trace subsets tying at the same (often-optimal) score, and which one gets
  returned still depends on uncontrolled optimizer randomness. This is consistent with, and
  sharpens, the "no verified seed control" caveat in `EXPERIMENT_PROTOCOL.md`: it is not that
  scores are unstable run-to-run (they were not, here), it is that the *identity* of the selected
  suite is not reproducible even when its score is.

## 4. Optimizer vs. exhaustive baseline (same pool, same objective)

**Corrected 2026-11-18 - see `CORRECTION_hy2_optimizer_finding.md` for the full writeup.** The
original version of this section reported a "HY2 optimizer underperformance" finding that was
wrong - caused by a CSV-quoting bug in this evaluation's own `optimizer_vs_exhaustive.js` (not in
`ensemble-code.js`, not in the optimizer, not in any ranking formula). Corrected below.

`optimizer_vs_exhaustive.csv` (regenerated). For every real run, its own-formula score's
percentile within that exact pool's **exhaustive** 252-ensemble distribution for that exact
function:

| Function | mean percentile | hit exhaustive max | beat exhaustive mean |
|---|---|---|---|
| ws1BalancedRankingFunction | 13.8 | 9/9 | 9/9 |
| mink2RankingFunction | 58.2 | 9/9 | 9/9 |
| mink3RankingFunction | 90.9 | 9/9 | 9/9 |
| mink5RankingFunction | 96.7 | 9/9 | 9/9 |
| iw2ProfileBRankingFunction | 13.8 | 9/9 | 9/9 |
| hy2ProfileBLinearRankingFunction | 98.8 | 9/9 | 9/9 |
| hy3ProfileALogRankingFunction | 98.8 | 9/9 | 9/9 |
| combinedCoverageFunctionV3 | 13.8 | 9/9 | 9/9 |

**All eight functions, on all three pools, every repetition: the genetic optimizer's achieved
score is exactly equal to the true exhaustive global maximum** - verified directly against the
real per-run data (table in `CORRECTION_hy2_optimizer_finding.md`), not just the percentile
summary. There is no optimizer-quality problem with any function at this configuration.

The three functions with a low (13.8) mean percentile despite being "at the max" 9/9 times are not
a contradiction: for `ws1Balanced`/`iw2ProfileB`/`combinedCoverageFunctionV3`, *most* of the 252
exhaustive ensembles also score 100 (these formulas saturate easily), so tying the max is common,
not rare - percentile and "is it the literal maximum" answer different questions. This sharpens,
rather than contradicts, the §1 saturation finding: it is not just that the optimizer reaches full
coverage, it is that a large fraction of *all possible* 5-trace ensembles from a 10-trace pool
already do, for these three formulas - at this configuration there is essentially no selection
pressure left for the optimizer to exploit, for any of the eight functions. This is the strongest
single piece of evidence that the configuration itself, not the optimizer or any formula, is the
limiting factor - see `HARDER_EXPERIMENT_DESIGN.md`.

## 5. Failed runs and exclusions

Zero permanent exclusions. 2 of 72 runs needed one automatic retry (both succeeded on the second
attempt) due to the file I/O issue in §0/`INCIDENT_large_file_io_corruption.md`. No repetition is
missing; no value was estimated or fabricated.

## 6. Scientific limitations (restated from the protocol, now with concrete numbers)

- n=3 pools x 3 reps = 9 samples per function. No significance testing performed or implied.
- All numbers here are 26-unit-CTD-era; not comparable to any pre-redesign (72-unit) number.
- This is a coverage/selection-behavior study only - no bug-detection claim is made or implied by
  any number above.
