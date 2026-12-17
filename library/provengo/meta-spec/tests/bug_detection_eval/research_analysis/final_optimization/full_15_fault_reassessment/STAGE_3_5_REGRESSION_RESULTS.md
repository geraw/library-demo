# Stage 3.5, Task 6 (part): Regression Results

## 0 unexpected mismatches across 2 real ensembles x 12 non-B2 faults = 24 comparisons

Re-ran the exact same 2 ensembles Stage 3 used for its own regression check, through the new
v3 pipeline (corrected B2, otherwise identical to v2):

| Pool | Indices | B1,F1,F6,F2,F5,F3,F4,C1,C3,B4,B5,B6 match v2 exactly? | B2 (v2 -> v3) |
|---|---|---|---|
| `ranking_framework_v4/data/pools_v4/pool_1.json` | `[0,1,5,7,8]` | Yes, 0 mismatches | `NOT_APPLICABLE` -> `NOT_APPLICABLE` (unchanged) |
| `ranking_framework_v5/data/pools_v5/pool_6.json` | `[0,3,4,7,8]` | Yes, 0 mismatches (incl. `F3: REPLAY_ERROR`, `C3: DETECTED`) | `NOT_DETECTED` -> `NOT_APPLICABLE` (**intended fix**, not a regression -- see below) |

Raw data: `data/regression_v3_v4_pool_1.json`, `data/regression_v3_v5_pool_6_fixed.json`.

## The B2 change on `v5_pool_6` is correct, not a regression

Under the OLD (wrong-shape, 2-user-cross) adapter, this ensemble produced `B2: NOT_DETECTED` --
meaning the old finder found a candidate matching its (incorrect) precondition shape, replayed
it, and the detector returned false. Stage 3's own `B2_ACTIVATION_INVESTIGATION.md` already
proved this old shape is structurally incapable of ever triggering the actual mutation, so a
`NOT_DETECTED` from it was never meaningful evidence either way. Under the corrected finder,
which was independently validated against the real activation sequence
(`STAGE_3_5_B2_INTEGRATION.md`), this ensemble correctly reports `NOT_APPLICABLE` -- the real
3-book-chain shape genuinely is not present in it.

## A real bug was caught and fixed DURING this exact regression check -- disclosed in full

The first version of `evaluate_candidate_state_faults_v3` reimplemented its own ensemble-level
status rollup instead of reusing the existing, already-correct
`_ensemble_status_from_adapter_result`. That reimplementation had a genuine bug: whenever an
ensemble mixed `NOT_APPLICABLE` traces (no candidate found) with `REPLAY_INCOMPLETE` traces
(candidate found, replay failed) for the SAME fault, it silently reported the fault as
`NOT_APPLICABLE` instead of `REPLAY_ERROR` -- exactly the "never convert REPLAY_ERROR... into
NOT_DETECTED [or any other non-error status]" rule the brief and every prior phase have insisted
on, and this would have violated it.

This was caught precisely because this regression check was run and COMPARED against Stage 3's
saved v2 result rather than trusted blindly: the first `v5_pool_6` run reported `F3:
NOT_APPLICABLE`, which did not match v2's saved `F3: REPLAY_ERROR`. A direct, independent check
(`find_f3_candidates` run standalone against the same 5 traces) confirmed trace index 3 genuinely
has 2 real F3 candidates -- proving the discrepancy was in the NEW rollup logic, not the old
result or the finder. Fixed by deleting the custom rollup and reusing
`_ensemble_status_from_adapter_result` (imported, never reimplemented) exactly as v2 does; the
corrected run reproduces `F3: REPLAY_ERROR` exactly.

## Why this matters for the strict completion gate

This is exactly the kind of error the brief's "verify that existing fault outcomes remain
unchanged" requirement exists to catch. It was caught within this stage, before being reported
as a finished result -- not discovered later by someone else re-running the numbers.
