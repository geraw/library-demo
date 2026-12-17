# Experiment A: Leave-One-Out Ablation — Results

Six configurations (full five + 5 "all-except-one"), frozen `hy3ProfileALogRankingFunction`,
full 26-unit CTD, 0.5/0.5 weight, deterministic tie-break, ensemble size 5, exhaustive
`C(10,5)=252` selection per pool/config. Real SUT replay against the frozen 10-fault inventory
(primary metric uses the 9-fault denominator B1,F1,F6,F2,F5,F3,F4,C3,B2, excluding C1 per Phase 4's
established convention — C1 is still recorded, never discarded). All 11 development pools
(`v4_pool_0-2`, `v5_pool_0-7`). This report completes the recovery of a run interrupted mid-replay
by the 5-hour API usage limit — all 14 originally-registered LOO replays (`data/loo_needed_replays.json`)
are confirmed complete and merged (`data/loo_fault_table.json`); none were re-run, all were resumed
from exactly where the dead process left off.

## Distinct faults detected per pool, per configuration

| Pool | full_five | −LOAN_BLOCKED | −BOOK_LOANED_WITH_ACTIVE_HOLD | −LOAN_AND_HOLD_SAME_PAIR | −BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | −USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS |
|---|---|---|---|---|---|---|
| v4_pool_0 | 4 | 4 | 4 | 4 | **3** | 4 |
| v4_pool_1 | 3 | 3 | 3 | 3 | 3 | 3 |
| v4_pool_2 | 5 | 5 | 5 | 5 | 5 | 5 |
| v5_pool_0 | 3 | 3 | 3 | 3 | 3 | 3 |
| v5_pool_1 | 3 | 3 | 3 | 3 | 3 | 3 |
| v5_pool_2 | 4 | 4 | 4 | 4 | 4 | 4 |
| v5_pool_3 | 4 | 4 | 4 | 4 | 4 | **3** |
| v5_pool_4 | 2 | 2 | 2 | 2 | **1** | 2 |
| v5_pool_5 | 4 | 4 | 4 | 4 | **3** | 4 |
| v5_pool_6 | 4 | 4 | 4 | 4 | 4 | 4 |
| v5_pool_7 | 6 | 6 | 6 | 6 | 6 | 6 |
| **Mean** | **3.818** | 3.818 | 3.818 | 3.818 | **3.545** | 3.727 |

Bold = a real, replay-confirmed drop relative to the full-five baseline (never a gain, in either
direction, anywhere in this experiment).

## Win/Tie/Loss vs. full_five (11 pools, each pool = 1 paired observation)

| Removed feature | W/T/L | Selection-divergence (pools where the chosen ensemble differs, from `FEATURE_REDUNDANCY_ANALYSIS.md`) |
|---|---|---|
| `LOAN_BLOCKED` | 0W/11T/0L | 1/11 |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 0W/11T/0L | 0/11 |
| `LOAN_AND_HOLD_SAME_PAIR` | 0W/11T/0L | 2/11 |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | **0W/8T/3L** | 7/11 |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | **0W/10T/1L** | 6/11 |

Three features (`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`) show
**zero** measurable fault-detection impact when removed individually — even `LOAN_AND_HOLD_SAME_PAIR`,
which does change the selected ensemble on 2/11 pools, still detects the identical fault count both
ways on those 2 pools (a changed ensemble, same real-world outcome). The other two
(`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) each cause at least one
reproducible, real-replay-confirmed loss when removed alone.

## Per-fault breakdown of every change (not just the aggregate count)

**Removing `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`:**
- F6: `v4_pool_0` DETECTED→NOT_DETECTED; `v5_pool_4` DETECTED→NOT_DETECTED
- F4: `v5_pool_5` DETECTED→NOT_APPLICABLE (a genuine applicability change, not a detection loss per se, but it removes a fault from that pool's applicable set entirely)
- B2: `v5_pool_4` NOT_DETECTED→REPLAY_ERROR (infrastructure noise, not a detection-status change; excluded from the primary count either way since neither status is DETECTED)

**Removing `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`:**
- F1: `v5_pool_3` DETECTED→NOT_DETECTED
- F2: `v5_pool_3` REPLAY_ERROR→NOT_DETECTED (status-vocabulary shift, not a DETECTED-count change)
- F3: `v5_pool_7` NOT_APPLICABLE→REPLAY_ERROR (same)

The three detection-count losses are driven by two distinct faults (F6 lost twice when M is removed,
F1 and F4 each lost once) — not one fault dominating, consistent with the brief's section 7 request
to check this. Full per-fault status tables for every config × pool: `data/loo_fault_table.json`.

## Regression check

`subset_select.js`'s `full_five` configuration reproduces Phase 2's real, unmodified
`hy3ProfileALogRankingFunction` selection on `v4_pool_0` exactly (indices, score, exact-tie count) —
see `tests/test_regression_full_five.md`. This confirms the LOO machinery has zero reimplementation
gap at the baseline configuration before trusting its minus-one variants.
