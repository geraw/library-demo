# Stage 4 -- Ceiling analysis from EXISTING evidence only (no new replays)
Every number below is derived strictly from already-computed, already-cached ensemble evaluations found on disk. **No pool below has a complete per-trace x per-fault matrix** -- the cache format (`replay_protocol.py`) stores ensemble-level verdicts, and for the real production pools (TIER2 below) it stores *only* the ensemble verdict, with no `trace_status_counts` and no `replay_diagnostics` at all (verified empirically: 0 of the 131 `ReplayCache.entries` and 0 of the 12 valid TIER1 preflight records carry `replay_diagnostics`; only the 12 TIER1 preflight records carry `trace_status_counts`, and none of those 12 are production pools). Exhaustive 252-subset (`C(10,5)`) ceiling computation is therefore **not possible** for any pool with current evidence -- only lower bounds from the specific ensembles that were actually evaluated.
## IMPORTANT caveat on this entire TIER2 dataset
All 53 entries below are tagged `fault_inventory_version = "v4_14fault_plus_b3"` (missing the `_evidence_2` suffix). The live `EVALUATOR_VERSION` constant in `replay_protocol.py` is `"v4_14fault_plus_b3_evidence_2"`. Because `valid_result()` requires an **exact string match**, every one of these 53 entries **fails** `valid_result()` under the current strict contract -- despite `ReplayCache`'s own `_load_later_campaigns()` marking them `compatible_with_current_pipeline: True` (`replay_cache.py` line 151: `fiv == "v4_14fault_plus_b3"`, a hardcoded string that was never updated when `EVALUATOR_VERSION` gained its `_evidence_2` suffix). This is reported as a finding, not repaired (out of scope). Per the Stage 4 hard rule ("do not combine incompatible historical results without explicitly establishing compatibility"), this dataset is used below ONLY as **separately labeled, lower-trust evidence** -- not merged with any current-schema result, and every number is a **lower bound**, never a confirmed ceiling.
## Pool `pool_0` (TIER2, production pool, 5 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 6, 7, 8, 9] (9/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'B3', 'C3', 'F1', 'F5', 'F6'] (6/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 5/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B4', 'B5', 'B6', 'C1', 'F2']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 5/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_1` (TIER2, production pool, 3 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 8, 9] (7/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'C3', 'F1', 'F2', 'F4', 'F5', 'F6'] (7/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 6/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B3', 'B4', 'B5', 'B6', 'C1', 'F3']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 3/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_2` (TIER2, production pool, 4 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 7, 8, 9] (8/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'B3', 'F1', 'F6'] (4/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 4/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B4', 'B5', 'B6', 'C1', 'F2']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 4/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_3` (TIER2, production pool, 4 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 5, 6, 9] (8/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'C3', 'F6'] (3/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 2/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B3', 'B4', 'B5', 'B6', 'C1']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 4/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_4` (TIER2, production pool, 4 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 7, 8, 9] (8/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B3', 'F1', 'F5', 'F6'] (4/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 4/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B2', 'B4', 'B5', 'B6', 'C1']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 4/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_5` (TIER2, production pool, 7 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 5, 6, 7, 8] (9/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'C3', 'F1', 'F4', 'F5', 'F6'] (6/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 6/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B3', 'B4', 'B5', 'B6', 'C1', 'F2', 'F3']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 7/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_6` (TIER2, production pool, 5 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 6, 8, 9] (8/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['C3', 'F1', 'F5'] (3/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 3/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B2', 'B3', 'B4', 'B5', 'B6', 'C1']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 5/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_7` (TIER2, production pool, 5 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 5, 6, 7, 8] (9/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'C3', 'F1', 'F2', 'F5', 'F6'] (6/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 6/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B3', 'B4', 'B5', 'B6', 'C1', 'F3']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 5/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_8` (TIER2, production pool, 4 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 5, 7, 8] (8/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'B3', 'C3', 'F1', 'F4', 'F5', 'F6'] (7/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 7/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B4', 'B5', 'B6', 'C1', 'F2', 'F3']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 4/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_9` (TIER2, production pool, 5 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 6, 7] (7/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'B3', 'C3', 'F1', 'F5', 'F6'] (6/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 6/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B4', 'B5', 'B6', 'C1', 'F3']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 5/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_10` (TIER2, production pool, 2 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 7] (6/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['B2', 'B3', 'C3', 'F1', 'F4', 'F5', 'F6'] (7/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 7/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B4', 'B5', 'B6', 'C1', 'F3']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 2/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)

