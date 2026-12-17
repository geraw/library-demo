# Stage 3.6 (continued): Splicing the Validated B3 Trace into a Real Shared Candidate Pool

## Scope note

This task is B3-only. C2 remains exactly as Stage 3.6 left it: excluded, pending the user's
separate discussion with their advisor/collaborator. Nothing in this task touches C2, any
C2-related file, or the C2 exclusion decision.

## 1. Pool format, investigated directly (not assumed)

Each real pool file (e.g. `research_analysis/ranking_framework_v4/data/pools_v4/pool_1.json`,
356MB) is a JSON array of 10 traces; each trace is itself an array of event objects of the shape
`{"data": {...REST call info...}, "callback": {<serialized Java Rhino continuation>}}`.

The `callback` field is a leftover artifact of how `provengo sample` records a trace (it lets the
Provengo engine itself resume/branch the BThread program that produced the trace). It is **not
read by anything in the research-layer evaluation pipeline** — confirmed by grep across every
consumer:
- `extract_pool_features.js` (the real feature/CTD extractor): keys off `event.data` only.
- `evaluate_selected_ensemble_v4.py` (the real fault-detection pipeline): `(e.get("data") or
  {}).get("lib")`.
- Every fault adapter built this campaign (`b2_generalized_adapter.py`,
  `b3_deferred_repair_adapter.py`, `b456_fault_adapters.py`, `state_fault_adapters.py`): all key
  off `event["data"]` / `ev.get("data")`.

The already-validated standalone B3 trace (`data/b3_deferred_repair_candidate_trace.json`) is 23
events, each a bare `{"data": {...}}` object with no `callback` key — exactly the shape every
real consumer actually reads. Rather than fabricate a fake serialized-Java `callback` object
(which nothing uses, and which would be a needless risk of producing something a
not-yet-written future consumer chokes on), the spliced trace keeps its existing, already-live-
SUT-validated shape unchanged.

A second file, `extraction.json` (e.g. `pool_1_extraction.json`, ~12KB), is a derived cache:
`{poolPath, poolSize, ctdUniverseSize, originalFeatures, newFeatures, perTrace: [{traceIndex,
stateHits, ctdUnitsHit}, ...]}`. This is what the real selection scripts
(`select_ensemble.py`/`select_ensemble_hy3.py`/`select_ensemble_hy2.py`/`ctd_sensitivity.py`) use
for scoring (`n = extraction["poolSize"]`, `extraction["perTrace"]`) — none of them re-parse the
raw pool for scoring, and **none hard-code `10`** anywhere; the candidate universe size is always
read dynamically from `poolSize`. This is the key fairness fact: any of these existing,
unmodified scripts, pointed at an augmented extraction file with `poolSize: 11`, will treat all
11 traces as equally real, equally scoreable candidates with zero code change.

## 2. What was built

`scripts/splice_b3_trace_into_pool.py`: loads a source pool, appends the validated B3 trace as
the new last element, and writes the result to a **new** file. Refuses to run if the output path
equals the input path or already exists — it is structurally incapable of overwriting an
original or a prior result.

## 3. What was done

Target pool: `research_analysis/ranking_framework_v4/data/pools_v4/pool_1.json` ("v4_pool_1" —
chosen because it is one of the two pools Stage 3.5/3.6 already used for their own regression
checks, keeping this work inside already-exercised infrastructure). This is one of the campaign's
11 standing development pools (3 in `ranking_framework_v4/data/pools_v4/`, 8 in
`ranking_framework_v5/data/pools_v5/`); splicing the rest, if wanted, is the same script re-run
per pool — left for Stage 4 to decide how broadly to apply, documented here rather than done
unilaterally for all 11 under this task's disk/time budget.

```
python splice_b3_trace_into_pool.py \
  research_analysis/ranking_framework_v4/data/pools_v4/pool_1.json \
  research_analysis/final_optimization/full_15_fault_reassessment/data/pools_augmented/pool_1_plus_b3.json
```

Result: `pool_1_plus_b3.json` (366,008,435 bytes), 11 traces, trace 10 = the validated B3
sequence.

Then the **real, unmodified** extractor was run on the augmented pool (not a hand-written
replacement):

```
node research_analysis/ranking_framework_v4/src/extract_pool_features.js \
  .../pool_1_plus_b3.json  .../pool_1_plus_b3_extraction.json
```

producing `pool_1_plus_b3_extraction.json` with `poolSize: 11` and 11 `perTrace` entries.

## 4. Verification

**(a) Original pool untouched.** `md5sum` of `pools_v4/pool_1.json` before and after this task:
`5feec431764b1cc92cdf04be3d663d9f`, unchanged. The script never opens the source path for
writing.

**(b) The first 10 traces in the augmented pool are value-identical to the original 10,
event-for-event** — direct Python equality (`orig[i] == aug[i] for i in range(10)`) → `True`.
No corruption, no reordering, no re-encoding.

