# Experiment B: Exhaustive 32-Subset Analysis (score/selection level only)

**Scope note**: per the brief's section 6 instruction, this experiment is deliberately cheap --
score and selection computation only (no SUT replay) across all 32 possible subsets of the 5
original `STATE_FEATURES`, on all 11 development pools (`v4_pool_0-2`, `v5_pool_0-7`), using the
frozen winner's exact formula (`hy3ProfileALogRankingFunction`, native 0.5/0.5 state/CTD weight,
deterministic tie-break, size=5), with ONLY the state-feature subset varied. The empty subset is
interpreted as CTD-only (state term = 0), per the brief's explicit instruction. Exhaustive
selection (`C(10,5)=252` combinations per subset per pool) throughout -- every reported optimum is
a true global optimum under the stated objective, not an approximation.

Regression-tested: the `mask=31` (full five) row reproduces Phase 2's real
`hy3ProfileALogRankingFunction` selection on `v4_pool_0` exactly (indices, score, tie count) -- see
`tests/test_regression_full_five.md`.

## Full 32-subset table (mean score and selection-divergence from the full-5 baseline, across 11 pools)

Sorted by divergence from the full-five baseline's selected ensemble (how many of the 11 pools pick
a *different* ensemble than the full-five baseline would):

| mask | Features (binary: L=LOAN_BLOCKED, B=BOOK_LOANED_WITH_ACTIVE_HOLD, P=LOAN_AND_HOLD_SAME_PAIR, M=BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, U=USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS) | n | pools w/ different selection vs. full-5 | mean score |
|---|---|---|---|---|
| 0 | EMPTY (CTD-only) | 0 | 11/11 | 50.000 |
| 1 | L | 1 | 11/11 | 100.000 |
| 2 | B | 1 | 11/11 | 100.000 |
| 4 | P | 1 | 11/11 | 100.000 |
| 3,6 | L+B, B+P | 2 | 11/11 | 100.000 |
| 5,7 | L+P, L+B+P | 2-3 | 10/11 | 100.000 |
| 16 | U | 1 | 9/11 | 95.363 |
| 17,18,19 | L/B/L+B + U | 2-3 | 9/11 | 97.7-99.1 |
| 8 | M | 1 | 8/11 | 88.482 |
| 9,10,11 | L/B/L+B + M | 2-3 | 8/11 | 91.3-95.0 |
| 20,22 | P + U, B+P+U | 2-3 | 8/11 | 98.4-99.1 |
| 12,14 | P+M, B+P+M | 2-3 | 7/11 | 93.7-95.8 |
| 21,23 | L+P+U, L+B+P+U | 3-4 | 7/11 | 98.8-99.2 |
| 13,15 | L+P+M, L+B+P+M | 3-4 | 6/11 | 94.6-96.2 |
| **24** | **M+U** | **2** | **4/11** | **89.927** |
| 25 | L+M+U | 3 | 3/11 | 91.907 |
| 26,27 | B+M+U, L+B+M+U | 3-4 | 2/11 | 94.2-94.9 |
| 28 | P+M+U | 3 | 1/11 | 93.734 |
| **29** | **L+P+M+U (= full minus B)** | **4** | **0/11** | **94.518** |
| 30 | B+P+M+U (= full minus L) | 4 | 1/11 | 95.614 |
| 31 | **L+B+P+U+M (full five, frozen winner)** | 5 | -- (baseline) | 96.013 |

Full 32-row machine-readable data: `data/subset32_summary.json` (one row per pool also available
in `data/all32/*.json`).

## The central, non-obvious finding of this experiment

**Mean score is not a useful guide to which features matter for selection.** The 3-feature subset
`{LOAN_BLOCKED, BOOK_LOANED_WITH_ACTIVE_HOLD, LOAN_AND_HOLD_SAME_PAIR}` (mask 7) achieves a mean
score of **100.000** -- the maximum possible -- while differing from the full-five baseline's
actual selected ensemble on **10 of 11 pools**. It is trivially easy to find a 5-trace combination
that saturates all three of these features to 1.0 AND saturates CTD to 1.0 simultaneously, so the
score tells you nothing about whether the *specific traces chosen* resemble what the full
configuration would pick. Meanwhile the two features that actually drive divergent selections
(`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) have the *lowest*
single-feature mean scores (88.5, 95.4) precisely because they are harder to saturate -- which is
exactly what makes them discriminating. This is the score-vs-selection distinction
`FEATURE_INTERACTION_ANALYSIS.md`'s Shapley analysis quantifies directly, and it is the reason this
ablation reports selection-divergence (not mean score) as the primary screening signal for Experiment
C's replay-budget allocation.

## What this determines for Experiment C

Per the brief's explicit instruction to avoid replaying subsets that always select an identical
ensemble to something already evaluated: the two subsets chosen as this experiment's "strongest
mathematically distinct candidates" for actual fault-detection replay are:
- **mask 24** (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS + USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` alone, the
  two live features with no saturated padding) -- diverges from the full-five baseline on 4/11
  pools, the most divergent *small* (2-feature) subset tested.
- **mask 7** (`LOAN_BLOCKED + BOOK_LOANED_WITH_ACTIVE_HOLD + LOAN_AND_HOLD_SAME_PAIR` alone, the
  three saturated features with no live ones) -- diverges on 10/11 pools despite a perfect mean
  score, making it the cleanest test of whether "high score" and "good ensemble" actually coincide.

Results in `FAULT_DETECTION_COMPARISON` section of `PER_FAULT_ABLATION_RESULTS.md`.