## Pool `pool_11` (TIER2, production pool, 4 ensembles tested of 252 possible)
- Distinct trace slots touched by any tested ensemble: [0, 1, 2, 3, 4, 6, 7] (7/10)
- **CONFIRMED LOWER BOUND**, union of faults with at least one DETECTED verdict across all tested ensembles: ['F1', 'F5', 'F6'] (3/14)
- **CONFIRMED LOWER BOUND**, best single already-tested 5-trace ensemble: 3/14
- Faults NOT_APPLICABLE in every ensemble tested so far for this pool (not a proof of pool-wide inapplicability, since most 5-subsets were never tested): ['B2', 'B3', 'B4', 'B5', 'B6', 'C1', 'F3']
- **Exhaustive 252-subset enumeration: NOT COMPUTABLE** -- only 4/252 subsets have any evidence at all, and even those carry only an ensemble-level verdict (no per-trace breakdown), so the untested 10-trace matrix needed for true exhaustive enumeration does not exist.
- **Minimum traces to cover confirmed-detectable faults: NOT COMPUTABLE** exactly (requires per-trace attribution we do not have); the loosest valid upper bound is `min(5 * num_ensembles_tested, 10)` traces touched, but which traces are responsible for which detections inside that set is unknown.
- **Retrospective oracle-optimal selection: NOT COMPUTABLE** for the same reason -- there is no per-trace ground truth to optimize over, only whole-ensemble outcomes for a handful of specific 5-subsets. (Carried caveat, for when this becomes computable: any oracle-optimal subset is a retrospective diagnostic ceiling using known fault outcomes only, and must never be presented as a deployable ranking function.)


---

# TIER1 -- strict-contract-valid preflight records (`fault_inventory_version` EXACTLY matches current `EVALUATOR_VERSION`)
These 12 records are the ONLY evidence anywhere in the repo that passes `valid_result()` under the current strict contract. **None of them are the real production pools** (`pool_0`..`pool_11`) -- they cover `stage1_6_13_natural_pool_{01,07,08,11}`, `stage2_9_batch_03_d120`, and `stage3_0_batch_06_d120`: trace-generation-experiment pools from those specific stages, a different substrate entirely. They DO carry real `trace_status_counts` (how many of the 5 traces landed in each status, per fault) but still **no `replay_diagnostics`** (no fault here maps a status to a specific trace -- confirmed empirically, 0/12 have it). So even here, per-trace identity is unrecoverable; only the per-ensemble count distribution is real.

## Pool `stage1_6_13_natural_pool_01` (TIER1, 2 ensemble(s) tested)
- indices=[0, 5, 6, 8, 9]: detected 6/14 (['C3', 'F1', 'F2', 'F4', 'F5', 'F6']); source=1c2d07fa0ac552445af005135e164333ec02b5a9c86bb842085730201089c978.json
- indices=[0, 1, 3, 5, 6]: detected 6/14 (['C3', 'F1', 'F2', 'F4', 'F5', 'F6']); source=f50e1755ee00c7caed4def23c988cc3288e94a1b513a021a95a3172df63f1b74.json

## Pool `stage1_6_13_natural_pool_07` (TIER1, 1 ensemble(s) tested)
- indices=[1, 4, 6, 8, 9]: detected 4/14 (['F1', 'F4', 'F5', 'F6']); source=6829be8ea16533a0068e39ef4ae4bda082a3646b2a0ba4af8888c8ccf9c61f92.json

## Pool `stage1_6_13_natural_pool_08` (TIER1, 4 ensemble(s) tested)
- indices=[2, 3, 4, 8, 9]: detected 5/14 (['F1', 'F2', 'F4', 'F5', 'F6']); source=432316d7fba095e9b111f9d795734d556bb530a3a10f239bb66da7a235c4d885.json
- indices=[0, 1, 4, 8, 9]: detected 6/14 (['C3', 'F1', 'F2', 'F4', 'F5', 'F6']); source=5a79b77338c2b1a18dae1857c86bfca3fec066399552c3a0974cfa407f5c4234.json
- indices=[0, 3, 4, 8, 9]: detected 6/14 (['C3', 'F1', 'F2', 'F4', 'F5', 'F6']); source=aa38c97caabdd73c20c096eb7289a7eabe999951686b13d8372492a259ca3c92.json
- indices=[0, 2, 4, 5, 9]: detected 6/14 (['C3', 'F1', 'F2', 'F4', 'F5', 'F6']); source=ec141660e68dcda1a7dfa3125b88581413a81fef4b7b00522eba0be524c07db2.json

## Pool `stage1_6_13_natural_pool_11` (TIER1, 2 ensemble(s) tested)
- indices=[0, 1, 2, 4, 9]: detected 4/14 (['F1', 'F4', 'F5', 'F6']); source=09f5359b40079a52bcc58fbdb2f3edcd509571fe2a72405d7dd3bbfa602c441a.json
- indices=[1, 2, 3, 8, 9]: detected 5/14 (['C3', 'F1', 'F4', 'F5', 'F6']); source=9f5c039c901300b268cdf1a8cb2c37acc6948857c8b4e63db70c0fe6c02740a0.json

## Pool `stage2_9_batch_03_d120` (TIER1, 1 ensemble(s) tested)
- indices=[0, 1, 2, 3, 4]: detected 7/14 (['C3', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6']); source=1c2b1affc4d49a0f0367c4760582e7f56129f60429ab44ac8b791498434c9741.json

## Pool `stage3_0_batch_06_d120` (TIER1, 2 ensemble(s) tested)
- indices=[0, 1, 2, 3, 5]: detected 4/14 (['C3', 'F1', 'F5', 'F6']); source=3943a90f0ce1eab2a942bd608598ace563269acacbbc1c5bc68962fd0b62d88e.json
- indices=[0, 1, 2, 3, 4]: detected 4/14 (['C3', 'F1', 'F5', 'F6']); source=b3f11145715ebfd1013808456e6f5e9a1e83171031147211ee762b4e38c0670b.json
