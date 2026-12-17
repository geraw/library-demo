# Correction: the "HY2 optimizer underperformance" finding was wrong — analysis-script bug, not optimizer or scoring behavior

Found during the follow-up critical review (2026-11-18), before any further experiment design was
finalized. **The original `EXPERIMENT_RESULTS.md` §4 and `FINAL_RECOMMENDATIONS.md` claim that
`hy2ProfileBLinearRankingFunction` consistently underperformed the exhaustive baseline's mean, and
never reached the true maximum, was incorrect.** The real optimizer's behavior for HY2 is, in
fact, unremarkable and excellent - see corrected table below.

## Root cause

`scripts/exhaustive_baseline.js` wrote each row's 5-trace combo indices as a **comma-joined,
quote-wrapped** CSV field, e.g. `"0,1,2,3,4",90,85,...`. `scripts/optimizer_vs_exhaustive.js`
re-read that CSV with a naive `line.split(",")` that does not understand CSV quoting - it split
the quoted indices field on its own internal commas too, shifting every subsequent column
(including every ranking-function score) left by up to 4 positions. The header-to-column mapping
(`header.indexOf(fn)`) then pointed every function at the wrong values - for several functions,
at fragments of the *indices themselves* rather than any score (visible directly: the "scores"
read back for `ws1BalancedRankingFunction` were small integers like 1-6, impossible for a 0-100
ranking function).

Critically, **`pool*_exhaustive_summary.json`** (written by `exhaustive_baseline.js` directly from
its in-memory score arrays, never via the CSV text) **was always correct** - this is what caught
the bug: its real per-function mean/max for HY2 (pool 1: mean=67.6, max=86.8) did not match the
corrupted `optimizer_vs_exhaustive.csv`'s numbers (mean=91.8, max=100 - actually `mink2`'s real
numbers, misaligned onto the wrong row).

## Fix

`exhaustive_baseline.js` now joins combo indices with `|` instead of `,` and no longer quotes the
field, so a plain `line.split(",")` is safe. All three pools' `pool*_exhaustive.csv` files were
regenerated (same underlying exhaustive computation, same 252 ensembles per pool - only the CSV
text format changed); `optimizer_vs_exhaustive.js` needed no code change once the CSV it reads
was fixed. Re-verified directly against the never-wrong summary JSONs and against the real
per-run scores for all three pools (see table below) before trusting it again.

## Corrected finding

For **all 8 functions, on all 3 pools**, the real genetic optimizer's achieved score is **exactly
equal to the true exhaustive maximum** among all 252 possible 5-trace ensembles - not just the 6
previously reported. There is no optimizer-quality problem with `hy2ProfileBLinearRankingFunction`
(or with any other function) in this configuration.

| Function | Pool1 mean/max/real | Pool2 mean/max/real | Pool3 mean/max/real |
|---|---|---|---|
| ws1BalancedRankingFunction | 96.9/100.0/**100.0** | 99.8/100.0/**100.0** | 98.2/100.0/**100.0** |
| mink2RankingFunction | 91.8/100.0/**100.0** | 98.5/100.0/**100.0** | 93.7/100.0/**100.0** |
| mink3RankingFunction | 86.2/96.7/**96.7** | 95.6/100.0/**100.0** | 87.1/100.0/**100.0** |
| mink5RankingFunction | 74.0/90.0/**90.0** | 88.0/94.0/**94.0** | 73.9/88.0/**88.0** |
| iw2ProfileBRankingFunction | 96.1/100.0/**100.0** | 99.8/100.0/**100.0** | 97.0/100.0/**100.0** |
| hy2ProfileBLinearRankingFunction | 67.6/86.8/**86.8** | 85.0/96.4/**96.4** | 66.9/82.0/**82.0** |
| hy3ProfileALogRankingFunction | 81.5/93.7/**93.7** | 91.9/97.6/**97.6** | 82.9/94.7/**94.7** |
| combinedCoverageFunctionV3 | 96.9/100.0/**100.0** | 99.8/100.0/**100.0** | 98.2/100.0/**100.0** |

(real == max in every single cell)

## What this changes

- `EXPERIMENT_RESULTS.md` §4 and its summary are corrected to match this table.
- `FINAL_RECOMMENDATIONS.md`'s "HY2 is the one real exception" headline is withdrawn. The
  corrected, much simpler finding - **the optimizer finds the literal global optimum for every
  function, every pool, every time** - *reinforces* the already-correct recommendation to use a
  harder configuration (it shows the 252-ensemble search space at this pool/ensemble size is too
  small for genetic search to be meaningfully exercised at all, let alone for ranking functions to
  be distinguished by how well the optimizer serves them).
- No change to any State/CTD coverage number (those were computed independently by
  `record_run.js` directly from the real ensembles, never via the broken exhaustive CSV path, and
  remain correct) or to any CLI-vs-Node score-match result.
- No production code, ranking formula, or CTD/State definition was touched - this was entirely a
  bug in this evaluation's own post-hoc CSV re-parsing script.
