# All Ranking Functions — Stability Results (brief §3)

## Honest scope statement

Target was all 7 research functions × ≥10 repeats, "if computationally inexpensive." Measured
cost under this phase's actual system load (concurrent with the fault adapters and the tie-
breaking experiment, both also running real SUT replays) was 56s–160s per run, well above the
~56.5s/run Phase 2 measured in isolation. By the time this report was written, **4 of 7
functions reached meaningful repeat counts** (`ws1BalancedRankingFunction`: 13 repeats merged
from Phase 2 + this phase; `mink2RankingFunction`: 10; `mink3RankingFunction`: 10;
`mink5RankingFunction`: 7 of a targeted 10) plus the production function
`combinedCoverageFunctionV3` (3, from Phase 2, reused not rerun). **`iw2ProfileBRankingFunction`,
`hy2ProfileBLinearRankingFunction`, and `hy3ProfileALogRankingFunction` had not yet started** when
this report was finalized — the batch script (`scripts/run_stability_all7.sh`) was left running in
the background and may have produced more data after this report was written; `data/
stability_analysis.json` always reflects the latest run of `scripts/analyze_stability.py` and
should be re-run to pick up anything collected after this point. This is reported as a real,
disclosed limitation, not papered over — "a small real result beats a large unfinished one."

All ensembles canonicalized by POOL TRACE INDEX (sorted tuple, via content hash — not file order),
so a different trace ORDER within an identical selection is correctly NOT counted as a different
ensemble. All score comparisons are EXACT (the optimizer's own full-precision printed score, not
rounded) — `exact_score_ties_among_discovered` counts how many of the repeats tied the single
best score bit-for-bit.

## Results

| Function | Repeats | Distinct ensembles | Exact ties among discovered | Mean pairwise Jaccard between distinct selections |
|---|---|---|---|---|
| `combinedCoverageFunctionV3` (production) | 3 | 3 | 3/3 | 0.30 |
| `ws1BalancedRankingFunction` (production's mathematical twin) | 13 | **11** | 13/13 | 0.28 |
| `mink2RankingFunction` | 10 | **3** | 10/10 | 0.50 |
| `mink3RankingFunction` | 10 | 4 | 10/10 | 0.45 |
| `mink5RankingFunction` | 7 (of 10 targeted) | **6** | 7/7 | 0.44 |

## What this confirms, and what's genuinely new versus the prior audit

**Confirmed, upgraded from n=3-per-function to n=7–13**: EVERY function checked selects a
DIFFERENT ensemble across repeated runs despite an EXACT tie in the reported score, every single
time — 100% of 43 total repeats across 5 functions tied exactly, and no function selected the
SAME ensemble on every repeat. This is now the strongest-evidenced finding in the whole ranking-
function research line.

**Genuinely new**: the DEGREE of instability varies substantially and non-trivially by function.
`mink2RankingFunction` found only 3 distinct ensembles across 10 repeats (it keeps re-finding a
small set of equally-good solutions), while `ws1BalancedRankingFunction` — production's exact
mathematical twin — found 11 DIFFERENT ensembles across 13 repeats (it almost never repeats
itself). `mink5RankingFunction` is similarly volatile (6 distinct in only 7 repeats). This was NOT
visible in the prior audit's n=3 probe and is a materially more specific, actionable finding than
"tie-breaking exists" — it suggests the OPTIMIZER'S search behavior interacts differently with
each function's score landscape (how many near-ties it creates, how flat the optimum is), which
is itself worth its own small follow-up rather than being treated as one uniform phenomenon
affecting all functions equally.

## What is still unknown (PRELIMINARY / UNKNOWN)

- Whether `iw2ProfileBRankingFunction`, `hy2ProfileBLinearRankingFunction`, and
  `hy3ProfileALogRankingFunction` show the same pattern — not yet measured.
- Whether this instability pattern holds at a different ensemble size (only size 3 was tested) or
  on a different candidate pool (only `fresh_pool.json`'s 10 traces were used, per brief §3's "use
  existing candidate pools only, start with one pool").
- Whether `mink2`'s comparatively higher stability is a property of its formula (e.g. a coarser,
  more-saturating scoring function with fewer near-ties) or coincidental to this one pool — needs
  a second independent pool to tell apart.
