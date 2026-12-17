# Per-Fault Final Results — 10 Independent Pools, Primary Size-5 Comparison

Counts across all 4 methods × 10 pools (40 evaluations per fault). Full 6-status vocabulary; NOT_APPLICABLE and NOT_EVALUATED are never recoded as misses; REPLAY_ERROR is never recoded as a detection or a miss.

| Fault | DETECTED | NOT_DETECTED | NOT_APPLICABLE | REPLAY_ERROR | Note |
|---|---|---|---|---|---|
| B1 | 0 | 40 | 0 | 0 | Never detected by any method on any fresh pool. Consistent with prior phases' finding that B1 has no state-feature signal. Remains in the applicable set (it IS evaluated every time, just never fires) — correctly distinct from NOT_APPLICABLE. |
| F1 | 34 | 6 | 0 | 0 | High base rate, not universal (confirms the earlier Phase-2 correction that F1 is not "always detected"). |
| F6 | 35 | 5 | 0 | 0 | Similarly high but not universal. |
| F2 | 6 | 25 | 2 | 7 | REPLAY_ERROR recurs on fresh pools (7/40, ~18%) — the Phase-3-identified `UnmappedIdError` class of failure is not confined to the old `v4_pool_2`; it occurs naturally in fresh generation too. No pre-filter was applied this phase (see `FROZEN_FINAL_CONFIGURATION.md`'s documented, pre-outcome decision not to trust the filter's false-positive risk) — these 7 are retained as genuine errors, not folded into NOT_DETECTED. |
| F5 | 37 | 3 | 0 | 0 | High, consistent base rate. |
| F3 | 4 | 4 | 31 | 1 | Rare applicability (31/40 NOT_APPLICABLE) but genuinely bidirectional when applicable — this is the fault first detected on a natural trace back in the earlier ranking-framework Phase 4; it remains rare but real here too. |
| F4 | 17 | 8 | 7 | 8 | Also carries a meaningful REPLAY_ERROR rate (8/40, 20%) from the same UnmappedIdError class. |
| C1 | 0 | 0 | 40 | 0 | **Always NOT_APPLICABLE on every one of 40 evaluations.** Confirms the frozen config's pre-registered decision to exclude C1 from the primary metric's applicable set — it would contribute zero information as a constant NOT_APPLICABLE in the denominator. |
| C3 | 24 | 16 | 0 | 0 | Solidly bidirectional, no applicability gap. |
| B2 | 0 | 14 | 21 | 5 | Never detected when applicable (0/19 applicable-and-evaluated), consistent with earlier phases' finding that its adapter doesn't activate even on its own scripted trigger. Also carries a 5/40 REPLAY_ERROR rate. |

## REPLAY_ERROR root cause

The recurring REPLAY_ERROR instances on F2/F4 (and some B2) are consistent with the `UnmappedIdError` class Phase 3 root-caused on `v4_pool_2` (a trace references an RTV placeholder before the referenced entity is created in the same trace). This phase confirms the issue is not a one-off: it occurs at a non-trivial rate (~15–20% of F2/F4 evaluations) in freshly generated pools too. A validated, false-positive-free pre-filter does not yet exist (see `FROZEN_FINAL_CONFIGURATION.md`) — this remains the clearest concrete engineering gap for the next phase, not a correctness problem with the current results (every instance is correctly tagged REPLAY_ERROR, never silently miscounted).

## Leave-one-fault-out (winner vs runner-up, from `data/statistical_analysis.json`)

Removing any single fault from the 9-fault applicable set still leaves the winner with a non-negative mean difference (0.1–0.3) and at least as many wins as losses against the runner-up in 8 of 9 cases (only F4-removed is an exact 1W/1L tie). The winner's small edge is not concentrated in one fault.
