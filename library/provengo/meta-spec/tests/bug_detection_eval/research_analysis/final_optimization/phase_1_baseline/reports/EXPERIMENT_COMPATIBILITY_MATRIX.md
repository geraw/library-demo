# Experiment Compatibility Matrix

Which historical experiments can be statistically pooled with which, and why not otherwise.

| Experiment | Ensemble size | Fault inventory | Dataset type | Ranking fn(s) | Can pool with Phase 4/5 A/B/C? |
|---|---|---|---|---|---|
| `ranking_pilot_3fault` (earliest) | 3 and 5 (two tracks) | **3 faults only** (B1,F1,F6) | mixed natural + fault-relevant-raw tracks | n/a (pre-dates the 8-function screening) | **No** — different, smaller fault inventory; "track2_fault_relevant_raw" pools were deliberately fault-relevant, i.e. not natural/independent sampling, so even its own track1 data isn't comparable to Phase 4/5's natural-sampling protocol |
| `real_fault_detection_sprint` | 5 | 3-fault generic set at the time (B1,F1,F6) + diagnostic track citing 12 historically-validated faults (not re-run) | 1 fresh pool, "development" relative to later phases | `combinedCoverageFunctionV3` + 7 research fns + 4 experimental + random | **No** — predates the 10-fault inventory and the A/B/C feature-set design entirely; useful only as the origin of the "production ties random" observation, not as pooled data |
| `ranking_framework_v3` stability data | **3** | n/a (selection-variability study, no fault replay) | development pools | all 8 functions | **No** — different ensemble size (3, not 5) from the A/B/C comparison; measures selection variability, not fault detection; cannot be merged into a fault-detection table at all |
| **Phase 4 A/B/C** | 5 | 10-fault frozen inventory | **development** (3 pools used to pick the formula and freeze feature definitions) | `mink5RankingFunction` | **Reference point for Phase 5, not an independent replication of itself** |
| **Phase 5 A/B/C primary** | 5 | 10-fault frozen inventory (re-verified against source, identical to Phase 4's) | **independent** (8 fresh pools, never used for tuning) | `mink5RankingFunction` | **Yes — this is the valid Phase 4→5 pairing**, used in `PHASE_4_5_EVIDENCE_RECONSTRUCTION.md` |
| **Phase 5 A/B/C secondary** | 5 | same 10-fault inventory | independent, but **exploratory 3-pool subset**, predefined | `hy3ProfileALogRankingFunction` | **Only with itself and the matching mink5 subset on the same 3 pools** — too small (n=3) for an independent claim, explicitly labeled exploratory by Phase 5 itself |

## Rules this phase applied when building `UNIFIED_EXPERIMENTAL_DATASET.csv`

1. Only Phase 4 and Phase 5 records were included as rows — both use the identical frozen 10-fault
   inventory, ensemble size 5, and feature-set definitions, so they are the only pair that is
   structurally comparable at the per-pool level.
2. Phase 4's 3 pools are tagged `dataset_type=development`; Phase 5's 8 are tagged `independent`;
   the secondary-function 3-pool subset is tagged `independent_exploratory_subset` — so any future
   analysis script can filter correctly without re-deriving this classification.
3. `ranking_pilot_3fault`, the original sprint, and the size-3 stability data were **not**
   included in the CSV at all — forcing them into the same table as the A/B/C data would imply a
   comparability that does not exist (different fault inventories, different sizes, or no fault
   replay at all). They are characterized qualitatively above instead.
4. Never combine Phase 4's 3 pools with Phase 5's 8 pools into a single n=11 "independent" sample
   — Phase 4's pools were used to freeze the experimental design and therefore cannot also serve
   as independent confirmation of it. If a combined-n view is ever wanted, it must be reported
   separately and explicitly labeled as mixing development and independent data.
