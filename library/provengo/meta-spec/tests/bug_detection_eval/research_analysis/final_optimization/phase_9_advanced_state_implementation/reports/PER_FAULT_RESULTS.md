# Per-Fault Results — Phase 9

Baseline `A`'s per-fault status distribution across the 11 development pools (identical for all 7
non-baseline configurations too — confirmed programmatically, zero discrepancies in detected-fault
identity anywhere in the 70 pool×config cells examined; see `FAULT_DETECTION_COMPARISON.md`). Full
six-status vocabulary preserved throughout; no `NOT_APPLICABLE`/`NOT_EVALUATED`/`REPLAY_ERROR` was
ever recoded as a miss.

| Fault | DETECTED | NOT_DETECTED | NOT_APPLICABLE | REPLAY_ERROR | NOT_EVALUATED |
|---|---|---|---|---|---|
| B1 | 0 | 11 | 0 | 0 | 0 |
| F1 | 8 | 3 | 0 | 0 | 0 |
| F6 | 11 | 0 | 0 | 0 | 0 |
| F2 | 3 | 5 | 1 | 2 | 0 |
| F5 | 11 | 0 | 0 | 0 | 0 |
| F3 | 1 | 1 | 7 | 2 | 0 |
| F4 | 4 | 6 | 1 | 0 | 0 |
| C1 (excluded from primary metric) | 0 | 0 | **11** | 0 | 0 |
| C3 | 4 | 7 | 0 | 0 | 0 |
| B2 | 0 | 5 | 6 | 0 | 0 |

(11 pools × 1 config shown; identical across all 8 configs this phase examined.)

## C1 re-verification

Per the brief's requirement to re-verify any convention relied upon rather than assume it holds,
`C1` was checked fresh across all 70 (pool × config) cells this phase produced: **every single one
is `NOT_APPLICABLE`** (`data/comparison_result.json`'s `c1_all_not_applicable: true`,
`c1_statuses_observed_this_phase: ["NOT_APPLICABLE"]`). This confirms, on fresh evidence, the same
exclusion convention Phase 4 and Phase 6 adopted — `C1` is still recorded here, just excluded from
the primary 9-fault denominator, consistent with every prior phase.

## REPLAY_ERROR instances (F2: 2, F3: 2)

Both occur on `A` and are identical across all configs (consistent with the overall identical-
detection finding — these ensembles' REPLAY_ERROR status did not change when features were added).
Not re-investigated further this phase since the known `UnmappedIdError` root cause (Phase 3 of
this campaign) already explains this fault class, and re-deriving it again would duplicate
existing, already-published work.

## No fault shows a win or a loss for any new feature

Because every config tied `A` exactly on every pool (`FAULT_DETECTION_COMPARISON.md`), there is, by
construction, no individual fault where any new feature's addition changed that fault's outcome on
any pool. This is reported plainly rather than searched for a sub-pattern that would contradict the
pool-level result — the pool is the correct unit of analysis per this campaign's statistical
convention, and the per-fault table above is reported for transparency, not to re-derive a
different conclusion from a less appropriate unit.
