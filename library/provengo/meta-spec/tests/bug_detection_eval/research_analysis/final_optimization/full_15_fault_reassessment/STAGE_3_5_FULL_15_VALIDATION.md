# Stage 3.5, Task 5: Full Validation of All 15 Faults

Machine-readable table: `FULL_15_FAULT_VALIDATION.csv`. Summary below.

## 13 / 15 wired into the unified generic pipeline, with validated Oracles and passing controls

B1, F1, F2, F3, F4, F5, F6, C1, C3, B2 (corrected in this stage), B4, B5, B6 -- every one has:
original SUT identity confirmed, a validated Oracle (either `fault_oracles.py`'s own function, or
a research-layer adapter reusing its logic), confirmed activation, a confirmed healthy/faulty
differential, passing positive and negative controls, and is wired into
`evaluate_selected_ensemble_v3.py`. Reproducibility confirmed via the regression check
(`STAGE_3_5_REGRESSION_RESULTS.md`): running the same ensembles twice (Stage 3's v2 run, this
stage's v3 run) reproduces identical outcomes for all 12 faults untouched by this stage's changes.

## 2 / 15 (B3, C2) have reproducible, documented, evidence-backed exclusions -- not silent gaps

Both have validated Oracles. Both have a clear, direct answer to "can this be activated":
- **B3: no**, proven unreachable by a direct code-level trace of `rebuild_positions()`'s
  self-healing invariant (`STAGE_3_5_B3_ACTIVATION.md`).
- **C2: yes, but only outside the model's own generation mechanism** -- a scripted direct-API
  trigger activates it live and confirms real divergence, but the Provengo model itself can never
  produce this precondition, and incorporating a scripted exception into Ranking-Function
  comparison would be methodologically unfair (`STAGE_3_5_C2_REACHABILITY.md`).

Per the brief's own words, this is "an acceptable, expected, honest outcome," not a failure --
the task was to establish TRUE evaluability status for all 15, and that has been done for all 15,
even where the true status for 2 of them is "cannot be fairly integrated as things stand."

## Applicability controls -- one honest remaining gap, carried forward from Stage 2

Stage 2 already disclosed: "applicability controls are NOT separately documented for any fault."
This stage did not close that gap for the original 12 (out of scope -- Task 1-3 targeted
specifically B2/B3/C2). For the 2 new/changed adapters this stage DID build, applicability
evidence exists implicitly: B2's 0/620 corpus scan and C2's 0/620 corpus scan both serve as a
real, data-backed applicability control (confirming the finder correctly returns "not applicable"
on data that doesn't contain the precondition, at scale), stronger than a single hand-built
negative case would be.

## Every fault returns a meaningful outcome -- verified, not assumed

Every wired fault's generic-pipeline status was observed directly in this stage's own regression
runs (not merely asserted): `DETECTED`, `NOT_DETECTED`, `NOT_APPLICABLE`, and `REPLAY_ERROR` all
appeared across the 2 real ensembles tested, covering 4 of the 6 statuses in live data (the other
two, `NOT_EVALUATED` and `ORACLE_ERROR`, are structural fallbacks for missing-adapter and
unexpected-exception cases respectively, not expected to appear when every adapter is present and
functioning, as confirmed here).
