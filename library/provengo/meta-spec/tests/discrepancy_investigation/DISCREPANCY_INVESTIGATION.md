# CLI rank (51.923) vs independently-recomputed score (100) - root cause

**Root cause: B - Rhino vs Node semantic divergence. Confidence: very high** (reproduced live
against the real CLI three times, and reduced to a minimal, deterministic, single-threaded,
no-concurrency repro that needs nothing beyond this exact Rhino engine and a three-line script).

A genuine production bug is confirmed in `ensemble-code.js`, on the live scoring path. It is NOT
yet fixed - this report proposes the smallest safe fix for approval, per the task's scope. No
production file was modified during this investigation (`ensemble-code.js` and
`ctd-parameter-coverage.test.js` carry only the pre-existing, already-known CTD-redesign diff from
before this investigation started - confirmed via `git diff --stat` and file mtimes predating this
session).

## Investigation 1 - Reproduce

Reproduced three independent times from a clean sample, via the real CLI, against the live
reference `sut.py` (started fresh for this investigation on port 23242):

```
cd library/provengo
provengo sample --overwrite --size 8 --max-length 80 .
provengo ensemble --ranking-function=combinedCoverageFunctionV3 --size=5 .
```

Every run printed the identical message:
```
INFO [ENSEMBLER] GeneticOptimizer generated an ensemble of size 5 with rank 51.923.
```

Independently recomputing `combinedCoverageFunctionV3` in Node on the **exact** `ensemble.json`
the CLI had just written (via `meta-spec/tests/discrepancy_investigation/recompute_node.js`, which
loads the real, unmodified `ensemble-code.js` through Node's `vm` module - same technique the
existing test harnesses use):

```
node meta-spec/tests/discrepancy_investigation/recompute_node.js
```
```
coverageBreakdownV3: { "state": 1, "parameter": 1, "combined": 100 }
distinctStateFeaturesHit: 5
ctdParameterCoverageBreakdown.unitsHit: 26 / universeSize: 26
outsideUniverse: []
```

Confirms the discrepancy exactly as reported: the same concrete ensemble, same ranking function,
scores 100 in Node and 51.923 in the real CLI/Rhino run. This rules out "the optimizer just didn't
find a good enough ensemble" - the final, already-selected ensemble itself scores differently
depending on which engine scores it.

## Investigation 2 - What the CLI actually scores

Decompiled the real `Provengo.uber.jar` (`testory.runmodes.EnsembleMode`,
`testory.coverage.GeneticOptimizer$GeneticOptimizerHelper`) with `javap -v`.

- The optimizer's internal Jenetics fitness (`GeneticOptimizerHelper.lambda$fitness$0`) is
  `(int)(rankingFunction.rankTestSuite(candidateSet) * 10000)` - an internal search signal, not
  what gets printed.
- The printed "rank" comes from `EnsembleMode.rankATestSuite(testPlan.getTraces())`, called
  **after** the optimizer finishes, directly on the **final selected ensemble**:
  ```
  %s generated an ensemble of size %d with rank %.3f.
  ...
  rankATestSuite(testPlan.getTraces())   // bytecode offset 705-713, EnsembleMode.go()
  ```
- `rankATestSuite` does `Context.enter(); rankFunc.call(ctx, scope, scope, [ensembleArg]);` where
  `rankFunc` is the exact JS function looked up by `--ranking-function=<name>` from the BProgram's
  real global scope (the same scope `ensemble-code.js` was loaded into) - i.e. the real
  `combinedCoverageFunctionV3`, not a different metric.
- `ensembleArg` is built by `candidateSet.stream().map(Scenario::getEvents).map(List::toArray).toArray()`
  - each trace becomes a raw Java `Object[]` of `BEvent`s, the ensemble a raw Java `Object[]` of
    those.

This **rules out Hypothesis A**: the printed rank is a direct, fresh, real call to the real
production ranking function on the real final ensemble - not some other internal fitness/diversity
term.

## Investigation 3 - Node vs Rhino, traced to the exact line

Confirmed (and ruled out, in order):

1. **Ensemble decoding is faithful.** `JsonTraceCodec`/`BEventDeserializer` (decompiled) rebuild
   each event's `data` via Jackson -> a genuine, correctly-nested `org.mozilla.javascript.NativeObject`/
   `NativeArray` tree (`mapToNativeObject`/`arrayToNativeArray`, both recurse correctly). Verified
   live: a diagnostic ranking function (temporarily added as a new, separate, pragma-tagged file so
   the real CLI would load it - `ensemble-code.js` itself was never touched - and deleted again
   after use) dumped the real Rhino-side event data for the actual ensemble:
   ```
   sampleEvent.data.method: DELETE
   sampleEvent.data.url: http://localhost:23242/users/1000000001
   JSON.stringify(sampleEvent.data.parameters): {"description":"...","id":1000000001}
   ```
   Structurally and value-wise identical to what Node's `JSON.parse` would produce. **Rules out
   Hypothesis C** (no data corruption).

