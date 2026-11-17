# Phase 17 Section 4 — Baseline Reproduction

Reproduced independently (not copied from Phase 16's narrative) by reading the live
artifacts and re-running the arithmetic, before any Phase 17 code was written.

## Feature-set hash

```
sha256(library/provengo/meta-spec/tests/phase14b_features/canonical_feature_specs.json)
  = d7c9626bde9940844898e0cdb3a7ebdffd1252ee43afcbee2522a787c1619e23
```
Matches Phase 15/16's recorded hash exactly. File unchanged.

## N1 per-pool trace-level detection count (k) and saturation

Recomputed directly from `phase15_evaluation/reports_phase15_results.json`'s
`per_trace_rows` (not from the summary `pool_analyses` block, to get an independent
recount), by counting `N1_classification == "DETECTED"` per pool:

| pool | k (of 10) | C(10-k,5) | P(ensemble misses N1) |
|---|---|---|---|
| pool01 | 8 | 0 | 0.0000 |
| pool02 | 8 | 0 | 0.0000 |
| pool03 | 7 | 0 | 0.0000 |
| pool04 | 6 | 0 | 0.0000 |
| pool05 | 10 | 0 | 0.0000 |
| pool06 | 6 | 0 | 0.0000 |
| pool07 | 7 | 0 | 0.0000 |
| pool08 | 5 | 1 | 0.0040 (1/252) |
| pool09 | 6 | 0 | 0.0000 |
| pool10 | 6 | 0 | 0.0000 |

Exactly reproduces Phase 16's reported `k = 8,8,7,6,10,6,7,5,6,6` and its conclusion that
9/10 pools had **zero** possible 5-trace ensembles able to miss N1. Confirmed, not just
trusted.

`pool_analyses`' own `Delta_N1=0` / `N1_detection_ceiling_achievable=True` fields were
also read directly for all 10 pools — all 10 show `Delta_N1: 0`, consistent with the
k-value recount above.

## Oracle capability

Re-read `library/provengo/spec/js/interfaces.library.js` directly this phase (not cited
from Phase 16's summary):
- Every REST action variant carries its own `expectedResponseCodes`; the sole
  content-level check anywhere is `rememberCreatedId` (`interfaces.library.js:190-195`),
  which checks only `body.id !== undefined/null` on a create response.
- `interfaces.library.js:388`'s own comment confirms list/search reads
  ("`readSutList`") never check body content: *"Checking the list's contents would need
  a REST callback."*
- Re-read `mutation_pilot/replay_driver.py`: `ExpectationCheck.match` (line ~507) is
  computed as `result.status in expected_codes` — `actual_body`/`result.body` is stored
  in `EventOutcome.detail` but never read back into `match` or any oracle decision
  anywhere in the file (confirmed by reading the whole file, not grep sampling).

**Baseline reproduction: confirmed, matches Phase 16's findings exactly, independently
re-derived.** No discrepancy found; Section 4 investigation did not need to proceed to
a "re-investigate before continuing" branch.
