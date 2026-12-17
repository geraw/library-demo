# Statistical Analysis

Experimental unit: the candidate pool (n=11: `v4_pool_0-2`, `v5_pool_0-7`). All comparisons are
paired (every configuration evaluated on the identical 11 pools). Primary metric: distinct faults
detected per pool out of the frozen 9-fault primary denominator.

## Why formal significance testing is not meaningful here, and what is reported instead

For 5 of 7 ablation configurations (−LOAN_BLOCKED, −BOOK_LOANED_WITH_ACTIVE_HOLD,
−LOAN_AND_HOLD_SAME_PAIR, mask24), the paired difference from the full-five baseline is **exactly
zero on all 11 pools** — a degenerate case for any paired test (zero variance in the difference,
nothing to test). For the remaining 2 (−BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, mask7), the difference is
zero on 8 pools and exactly −1 on 3 pools; for −USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS, zero on 10 and
−1 on 1. A sign test (binomial) on these is technically computable but uninformative at n=3 and n=1
non-zero pairs — reporting a p-value here would overstate precision this sample cannot support.
This report follows the campaign-wide discipline (established in Phases 2-4) of never manufacturing
significance from too few independent observations: the honest statement is "0, 1, or 3 of 11
development pools show a loss," not a p-value.

## Win/Tie/Loss and effect size, paired against full_five (n=11)

| Configuration | W | T | L | Mean paired diff | Pools affected |
|---|---|---|---|---|---|
| −LOAN_BLOCKED | 0 | 11 | 0 | 0.000 | none |
| −BOOK_LOANED_WITH_ACTIVE_HOLD | 0 | 11 | 0 | 0.000 | none |
| −LOAN_AND_HOLD_SAME_PAIR | 0 | 11 | 0 | 0.000 | none |
| mask24 (M+U only) | 0 | 11 | 0 | 0.000 | none |
| −USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 0 | 10 | 1 | −0.0909 | `v5_pool_3` |
| −BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 0 | 8 | 3 | −0.2727 | `v4_pool_0`, `v5_pool_4`, `v5_pool_5` |
| mask7 (L+B+P only) | 0 | 8 | 3 | −0.2727 | `v4_pool_0`, `v5_pool_3`, `v5_pool_4` |

No configuration ever **wins** against the full-five baseline anywhere in this ablation — consistent
with the brief's section 11 framing (parsimony is a tie-breaker among equivalent options, never a
route to outperforming the full set).

## Multiple-comparison awareness

Seven configurations were compared against one baseline (5 LOO + mask7 + mask24). No formal
correction (e.g. Bonferroni) is applied, because none of the "effects" reported are p-values in the
first place — they are exact, deterministic, real-replay-measured counts (not samples from a
noisy process subject to a false-positive rate). The relevant caution is not multiple-testing
inflation but **generalization**: all 7 comparisons share the same 11 development pools, so a
pattern consistent across all 7 (precisely what is observed: L/B/P individually and jointly
harmless, M/U individually and jointly load-bearing) is better-triangulated evidence than any one
comparison alone, but it is still evidence from one fixed corpus, not from independent sampling.

## Why the LOO and mask7/mask24 experiments agree, not just coincide

The result is internally consistent across two independently-designed experiments on the same
pools: removing M or U *individually* (LOO) costs faults on 3/11 and 1/11 pools respectively;
removing *both at once* (mask7, which is "all five minus M minus U") costs faults on 3/11 pools —
not 4/11 or more, because the specific pools affected overlap substantially (`v4_pool_0`,
`v5_pool_4` appear in both the M-alone and the joint-removal loss sets). Keeping *only* M and U
(mask24) costs nothing anywhere. This triangulation — three different lenses on the same five
features converging on the same two-feature split — is the strongest form of evidence this
ablation's budget can produce, short of independent-pool confirmation (see
`INDEPENDENT_CONFIRMATION_PROTOCOL.md`).

## Explicit limitation

n=11 is small, all 11 pools come from the same `provengo sample` generation process used throughout
Phases 2-5 of this campaign, and 3 of the 9 primary-inventory faults (B1, C3, and — on several pools
— F3/B2) show zero variance across every single configuration tested in this ablation, meaning
the entire observed effect is carried by F1, F6, and the F4 applicability boundary. A different
candidate-generation corpus could in principle surface a scenario where `LOAN_BLOCKED`,
`BOOK_LOANED_WITH_ACTIVE_HOLD`, or `LOAN_AND_HOLD_SAME_PAIR` does matter — this ablation can only
report that none of the 11 pools tested exercised such a scenario, not that none exists.
