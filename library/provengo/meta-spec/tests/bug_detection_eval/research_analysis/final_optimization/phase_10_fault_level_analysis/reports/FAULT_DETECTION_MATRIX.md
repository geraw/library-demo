# Fault Detection Matrix — Phase 10

Source: `research_analysis/final_optimization/phase_9_advanced_state_implementation/data/comparison_result.json`
(Phase 9's real-replay output, read-only here — zero new replays run). Reconstructed and
independently re-verified by `scripts/build_matrix.py`, not copied from Phase 9's report prose.

**Scope**: 11 development pools (`v4_pool_0,1,2` + `v5_pool_0..7`) × 8 configurations (`A` =
2-feature baseline; `B_<feature>` ×5 = baseline + one Phase 9 candidate; `C` = baseline + all 5;
`D` = baseline + the 2 strongest-by-selection-change candidates) = 88 (pool, config) cells, each
with a 10-fault status row (9 primary + `C1`). 880 individual fault-status values total.

Full machine-readable matrix: `data/fault_detection_matrix.csv` (880 rows: pool, config, fault,
status). Full six-status vocabulary preserved throughout — nothing recoded.

## Configuration key

| Config | Features (baseline `A`'s 2 + …) |
|---|---|
| `A` | `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` only |
| `B_DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | + that 1 feature |
| `B_USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | + that 1 feature |
| `B_HOLD_CREATED_WHILE_BOOK_ON_LOAN` | + that 1 feature |
| `B_HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | + that 1 feature (the reverse-order sibling) |
| `B_ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT` | + that 1 feature (STRICT variant) |
| `C` | + all 5 |
| `D` | + `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` + `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` |

## Aggregate status counts (all 88 cells × 9 primary faults = 792 values; `C1` excluded, see below)

| Fault | DETECTED | NOT_DETECTED | NOT_APPLICABLE | REPLAY_ERROR | ORACLE_ERROR | NOT_EVALUATED | Applicable total | Detection rate (of applicable) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 | 0 | 88 | 0 | 0 | 0 | 0 | 88 | 0.000 |
| F1 | 64 | 24 | 0 | 0 | 0 | 0 | 88 | 0.727 |
| F6 | 88 | 0 | 0 | 0 | 0 | 0 | 88 | 1.000 |
| F2 | 24 | 36 | 8 | 20 | 0 | 0 | 80 | 0.300 |
| F5 | 88 | 0 | 0 | 0 | 0 | 0 | 88 | 1.000 |
| F3 | 8 | 12 | 49 | 19 | 0 | 0 | 39 | 0.205 |
| F4 | 32 | 52 | 4 | 0 | 0 | 0 | 84 | 0.381 |
| C3 | 32 | 56 | 0 | 0 | 0 | 0 | 88 | 0.364 |
| B2 | 0 | 40 | 44 | 4 | 0 | 0 | 44 | 0.000 |
| C1 | 0 | 0 | 88 | 0 | 0 | 0 | 0 | n/a |

`C1`: `NOT_APPLICABLE` on literally all 88 cells, consistent with every prior phase back to Phase 3
(251+ ensembles historically, now 339+). Not re-litigated here; excluded from the 9-fault primary
set per Phase 3/4/6/9's established convention, not independently re-decided by this phase.

No `ORACLE_ERROR` or `NOT_EVALUATED` occurred anywhere in this dataset.

Per-pool breakdowns (all 11 pools × all 10 faults, config-by-config) are in the CSV; selected
pool-level detail that matters for Sections 3–5 is reproduced in the other reports below rather
than repeated here.