**(c) Re-running the real extractor on the augmented pool reproduces byte-identical `stateHits`/
`ctdUnitsHit` for all 10 pre-existing traces** — diffed programmatically against the original
`pool_1_extraction.json`: zero mismatches across all 10. This is the same unmodified
`ensemble-code.js` / `seven_feature_evaluator.js` logic every other phase's scoring has used; it
was not bypassed, swapped, or short-circuited for this check.

**(d) The new trace (index 10) gets real, computed, non-forced values** — not hand-set, not
zeroed, not inflated:
```json
{
  "traceIndex": 10,
  "stateHits": {
    "LOAN_BLOCKED": false, "BOOK_LOANED_WITH_ACTIVE_HOLD": false,
    "LOAN_AND_HOLD_SAME_PAIR": false, "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS": false,
    "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS": false,
    "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS": false,
    "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK": true
  },
  "ctdUnitsHit": ["createUser:VALID", "createBook:VALID", "createHold:VALID,VALID",
                  "createLoan:VALID,VALID", "deleteHold:VALID", "deleteLoan:VALID"]
}
```
The original-5 state features are honestly `false` across the board — this trace was built via
direct REST calls (`fault_oracles.Client`), not a live Provengo-model `sample` run, so it emits
no `Ctrl`/`marker` events, which is what `stateFeaturesHitByTraceSet` actually keys on for those
5 features. That is a true fact about this trace, not a defect introduced by splicing: it is
scored by exactly the rule every other trace is scored by, and comes out with a real, nonzero CTD
contribution (6/26 units) and one real new-feature hit. No ranking function would special-case
it; it competes as an ordinary (if feature-sparse) candidate.

**(e) The B3 trigger pattern is still recognized when read from inside the pool, not just
standalone** — loading `pool_1_plus_b3.json`, pulling out `pool[10]`, and running the existing
`find_b3_deferred_repair_candidates` detector from `b3_deferred_repair_adapter.py` against it
returns the same single candidate found during Stage 3.6's standalone validation
(`target=HOLD2, wrong_victim_if_faulty=HOLD3, event_idx=21, read_idx=22`). End-to-end format
compatibility confirmed, not merely assumed from the two files looking similar.

**(f) Fairness / non-forcing, confirmed structurally.** `grep` across every real selection script
(`select_ensemble.py`, `select_ensemble_hy3.py`, `select_ensemble_hy2.py`,
`ctd_sensitivity.py`) shows each reads `n = extraction["poolSize"]` and iterates
`extraction["perTrace"]` — none hard-code `10` or `range(10)` anywhere. Pointed at the augmented
extraction file (`poolSize: 11`), every one of these unmodified scripts would see an identical,
11-candidate universe for every Ranking Function, with no special-casing of index 10 and no
code path that could select it without the same scoring logic every other candidate goes
through. No full Ranking-Function comparison experiment was run to confirm this (out of this
task's scope, per the user's instruction) — this is a structural/code-level guarantee, not an
empirical one, and should be named as such if cited later.

## 5. Disk

Before: 28GB free. After writing one 366MB augmented pool + one ~13KB extraction file: still
28GB free (`df` resolution does not show the ~350MB delta at this scale). No risk to the 5GB
floor from this one-pool operation; replicating it across all 11 development pools would cost
roughly 11 × ~360MB ≈ 4GB, comfortably inside current headroom if Stage 4 wants it done for
every pool rather than just this one.

## 6. What this does NOT do

- Does not touch C2 or its exclusion status.
- Does not run a live SUT replay of the augmented pool's trace 10 through the full
  `evaluate_selected_ensemble_v4.py` pipeline (the standalone live-SUT confirmation already
  exists from Stage 3.6; this task's job was pool-integration and format-compatibility, which
  the finder-level check in §4(e) establishes without needing to re-launch SUT processes).
- Does not run any Ranking Function / State Feature / CTD / Ensemble-size comparison experiment.
- Does not splice the B3 trace into any other pool. `pool_1_plus_b3.json`/
  `pool_1_plus_b3_extraction.json` are the only augmented files produced. Extending this to the
  remaining 10 development pools is a one-line re-run of the same script per pool, left for
  Stage 4 to decide and do.

## 7. Resulting file paths

- `research_analysis/final_optimization/full_15_fault_reassessment/scripts/splice_b3_trace_into_pool.py`
- `research_analysis/final_optimization/full_15_fault_reassessment/data/pools_augmented/pool_1_plus_b3.json`
- `research_analysis/final_optimization/full_15_fault_reassessment/data/pools_augmented/pool_1_plus_b3_extraction.json`

Originals untouched: `research_analysis/ranking_framework_v4/data/pools_v4/pool_1.json`,
`pool_1_extraction.json`.

## Conclusion

Splicing succeeded cleanly on the first attempt; no blocker was hit (the extraction-index format
turned out to be a simple derived-cache JSON, not a binary or fragile format, once actually
read). B3 now has a genuine, verified, fairly-scoreable presence in one real shared candidate
pool, ready for Stage 4. The same procedure can be applied to the other 10 development pools on
request.
