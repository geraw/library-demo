# Per-Fault Detection Results (Phase 3 scope)

**Data**: 31 unique (pool, ensemble) real evaluations examined across Experiment A (66 selections,
deduplicated) and Experiments B/D (154 selections, deduplicated), spanning all 11 pools. 4 of these
31 unique ensembles required genuinely new SUT replay this phase; the other 27 were reused,
verified by exact pool+index match against the existing validated cache.

| Fault | DETECTED | NOT_DETECTED | NOT_APPLICABLE | REPLAY_ERROR |
|---|---:|---:|---:|---:|
| B1 | 0 | 31 | 0 | 0 |
| F5 | 31 | 0 | 0 | 0 |
| F6 | 29 | 2 | 0 | 0 |
| F1 | 21 | 10 | 0 | 0 |
| C3 | 11 | 20 | 0 | 0 |
| F4 | 10 | 15 | 3 | 3 |
| F2 | 8 | 11 | 6 | 6 |
| B2 | 0 | 10 | 19 | 2 |
| F3 | 2 | 6 | 18 | 5 |
| C1 | 0 | 0 | 31 | 0 |

Consistent with every prior phase: B1 never detected (structural, not a sampling fluke, now
re-confirmed a third independent time), F5 always detected, C1 always NOT_APPLICABLE (its
precondition has still never occurred naturally, now across 31 more ensembles on top of the ~220
from earlier phases).

## Correction to Phase 2's own report (found during this phase's readiness check)

Phase 2's `PER_FAULT_DETECTION_ANALYSIS.md` **table** says F2 had 11 REPLAY_ERROR instances
(0+28+9+11=48, internally consistent); its own **prose** and `INTEGRITY_AND_REGRESSION_REPORT.md`
both say 8. **The table is correct; the prose figure is a drafting error.** Use 11, not 8, when
citing Phase 2's F2 REPLAY_ERROR count going forward.

## F2/F4 REPLAY_ERROR root cause -- found this phase, not merely re-hypothesized

Phase 2 disclosed these errors honestly but did not root-cause them, speculating (HYPOTHESIS
level, explicitly labeled as unverified) that transient SUT-port contention might be responsible.
This phase called the underlying adapters directly (`fault_pipeline_adapter.evaluate_candidate_body_faults`
for F2, `state_fault_adapters.evaluate_candidate_state_faults` for F4) on a known failing case
(`v4_pool_2`, ensemble `[0,1,2,3,4]`) and captured the actual exception, which both adapters'
wrapper layer (`evaluate_selected_ensemble.py`) silently discards before writing its output JSON:

```
UnmappedIdError: Unmapped placeholder referenced: BOOK3
```

Tracing this to the actual trace data: trace index 0 of `v4_pool_2` issues `GET /loans?...bookId=@{BOOK3}`
at event index 53, **before** `POST /books` (the event that creates and registers Book 3) at event
index 70. The RTV placeholder `@{BOOK3}` is referenced in a read 17 events before the entity it
refers to is created, so `replay_driver.py`'s sequential replay cannot resolve it and raises
deterministically -- **not** transient port contention; the same trace produces the same error on
every repeated run. This is a property of that one generated trace, not a flaky infrastructure
issue, and not a defect in the F2/F4 adapters or oracles themselves (they correctly report
`REPLAY_ERROR` rather than silently miscounting). **CONFIRMED** (directly reproduced, exception
text captured, exact event indices verified in the raw trace file).

This does not need fixing in protected infrastructure to be actionable: a future research-layer
pre-check (reject any trace whose RTV placeholders are referenced before their creating event) in
the candidate-pool stage, not the Oracle, would prevent this class of error -- **not implemented
this phase** (out of the brief's scope boundary against rebuilding replay infrastructure), noted
here as a concrete, well-understood next step rather than an open mystery.
