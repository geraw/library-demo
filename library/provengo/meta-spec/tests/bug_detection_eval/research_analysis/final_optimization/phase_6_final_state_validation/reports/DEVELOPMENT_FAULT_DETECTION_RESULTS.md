# Development Fault Detection Results (sections 5-6)

Real SUT replay, frozen 10-fault inventory, full six-status vocabulary, same adapters as every
prior phase (`evaluate_ensemble_full`, imported unmodified). 13 genuinely new real replays were
required (of 40 distinct (pool, ensemble) pairs needed across all 10 configurations; 27 already
satisfied by the Phases 2/4/5 cross-phase cache) -- see `INTEGRITY_AND_REGRESSION_REPORT.md` for
the infrastructure issue (wrong Python interpreter) found and fixed before these replays
succeeded. Raw per-pool, per-config results: `data/mandatory_results_summary_v2.json`.

## Full results table (distinct detected faults out of the 9-fault applicable set, per pool)

| pool | A (orig 5) | B (M+U) | C (B+CROSSED) | D (B+RELOANS) | E (B+both new) | F (M alone) | G (U alone) | H (CROSSED alone) | EMPTY (CTD-only) | ALL SEVEN |
|---|---|---|---|---|---|---|---|---|---|---|
| v4_pool_0 | 4 | 4 | 4 | 4 | 4 | 4 | 3 | 3 | 3 | 4 |
| v4_pool_1 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| v4_pool_2 | 5 | 5 | 5 | 5 | 5 | 5 | 4 | 4 | 4 | 5 |
| v5_pool_0 | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 |
| v5_pool_1 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 |
| v5_pool_2 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| v5_pool_3 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 3 | 3 | 4 |
| v5_pool_4 | 2 | 2 | 2 | 2 | 2 | 3 | 3 | 3 | 3 | 2 |
| v5_pool_5 | 4 | 4 | 4 | 4 | 4 | 3 | 3 | 3 | 3 | 4 |
| v5_pool_6 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| v5_pool_7 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 3 | 3 | 6 |
| **mean** | **3.818** | **3.818** | **3.818** | **3.818** | **3.818** | **3.818** | **3.364** | **3.182** | **3.182** | **3.818** |

(F's v5_pool_7 and G's v4_pool_0/v5_pool_2/v5_pool_6 cells were resolved by 4 additional targeted
replays after the initial 13, completing the table above; see `data/new_replays/`. Final complete
numbers, n=11/11 for every configuration: `data/mandatory_results_summary_v2.json`.)

## Win/Tie/Loss vs. A (original five), all 11 pools, n=11/11 complete

| Config | W | T | L |
|---|---|---|---|
| B (M+U) | 0 | 11 | 0 |
| C (B+CROSSED) | 0 | 11 | 0 |
| D (B+RELOANS) | 0 | 11 | 0 |
| E (B+both new) | 0 | 11 | 0 |
| ALL SEVEN | 0 | 11 | 0 |
| F (M alone) | 1 | 9 | 1 |
| G (U alone) | 1 | 6 | 4 |
| H (CROSSED alone) | 1 | 4 | 6 |
| EMPTY (CTD-only) | 1 | 4 | 6 |

**The headline result: B, C, D, E, and ALL SEVEN all tie A exactly, on every single one of the 11
development pools, with zero wins and zero losses.** This is the cleanest possible real-replay
result this campaign has produced -- not a trend, not a mean difference, but byte-identical
detected-fault sets on 11/11 pools for five different configurations spanning from 2 features to
all 7.

See `ORIGINAL_VS_REDUCED_COMPARISON.md`, `NEW_FEATURE_INCREMENTAL_VALUE.md`, and
`SINGLE_FEATURE_ANALYSIS.md` for the interpretation of each piece of this table.