2. **Iteration over the ensemble itself is correct.** `for (let test of ensemble) for (let event
   of test)` (used by `distinctStateFeaturesHit` and `ctdParameterCoverageDetails`) visited all 5
   traces and all ~390 real events correctly - confirmed via per-trace event counts matching real
   trace lengths. This is also why **State Coverage scores correctly (100%)** under Rhino: its
   logic only ever does flat `event.data.<field>` reads inside a `for...of`, never an
   array-indexed `const` inside a loop.

3. **Isolated the exact broken line.** A direct probe (`ctdIdentifyAction(event)`, called live
   inside the real CLI run) returned `null` for every real action except `createBook` - even
   though `method`/`url` were textually correct and `CTD_ACTION_ROUTES.length` correctly reported
   8. Reduced to a minimal, single-threaded, no-CLI, no-concurrency repro
   (`IsolatedLoopTest.java`, run directly against `Provengo.uber.jar`'s bundled Rhino, loading the
   real unmodified `ensemble-code.js`):

   ```
   createBook (route index 0) -> ctdIdentifyAction(evBook)   = createBook   (correct)
   createUser (route index 1) -> ctdIdentifyAction(evUser)   = null         (should be "createUser")
   createLoan (route index 2) -> ctdIdentifyAction(evLoan)   = null         (should be "createLoan")
   deleteUser (route index 5) -> ctdIdentifyAction(evDelUser)= null         (should be "deleteUser")
   ```
   Reproduces 100% of the time, single call, no repetition, no threads.

