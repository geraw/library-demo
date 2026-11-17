# Phase 14B reproducibility instructions

## Frozen version identifier

`canonical_feature_specs.json` sha256 at freeze time (2026-11-07): `d7c9626bde9940844898e0cdb3a7ebdffd1252ee43afcbee2522a787c1619e23`.
Recompute with `python -c "import hashlib;print(hashlib.sha256(open('canonical_feature_specs.json','rb').read()).hexdigest())"` and compare before relying on this spec in a later phase - the hash is NOT embedded in the JSON file itself (that would be self-referential), so this line is the only record of it.

## What this directory contains (all new, additive; nothing historical was overwritten)

- `canonical_feature_specs.json` - frozen, machine-readable feature catalog: names, aliases,
  predicates, reachability status, dependency matrix, dropped-as-redundant features.
- `phase14b_verifier.py` - independent ground-truth verifier (does not import the live JS marker
  code; reconstructs state from raw REST events, same convention as
  `../verify_state_features.py`).
- `common_selection.py` - the common, symmetric selection rule used to compare the suspicious and
  basic feature sets fairly (no feature-specific secondary bonus for either side). Does not
  modify or import `../ranking_eval/ranking_core.py`.
- `test_phase14b_features.py` - 38 unit tests (positive/negative/boundary/unrelated-entity/
  duplicate-marker/dependency/replay-semantics/common-selection/historical-preservation).
- `diagnostic_traces/` - traces generated ONLY for this phase's own implementation verification.
  **Not to be reused as future Stage B evaluation data** (Phase 14B task Section 10/18):
  - `control_before_instrumentation.json`, `control_before_instrumentation_run2.json`: 15 traces
    each, generated with the ORIGINAL spec/js (no `phase14b_markers.js` present).
  - `control_after_instrumentation.json`, `control_after_instrumentation_run2.json`: 15 traces
    each, generated WITH `phase14b_markers.js` present.
  - `instrumented_diagnostic.json`: 30 traces, generated WITH `phase14b_markers.js` present - the
    main pool used for reachability/reliability measurement in this phase's report.
- `../../spec/js/phase14b_markers.js` (NOT inside this directory - Provengo loads all `.js` files
  under `spec/js/`, so the live marker bthreads had to go there) - additive only; does not modify
  `lib_stories.js`, `dal.js`, or `interfaces.library.js`.

## How to regenerate the diagnostic data

From `library/provengo/`, with the real reference SUT running on port 23242
(`python ../sut/sut.py`, or `python ../sut/sut.py &` then `curl -X POST
http://localhost:23242/reset`):

```
provengo sample --overwrite --size 30 --max-length 80 \
  -o meta-spec/tests/phase14b_features/diagnostic_traces/instrumented_diagnostic.json .
```

To reproduce the "before instrumentation" control traces, temporarily move
`spec/js/phase14b_markers.js` out of `spec/js/` (it is the only file this phase added there),
run the same `provengo sample` command, then move it back. This was the exact method used to
produce the control files above - there is no configuration flag for this; Provengo loads every
`.js` file present in `spec/js/` at build time.

## How to run the independent verifier against a trace file

```
python phase14b_verifier.py diagnostic_traces/instrumented_diagnostic.json
```

## How to run this phase's own tests, plus a full regression check of every earlier phase's tests

```
python -m unittest test_phase14b_features -v
(cd ../mutation_pilot && python -m unittest test_replay_driver -v)
(cd ../ranking_eval && python -m unittest test_ranking_eval -v && python -m unittest test_ranking_eval_11b -v)
(cd ../ranking_eval/phase12_diagnostics && python -m unittest test_phase12_diagnostics -v)
(cd ../ranking_eval/phase13_diagnostics && python -m unittest test_phase13_diagnostics -v)
```

All of the above passed at the time this phase was frozen (38 + 55 + 28 + 12 + 18 + 14 = 165
tests, 0 failures) - see `phase14b_implementation_report.md` for the exact run.

## What is explicitly NOT done in this phase (deferred to the authorized next phase)

- No mutation-based (Stage B) evaluation of suspicious vs. basic coverage was run.
- No comparison against M1-M5 was performed as validation of the redesigned features (Phase 14B
  Section 16 requires this to be acknowledged, not attempted here).
- `diagnostic_traces/*.json` must not be reused as the fresh, held-out trace pools for that future
  comparison - generate new pools for that phase instead.
