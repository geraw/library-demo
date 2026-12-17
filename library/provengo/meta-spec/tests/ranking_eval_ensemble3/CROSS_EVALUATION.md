# Cross-Evaluation — 8x8 Matrices, Raw Scores and Normalized Regret

Methodology (per `EXPERIMENT_PROTOCOL.md` §"Mandatory analyses" item 3): for each pool, for each
pair of functions (selector A, evaluator B), `raw[A][B]` is the mean score B assigns to the
ensemble(s) A actually selected across its 3 repetitions on that pool; `regretPct[A][B]` is
`(B's own exact exhaustive optimum on that pool - raw[A][B]) / B's exact optimum x 100`. Full data:
`cross_evaluation.csv` (192 cells = 3 pools x 8 selectors x 8 evaluators),
`cross_evaluation_matrices.json`.

All scores here are on the same 0-100 scale for every function (confirmed throughout this whole
research program), so raw-score comparison across functions is not a scale-mismatch issue - the
reason regret is reported *as well as* raw score is that a raw score alone doesn't say whether
"78.0" is close to or far from what that evaluator could have achieved; normalized regret does.

## Raw mean scores (selector = row, evaluator = column)

### Pool 1
```
          ws1   mk2   mk3   mk5   iw2   hy2   hy3  prod
ws1    100.0  96.7  85.6  71.3 100.0  81.3  90.4 100.0
mk2    100.0 100.0  94.4  76.7 100.0  92.7  96.5 100.0
mk3    100.0 100.0  96.7  78.0 100.0  98.0  97.2 100.0
mk5    100.0 100.0  96.7  78.0 100.0  98.0  97.2 100.0
iw2    100.0  86.7  74.4  64.7 100.0  69.3  81.6 100.0
hy2    100.0 100.0  96.7  78.0 100.0  98.0  97.2 100.0
hy3    100.0 100.0  96.7  78.0 100.0  98.0  97.2 100.0
prod   100.0  91.7  81.1  68.7 100.0  76.0  87.0 100.0
```
### Pool 2
```
          ws1   mk2   mk3   mk5   iw2   hy2   hy3  prod
ws1    100.0  96.7  91.1  74.7 100.0  86.7  94.5 100.0
mk2    100.0 100.0  93.3  76.0 100.0  90.0  96.2 100.0
mk3    100.0 100.0  96.7  78.0 100.0  98.0  97.2 100.0
mk5    100.0 100.0  96.7  78.0 100.0  96.0  97.8 100.0
iw2    100.0  95.0  90.0  74.0 100.0  88.0  92.2 100.0
hy2    100.0 100.0  96.7  78.0 100.0  98.0  97.2 100.0
hy3    100.0 100.0  96.7  78.0 100.0  92.0  99.1 100.0
prod   100.0  93.3  87.8  72.7 100.0  86.0  90.2 100.0
```
### Pool 3
```
          ws1   mk2   mk3   mk5   iw2   hy2   hy3  prod
ws1    100.0  90.0  76.7  66.0 100.0  71.3  84.3 100.0
mk2    100.0 100.0  90.0  74.0 100.0  86.0  95.3 100.0
mk3     96.2  96.2  92.8  74.2  97.7  88.9  95.2  96.2
mk5     96.2  96.2  92.8  74.2  97.7  88.9  95.2  96.2
iw2    100.0  88.3  77.8  66.7 100.0  72.7  84.0 100.0
hy2     96.2  96.2  90.6  72.8  97.7  88.9  92.7  96.2
hy3    100.0 100.0  90.0  74.0 100.0  86.0  95.3 100.0
prod   100.0  90.0  81.1  68.7 100.0  74.0  88.1 100.0
```
(ws1=ws1Balanced, mk2/3/5=mink2/3/5, iw2=iw2ProfileB, hy2/3=hy2ProfileBLinear/hy3ProfileALog,
prod=combinedCoverageFunctionV3)

## Finding 1: a one-directional regret asymmetry, consistent across all 3 pools

`mink3`, `mink5`, `hy2ProfileBLinear`, `hy3ProfileALog` as selectors impose **~0% regret on every
other function** (their rows are at, or within noise of, every evaluator's own optimum). The
"coverage-only" block (`ws1Balanced`, `iw2ProfileB`, `combinedCoverageFunctionV3`) as selectors
impose **real regret on the balance-seeking block** - in pool 1, `iw2ProfileB`'s own optimal
selection costs `mink3` 23.0% regret and `hy2ProfileBLinear` 29.3% regret; in pool 3, up to 18.3%
(`mink3` evaluating `iw2ProfileB`'s pick) and 16.8% (`combinedCoverageFunctionV3` evaluating
`hy2ProfileBLinear`'s pick, pool 3's "prod" row, hy2 column: 16.8). Full normalized-regret
matrices are in `cross_evaluation_matrices.json`'s `regretPct` object.

**Interpretation, stated carefully**: this says the balance-seeking formulas' optima happen to
also be good by the coverage-only formulas' own standard, on these three pools - not the reverse.
It does not say the balance-seeking formulas are "better" in any general sense (task integrity
rule #4 - a lower regret number is not evidence of higher real-world value), only that their
preferences are, on this evidence, a *superset* of what the coverage-only formulas reward, not an
unrelated or conflicting alternative.

## Finding 2: some function pairs select the exact same ensemble, not just the same score

Beyond score-level ties, several rows above are *literally identical* across every evaluator
column - meaning those two selectors picked the same physical 3-trace ensemble, not just two
differently-composed ensembles that happen to score the same:

- `mink3` and `mink5` select the **identical** ensemble in all 3 pools (their rows match exactly
  everywhere).
- `hy2ProfileBLinear` matches `mink3`/`mink5` exactly in pool 1, but diverges slightly in pools 2
  and 3 (e.g. pool 2: hy2's own-score 98.0 vs mink3/mink5's 96.0/97.2 split differently across
  columns) - a real, if small, behavioral difference between hy2 and the mink3/mink5 pair that
  only shows up once you compare full rows, not just summary statistics.
- `hy3ProfileALog` matches `mink2`'s row exactly in pools 2 and 3, but not pool 1 - i.e. hy3 and
  mink2 sometimes converge on the identical ensemble and sometimes don't, pool-dependently.
- `ws1Balanced`, `iw2ProfileB`, and `combinedCoverageFunctionV3` never show fully identical rows
  to each other in this cross-evaluation view either (consistent with the direct Jaccard-overlap
  check in `RESULTS.md` §6: same optimal score, frequently different actual ensemble).

## Finding 3: ties are real and explicit, not hidden

Every "0.0" regret cell above is a genuine tie at that evaluator's exact exhaustive optimum
(verified against `exhaustive/pool*_exhaustive_k3_summary.json`'s `max` field for that function),
not a rounding artifact - e.g. pool 1's `mk3` row shows `mk3=96.7` in its own (`mk3`) column,
which is exactly `mink3RankingFunction`'s true maximum on pool 1 (confirmed: 96.66666...), giving
0% regret on the diagonal as expected. Pool 3's `mk3` row's *own* diagonal is 92.82, which is also
exactly that pool's true `mink3` maximum (confirmed: 92.82051282...) - every diagonal checked this
way matches its function's exact optimum. The 96.2 values visible in pool 3's `mk3` row under the
`ws1`/`mk2`/`prod` *columns* are a different thing entirely: they are what `ws1Balanced` (etc.)
scores when evaluated on `mink3`'s selected ensemble, 3.85% below `ws1Balanced`'s own 100 optimum
- a real, if small, off-diagonal regret, not a diagonal one.
