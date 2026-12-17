# C1 Counting Reconciliation (Stage 3, Task 2)

## The inconsistency, confirmed

Phase 6's three primary-metric scripts (`compute_mandatory_results.py`,
`compute_mandatory_results_v2.py`, `statistical_analysis_p6.py`) all hard-code
`APPLICABLE_FAULTS = {"B1","F1","F2","F3","F4","F5","F6","C3","B2"}` -- 9 faults, excluding C1 --
even though C1's generic adapter is present and C1's status IS recorded in every single result
cell (`data/mandatory_results_summary_v2.json`: confirmed **110/110** cells contain a `"C1"` key
in `status_by_fault`, via `scripts/reconcile_c1_counting.py`).

## What reconciling it actually changes

Recomputed every (config, pool) cell's "distinct faults detected" count using a corrected 10-fault
set (`ORIGINAL_APPLICABLE_FAULTS | {"C1"}`), **without modifying any Phase 6 file** -- this is a
read of Phase 6's own raw data, run from a new script in this Stage's own directory.

**C1 was never actually recorded as `DETECTED` in any of Phase 6's 110 cells** (0/110 --
`data/c1_reconciliation_result.json`). Consequently:

| Config | Original mean (9-fault) | Corrected mean (10-fault, C1 included) | Delta |
|---|---|---|---|
| A | 3.818 | 3.818 | 0.0 |
| B | 3.818 | 3.818 | 0.0 |
| C | 3.818 | 3.818 | 0.0 |
| D | 3.818 | 3.818 | 0.0 |
| E | 3.818 | 3.818 | 0.0 |
| F | 3.818 | 3.818 | 0.0 |
| G | 3.364 | 3.364 | 0.0 |
| H | 3.182 | 3.182 | 0.0 |
| EMPTY_CTD_ONLY | 3.182 | 3.182 | 0.0 |
| ALL_SEVEN | 3.818 | 3.818 | 0.0 |

**Every mean is identical; every per-cell count is identical.** The bookkeeping gap was real (C1
should have been counted all along, and the fact that it wasn't went undisclosed until this
audit), but it had **zero effect on Phase 6's reported numbers or conclusions** -- not because
counting C1 doesn't matter in principle, but because C1 simply never fired as `DETECTED` on any of
Phase 6's 11 development pools under any of the 10 tested configurations, so including or
excluding it from the sum changes nothing.

## Resolution

Going forward, the corrected 10-fault `APPLICABLE_FAULTS` set (adding C1) should be used in any
NEW experiment's primary metric -- there is no reason to keep perpetuating the exclusion, since
C1's adapter works and is cheap to evaluate. Phase 6's own historical files and reported numbers
are left exactly as they are (no correction needed to their substance, confirmed above) and are
not modified.
