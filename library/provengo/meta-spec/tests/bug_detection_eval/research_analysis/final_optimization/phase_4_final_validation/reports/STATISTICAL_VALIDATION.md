# Statistical Validation

Experimental unit: candidate pool (n=10, independent, fresh). All comparisons paired. Source: `data/statistical_analysis.json` (computed by `src/statistical_analysis.py` from `data/primary_results.json`, not re-derived by hand).

## Primary metric: mean distinct faults detected (applicable set = 9 faults, C1 excluded)

| Method | Mean | Median |
|---|---|---|
| Winner (hy3ProfileALog) | 4.3 | 4 |
| Runner-up (hy2ProfileBLinear) | 4.1 | 4 |
| Production (combinedCoverageFunctionV3) | 3.8 | 4 |
| Random | 3.5 | 4 |

## Paired comparisons

| Comparison | Wins | Ties | Losses | Mean diff | SD diff | Test | n (nonzero) | p-value |
|---|---|---|---|---|---|---|---|---|
| Winner vs Runner-up | 2 | 7 | 1 | +0.2 | 0.79 | Wilcoxon signed-rank | 3 | 0.75 |
| Winner vs Production | 4 | 6 | 0 | +0.5 | 0.71 | Wilcoxon signed-rank | 4 | 0.125 |
| Winner vs Random | 5 | 5 | 0 | +0.8 | 1.23 | Wilcoxon signed-rank | 5 | 0.0625 |

**None of the three comparisons reach significance at alpha=0.05.** Multiple-comparison correction was not applied because none crossed the uncorrected threshold in the first place — applying one would only push all three further from significance, so the conclusion ("none significant") is unaffected and stated plainly rather than papered over with an unnecessary correction.

## What this does and does not establish

- **Does not establish:** that the winner is statistically significantly better than production, random, or the runner-up. The p-values (0.75, 0.125, 0.0625) do not permit that claim at n=10.
- **Does establish:** the winner had **zero losses** to production and **zero losses** to random across all 10 independent pools (it either won or tied every single time against each). Against the runner-up it has exactly one loss (pool 9) out of ten. This is a real, observed, directionally consistent pattern — worth reporting as PRELIMINARY/SUPPORTED-BY-TREND evidence, explicitly distinguished from a statistically confirmed finding.
- A non-significant result is **not** evidence of equivalence either — with n=10 pools and effect sizes this small, the study is underpowered to detect a real but modest difference. "Inconclusive" is the honest label for winner-vs-production and winner-vs-random; "practically equivalent" is a fair characterization only for winner-vs-runner-up, where the win/tie/loss split (2/7/1) is itself close to a coin flip in the non-tied cases.

## Power note (qualitative, not a formal calculation)

7 of 10 pools tied exactly for winner-vs-runner-up, and 6 of 10 tied for winner-vs-production — high tie rates compress the usable signal to a handful of non-zero paired differences, which is why even a 0-loss record does not reach significance. A confirmatory study aiming to detect an effect of this size would need substantially more than 10 pools, or a change that produces fewer ties (e.g. a secondary tie-break by a different criterion), to have a realistic chance of reaching p<0.05.