4. **Minimal reduction, outside ensemble-code.js entirely** (pure Rhino, three-line scripts):
   ```
   f5: const r=a[i]; out.push(i+':'+r.m)   over [{m:1},{m:2},{m:3}]  -> "0:1,1:1,2:1"   WRONG (r.m stuck at 1)
   f6: a[i].m directly, no intermediate const, same array           -> "0:1,1:2,2:3"   correct
   f7: same as f5 but `var i` instead of `let i`                    -> "0:1,1:1,2:1"   WRONG (not a let/var issue)
   f9: a[i].m indexing with an early return, no intermediate const  -> 2               correct
   ```

   **Precise mechanism**: in this Rhino build, `const x = arr[i]` declared *inside* a loop body,
   where `i` is the loop counter, is evaluated once and the result is reused for every later
   iteration - `x` keeps referring to `arr[0]` even though `i` itself genuinely advances and even
   though re-indexing `arr[i]` directly (no intermediate variable) is correct on every iteration.
   Confirmed independent of `let` vs `var` for the loop counter, independent of an early `return`,
   independent of nesting or callbacks.

   This is a **broader/simpler trigger than previously documented**. The existing comments in
   `ensemble-code.js` (on `CTD_UNIVERSE` and `ctdParameterCoverageDetails`, from the earlier fix
   round) describe the risk as "a nested loop - or a callback invoked later - reading a stale
   per-iteration binding." That is one way to hit this bug, but not the only one: a single `for
   (let i...)` loop with no nesting and no callback, that merely does `const x = arr[i]` and reads
   `x`'s properties in the *same* iteration, is **also** affected. That narrower mental model is
   exactly why the prior read-only review's manual search for "that same unsafe pattern" did not
   flag these two sites.

### The two affected sites in `ensemble-code.js`

1. **`ctdIdentifyAction`** (~line 255-258) - **on the live scoring path**:
   ```js
   for (let i = 0; i < CTD_ACTION_ROUTES.length; i++) {
       const route = CTD_ACTION_ROUTES[i];                         // <- cached at route[0] forever
       if (d.method === route.method && route.path.test(path)) return route.action;
   }
   ```
   Effect: every event is tested only against `CTD_ACTION_ROUTES[0]` (`createBook`,
   `POST /^\/books$/`). Anything that isn't a `POST /books` fails that one check and the function
   returns `null` - `classifyCtdCombination` then also returns `null`, and the event is silently
   excluded (not even recorded as "outside universe"). Only `createBook:VALID` is ever reachable.
   This is exactly why CTD scores `1/26 = 3.846%` for this ensemble (it contains `createBook`
   calls) - combined with a correct state score of `100%`, that gives
   `100*(0.5*1 + 0.5*(1/26)) = 51.923`, matching the printed rank to three decimals.

2. **`ctdParameterCoverageBreakdown`** (~line 391-400) - **diagnostic/reporting only, not on the
   score path** (the score uses `ctdParameterCoverageFunction` -> `ctdParameterCoverageDetails`,
   not this function):
   ```js
   for (let i = 0; i < actions.length; i++) {
       const action = actions[i];                                  // <- cached at actions[0] forever
       const combos = CTD_FEASIBLE_COMBINATIONS_BY_ACTION[action];
       ...
       perAction[action] = { hit: hitCombos, missing: missingCombos, universeSize: combos.length };
   }
   ```
   Effect: every iteration writes to `perAction["createBook"]` (the one cached key), so
   `Object.keys(ctdBreakdown.perAction)` has length 1 instead of 8. Confirmed live:
   `FULL JSON.stringify(perAction): {"createBook":{...}}` only.

### Checked and found NOT additionally affected

- `ctdExtractRawValues`'s `spec.fields.map(function (v, i) { ... fieldSpec = f; ... })` - tested
  directly and via a minimal analog; both correct. Native `Array.prototype.map` callbacks receive
  their element as a genuine per-call parameter, not an `arr[loopVar]`-initialized `const` inside a
  hand-written loop, so this specific bug does not apply there. (Currently this code path is never
  even reached for non-`createBook` actions, since `ctdIdentifyAction` already returns `null`
  first - worth re-checking once `ctdIdentifyAction` is fixed, but direct testing today shows it
  is already correct.)
- `distinctStateFeaturesHit`, the 7 pilot ranking functions, `coverageBreakdownV3`,
  `combinedCoverageFunctionV3`, `CTD_UNIVERSE`'s own IIFE: all use either `for...of` or fully
  direct indexing with no intermediate loop-indexed `const`; all confirmed correct both live and
  in isolation.
- This was not an exhaustive file-wide grep for every instance of the pattern - only the functions
  implicated by the actual observed discrepancy were checked. A quick grep for
  `const \w+ = \w+\[i\]`-shaped declarations inside loops across the rest of the file would be a
  cheap, worthwhile follow-up before considering the bug hunt closed.

## Investigation 4 - Conclusion

**Root cause: B (Rhino vs Node semantic divergence), confidence: very high.** Reproduced three
times against the real CLI, and reduced to a minimal, deterministic, single-threaded script with
no dependency on real traces, the SUT, or concurrency (ruled out explicitly - 5 repeated
single-threaded calls in isolation show the identical, deterministic failure every time).

### Proposed smallest safe fix (NOT applied - for approval only)

In `ctdIdentifyAction`, remove the intermediate `const route = CTD_ACTION_ROUTES[i]` and index
`CTD_ACTION_ROUTES[i]` directly on each use (mirrors the style `CTD_UNIVERSE`'s IIFE already uses,
and verified correct in isolation as test `f9` above):

```js
for (let i = 0; i < CTD_ACTION_ROUTES.length; i++) {
    if (d.method === CTD_ACTION_ROUTES[i].method && CTD_ACTION_ROUTES[i].path.test(path)) {
        return CTD_ACTION_ROUTES[i].action;
    }
}
```

The same change (direct indexing instead of an intermediate per-iteration `const`) would also fix
`ctdParameterCoverageBreakdown`'s `action`/`combos` bindings, for the diagnostic report's own
correctness (not required for the score itself).

This is believed to be a complete fix for the observed discrepancy (confirmed CTD would reach its
correct value once `ctdIdentifyAction` can identify actions other than `createBook`), but has not
been applied or re-validated end-to-end against a real CLI run, per this task's scope.

## Reproduction commands (for the record)

```
# from library/sut
python -u sut.py            # reference SUT, port 23242
curl -X POST http://127.0.0.1:23242/reset

# from library/provengo
provengo sample --overwrite --size 8 --max-length 80 .
provengo ensemble --ranking-function=combinedCoverageFunctionV3 --size=5 .
node meta-spec/tests/discrepancy_investigation/recompute_node.js

# isolated single-threaded Rhino repro (from meta-spec/tests/discrepancy_investigation)
javac -cp "<path to Provengo.uber.jar>" IsolatedLoopTest.java
java -cp ".;<path to Provengo.uber.jar>" IsolatedLoopTest
```

## Files in this directory

- `recompute_node.js` - independent Node/V8 recomputation against the real `ensemble.json`.
- `IsolatedLoopTest.java` - single-threaded, no-CLI Rhino repro (minimal + against the real
  unmodified `ensemble-code.js`).
- `repro_sample.log`, `repro_ensemble.log`, `repro_probe_ensemble.log` - real CLI output from the
  three reproduction runs.
- `rhino_probe_dump.txt` - structural dump captured live from inside the real CLI run via a
  temporary, separate, pragma-tagged diagnostic script (not a modification to `ensemble-code.js`;
  deleted after use).

No production file was modified. `ensemble-code.js` and `ctd-parameter-coverage.test.js` are
unchanged from before this investigation (confirmed via `git diff` and file mtimes). Nothing
staged, committed, or pushed. `master` untouched.
