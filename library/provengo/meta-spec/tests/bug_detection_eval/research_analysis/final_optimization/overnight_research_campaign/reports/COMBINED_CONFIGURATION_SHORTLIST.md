# Combined Configuration Shortlist (Part 10) — updated with complete 12-pool results

## Still no configuration change is recommended — but the evidence picture is now much richer
With all 12 pools now resolved across three independent selection mechanisms (8 real ranking
functions, CTD-only, Phase-9-feature-set config C), several real, non-forced signals exist, but
**none individually clears a defensible significance bar** (see `STATISTICAL_ANALYSIS.md`). Per
Part 10's explicit instruction not to force a combined optimum: **the frozen baseline
(`hy3ProfileALog`, 50/50 State/CTD, `PILOT_PROFILE_A` intra-state weighting, size 5, deterministic
tie-break) is retained, unchanged.**

## Updated shortlist of real leads, ranked by how close each came to a defensible signal
| Candidate | Status | Evidence |
|---|---|---|
| Phase-9 5-feature config (baseline + `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` + 4 others) | **Most promising lead, not yet confirmed** | 5W/5T/1 trade/1L vs. the 2-feature baseline across all 12 pools; sign test p≈0.219 — closest to significance of anything tested this session |
| CTD-only (0% State) | **Real, striking, mixed** | 2 clear wins (one detecting both rare faults at once, 7 total faults — the single best result this session), 5 losses (each by 1, always a common fault), 3 ties, 2 trades |
| `hy3ProfileALog` vs. Production | **Real small edge, not significant** | 3W/7T/2L, mean 4.000 vs. 3.833, sign-test p=1.0 |
| `mink3RankingFunction` | **Numerically highest mean (4.167), not tested further** | Highest raw mean across the 8 functions on these 12 pools; no dedicated paired comparison run against `hy3ProfileALog` beyond what's in `RANKING_FUNCTION_COMPARISON.md`'s table |
| Individually-reweighted 2-feature intra-state variants (Part 7) | **Settled null** | 0/12 pools change selection under any tested weight split |

## Why this is still the right amount of caution
Even the strongest lead (the Phase-9 feature re-test) sits at p≈0.219 — informative, worth pursuing,
but not a result to act on by changing the frozen configuration. The brief explicitly warns against
declaring a global optimum or proven superiority without sufficient evidence; nothing here clears
that bar, including the most interesting finding (CTD-only's rare-fault performance), which is
reported as a lead for `NEXT_RESEARCH_STEPS.md`, not a recommendation.
