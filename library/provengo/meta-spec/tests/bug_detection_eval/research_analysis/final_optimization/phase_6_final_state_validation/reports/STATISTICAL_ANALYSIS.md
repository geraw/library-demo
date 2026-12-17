# Statistical Analysis

Experimental unit: candidate pool. Two populations analyzed separately and never pooled together
(development pools are not independent evidence; mixing them would violate the brief's own
"never mix development and independent-validation pools" discipline).

## Development pools (n=11), all mandatory configs vs. A

| Comparison | W | T | L | Mean diff | Note |
|---|---|---|---|---|---|
| B vs A | 0 | 11 | 0 | 0.000 | exact tie, every pool |
| C vs A | 0 | 11 | 0 | 0.000 | exact tie (C's selection is literally identical to B's on 11/11 pools) |
| D vs A | 0 | 11 | 0 | 0.000 | exact tie |
| E vs A | 0 | 11 | 0 | 0.000 | exact tie |
| ALL SEVEN vs A | 0 | 11 | 0 | 0.000 | exact tie (selection identical to A on 11/11 pools) |
| F (M alone) vs A | 1 | 9 | 1 | 0.000 | mean ties A, but via a real 1-win/1-loss cancellation, not a pool-by-pool match |
| G (U alone) vs A | 1 | 6 | 4 | −0.455 | net loser |

With 0 or near-0 nonzero differences for B/C/D/E/ALL-SEVEN, no significance test is meaningful or
reported for those rows (a Wilcoxon test on all-zero differences is undefined/trivial p=1).

## Independent validation pools (n=15), challenger (B) vs. A -- the primary confirmatory test

Source: `data/statistical_analysis_p6.json`.

| Metric | Value |
|---|---|
| Mean A | 3.667 |
| Mean challenger | 3.733 |
| Wins (challenger > A) | 3 |
| Ties | 10 |
| Losses (challenger < A) | 2 |
| Mean difference (challenger − A) | **+0.067** |
| SD of differences | 0.594 |
| Wilcoxon signed-rank (n=5 nonzero) | statistic=6.0, **p=1.0** |
| Pre-registered non-inferiority margin | 0.5 |
| One-sided 95% lower bound on mean diff | **−0.185** |
| **Non-inferiority established?** | **Yes** (−0.185 ≥ −0.5) |

## What this does and does not establish

- **Does establish**: under the pre-registered non-inferiority criterion (decided before any
  Phase-6 pool existed), the 2-feature challenger is non-inferior to the original five on
  independently-generated pools. The point estimate of the difference is slightly positive
  (+0.067), not negative.
- **Does not establish**: that the challenger is statistically significantly *better* than A
  (p=1.0 gives no basis for that) or that it is *provably identical* in the limit (a
  non-significant result is not evidence of exact equivalence, same caveat every prior phase in
  this campaign has stated). With only 5 non-zero paired differences out of 15 pools, this study
  has limited power to detect a small true difference in either direction.
- **Power note**: 10 of 15 pools tied exactly (plus several more tying on detected-fault count
  via different ensembles) -- as in Phase 4's own validation, high tie rates compress the usable
  signal. A study aiming to resolve a difference this small with a formal significance test would
  need substantially more than 15 pools.
- **Combined picture**: development pools gave a perfect 0W/11T/0L tie; independent pools gave a
  more realistic, slightly-favorable-but-noisy 3W/10T/2L split that still clears the
  pre-registered non-inferiority bar. The two results are consistent with each other (neither
  contradicts the other), and the independent result is the one that should be trusted for any
  real deployment decision, per this phase's own design.
