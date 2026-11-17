# Root Cause: Provengo CLI Rank vs. Exported Ensemble Score Discrepancy

Investigation run 2026-11-16. No time limit this round; priority was correctness over speed.
**Root cause: CONFIRMED**, independently reproduced outside Provengo entirely, with a minimal
isolated test case. It is a genuine Rhino JavaScript-engine bug, not an RTV-placeholder issue,
not a data-serialization issue, and not a bug in our ranking formulas.

## 1. Reproduction Commands

From `library/provengo/` (live SUT required for sampling):

```
provengo sample --overwrite --size=8 --max-length=8 .
provengo ensemble --algorithm=genetic --ranking-function=ws1BalancedRankingFunction --size=5 --num-of-generations=5 -o <out>.json .
```

A temporary diagnostic (`diagDumpEnsemble`/`diagTypeProbe`/instrumented
`diagWs1BalancedRankingFunction`) was added to a COPY of `ensemble-code.js` to dump the exact raw
ensemble Rhino passes to the ranking function, plus every intermediate value
(`pilotObservationRecord`, `ctdParameterCoverageDetails`, `CTD_UNIVERSE`, `CTD_UNIVERSE_SIZE`),
immediately before computing and returning the score. **This instrumentation has been fully
reverted** - confirmed via `git diff` showing the file back to exactly its pre-investigation
state (185 insertions/1 deletion, the same 2 hunks as before this task started; see Section 7
tests for the live verification).

## 2. Printed vs. Recomputed Scores

| Case | CLI printed rank | Recomputed (Node, same source file, same ensemble) | Diff |
|---|---:|---:|---:|
| `ws1BalancedRankingFunction`, 5-trace pool (pool size == ensemble size, optimizer bypassed) | 0.000 | (not independently useful - this run had a bug in our OWN first diagnostic attempt, see Section 3) | - |
| `ws1BalancedRankingFunction`, 8-trace pool, genetic optimizer engaged | **1.250** | **13.194444...** | **11.944** |

The live, in-Rhino values recorded for the second case (direct instrumentation, not inferred):
`r.state=0`, `r.ctd=0.025`, `ctdDetails.hit.size=1`, `CTD_UNIVERSE_SIZE=40`. 1 / 40 = 0.025;
`100*(0.5*0 + 0.5*0.025) = 1.25` - the printed rank is internally consistent with what the live
script actually computed. The bug is not in how the rank is printed; it is in what `CTD_UNIVERSE`
equals while running under Rhino.

## 3. In-Memory vs. Exported Data Comparison

**First attempt (ruled out, not the cause):** the first diagnostic dump flattened `event.data`
into top-level fields for readability. Scoring that flattened shape with the real
`classifyCtdCombination`/`distinctStateFeaturesHit` (which expect a nested `event.data.X` shape)
necessarily produced an all-zero score - **a bug in our own diagnostic script**, not a Provengo
behavior. Corrected immediately (see `rootcause_tmp/compare.js` and its result for the record).

**Corrected comparison** (`rootcause_tmp/compare2.js`, `diag_slim_ws1b_final.json` vs.
`exported_slim_ws1.json`): the LIVE in-memory ensemble (dumped from inside the ranking-function
call, immediately before scoring) and the EXPORTED `ensemble.json` file, for the identical
optimizer-selected ensemble, are **byte-identical after slimming** - zero event-level
differences, same CTD hit set (19 units, both sides), same score (13.194444444444445, both
sides) when scored by the SAME function running in Node. **This disproves the original RTV-
placeholder hypothesis**: there is no unresolved-vs-resolved difference between what is scored
live and what is exported. The data pipeline is correct.

## 4. Root Cause - Concrete Evidence

The divergence is entirely inside the Rhino (the JS engine embedded in the Provengo CLI)
evaluation of `ensemble-code.js`'s own `CTD_UNIVERSE` initializer:

```js
var CTD_UNIVERSE = (function () {
    const units = [];
    const actions = Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);
    for (let i = 0; i < actions.length; i++) {
        const action = actions[i];
        const combos = CTD_FEASIBLE_COMBINATIONS_BY_ACTION[action];
        for (let j = 0; j < combos.length; j++) units.push(action + ":" + combos[j]);
    }
    return units;
})();
var CTD_UNIVERSE_SIZE = CTD_UNIVERSE.length; // intended: 72
```

**Live Rhino evidence** (`rootcause_tmp/cli_evidence_universe_dump.txt`, dumped directly from
inside a real `provengo ensemble` run): `CTD_FEASIBLE_COMBINATIONS_BY_ACTION` itself is CORRECT
and intact live (`createBook=5, createUser=5, createLoan=22, createHold=22, deleteBook=4,
deleteUser=4, deleteHold=4, deleteLoan=6`, summing to 72) - **but the resulting `CTD_UNIVERSE`
array is `["createBook:VALID","createBook:MISSING","createBook:WRONG_TYPE","createBook:NULL",
"createBook:EMPTY"]` repeated 8 times (length 40, only 5 distinct values)**. The outer loop ran
its full 8 iterations (one per action, matching 8×5=40), but the inner loop used `createBook`'s
own 5-item `combos` array on every single outer iteration instead of each action's own combos.

**Independent isolation, outside Provengo entirely** (`rootcause_tmp/RhinoIsolatedTest.java`,
`rootcause_tmp/RhinoFixTest.java`): compiled and run directly against the Rhino engine classes
bundled in `Provengo.uber.jar` (`org.mozilla.javascript.Context`), with no Provengo code
involved. Running the exact same nested-loop pattern standalone reproduces the identical failure
(`length=40 distinct=5`, same `createBook`-repeated content). Three alternative, behavior-
equivalent rewrites were tested in the same isolated harness and all three produce the correct
`length=72 distinct=72`:
1. Replace `let` with `var` for both loop indices.
2. Replace the indexed loops with `Object.keys(...).forEach(...)` / `array.forEach(...)`.
3. **Keep `let` for both loop indices, but remove the intermediate per-iteration `const action =`
   / `const combos =` bindings and index directly** (`actions[i]`,
   `CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]][j]`).

**Conclusion**: this is a genuine Rhino interpreter bug/limitation in per-iteration block-scoping
for an intermediate `const`/`let` declared inside an outer `for (let i...)` loop body, when that
binding is then read inside a SECOND, nested loop in the same iteration. It is not specific to
our ranking logic, our data, or RTV placeholders - it reproduces with trivial made-up data in a
20-line standalone Java program using only the bundled Rhino classes. Node's V8 engine (used by
every one of our offline pilot/robustness/analysis scripts) does not have this bug, which is
exactly why our Node-based recomputation has always reported the correct 72-unit universe while
the live CLI has not.

No other cause was found to contribute: RTV placeholders are present (confirmed, e.g.
`"@{BOOK3}"` literally appears in both live and exported data) but identically in both
representations, and our CTD classifier already treats them as `VALID` either way - they play no
role in this discrepancy. Floating-point formatting, trace ordering, and duplicate markers were
all checked directly (Section 3) and found identical between live and exported data.

## 5. Impact on Previous Experiments

1. **Does the discrepancy affect only the displayed rank?** No. `CTD_UNIVERSE_SIZE`/
   `CTD_UNIVERSE_SET` are read by `ctdParameterCoverageDetails`, which is called both by
   `EnsembleMode.rankATestSuite` (the console print) and by the genetic optimizer's fitness
   function (`GeneticOptimizerHelper.lambda$fitness$0`, confirmed by bytecode in the prior
   investigation round) - the SAME broken global values feed both.
2. **Does it affect the scores used by the genetic optimizer?** Yes, confirmed. Every real
   `provengo ensemble` run's internal fitness evaluation, for any of our 8 functions that
   include a CTD term (all of them, including the production default), was computed against the
   broken 40-entry/5-distinct `createBook`-only universe, not the intended 72-unit one.
3. **Does it affect which ensembles are selected?** Very likely yes, to some degree, in every
   real CLI run performed so far - the CTD component of the fitness signal the optimizer actually
   climbed was "how many createBook parameter classes does this ensemble hit," not true 72-unit
   CTD diversity. The State component is unaffected (`STATE_FEATURES`/`distinctStateFeaturesHit`
   do not depend on `CTD_UNIVERSE` at all - confirmed live, `STATE_FEATURES` printed correctly
   with all 5 real names). We cannot quantify how much any specific past selection would have
   differed without rerunning, but the mechanism for a real effect is confirmed, not merely
   plausible.
4. **Are our Pilot and Robustness results valid?** **Yes, unaffected.** Both studies are
   entirely offline, computed by loading `ensemble-code.js` via Node's `vm` module (confirmed in
   both reports' own methodology sections) - Node's V8 does not have this bug (independently
   verified: `ctdParameterCoverageFunction`/`CTD_UNIVERSE_SIZE` have always evaluated to 72 in
   every Node-based script and test in this repo, including `ctd-parameter-coverage.test.js`'s
   51 passing assertions).
5. **Are the 24 real Provengo comparison results valid?** **Partially, with an important
   caveat, not fully invalidated.** The *descriptive* coverage numbers reported for each selected
   ensemble (State %, CTD %, overlap) were computed by `extract_selected.js` via Node's `vm`
   module on the actual exported `ensemble.json` files - Section 3 proves live and exported data
   are identical, so those specific numbers are correct descriptions of the ensembles that were
   actually selected. What is now in question is the earlier report's framing that the optimizer
   was "optimizing for CTD coverage" at all - it was not, for the CTD half of every function's
   objective; it was optimizing a degenerate `createBook`-only proxy. The previously-reported
   finding "the genetic optimizer sometimes underperformed random selection" (5 of 24 runs) now
   has an additional, more fundamental explanation beyond search-space size and early-stopping:
   the optimizer was climbing a different (broken) objective than the one used to judge it.
6. **Are offline recomputed scores comparable to the objective the optimizer actually
   maximized?** **No, not for the CTD component**, in any of the 24 real executions. The State
   component is comparable (unaffected by this bug). This is the single most important
   correction to carry forward: our "recomputed = ground truth" framing in the prior two reports
   was right to distrust the CLI's printed number, but wrong to assume the optimizer's internal
   search target matched our offline 72-unit CTD recomputation - it did not.

## 6. Recommended Fix

**Smallest safe correction** - rewrite the `CTD_UNIVERSE` IIFE in
`library/provengo/meta-spec/ensemble-code.js` (currently lines ~208-217) to avoid the
problematic intermediate-`const`-in-nested-loop pattern, using the verified fix #3 style (keeps
`let`, removes only the inner re-bindings):

```js
var CTD_UNIVERSE = (function () {
    const units = [];
    const actions = Object.keys(CTD_FEASIBLE_COMBINATIONS_BY_ACTION);
    for (let i = 0; i < actions.length; i++) {
        for (let j = 0; j < CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]].length; j++) {
            units.push(actions[i] + ":" + CTD_FEASIBLE_COMBINATIONS_BY_ACTION[actions[i]][j]);
        }
    }
    return units;
})();
```

Behaviorally identical in any correct engine (verified: `length=72 distinct=72` in the isolated
Rhino test, same as the other two candidate rewrites); minimal diff; touches only this one
initializer, not `CTD_FEASIBLE_COMBINATIONS_BY_ACTION`, not `classifyCtdCombination`, not any
ranking formula.

**Where it belongs**: fundamentally this is a bug in the Rhino version Provengo bundles, not in
our logic - our code is valid, standard ES6. Since we cannot patch Provengo's shipped JAR, the
practical, actionable fix belongs in **our** file (`ensemble-code.js`), as a defensive rewrite
that avoids triggering the engine bug. Separately, it would be worth reporting the underlying
Rhino behavior to the Provengo maintainers (`hello@provengo.tech`, per the CLI's own banner), since
it could silently affect any user's script using this coding pattern, not just ours.

**Proposed regression test** (new, e.g. `ctd-universe-rhino-safety.test.js`, Node-only - cannot
directly test the Rhino-specific failure without the fix applied, but can test for the
*pattern*): load `ensemble-code.js` via `vm`, assert `CTD_UNIVERSE.length === 72` and
`CTD_UNIVERSE_SET.size === 72` (would currently PASS under Node even before any fix, since V8
doesn't reproduce the bug - so this alone doesn't "fail before/pass after" under Node). The
test that actually fails-before/passes-after the fix must run under Rhino: the isolated
`RhinoIsolatedTest.java` pattern in `rootcause_tmp/` IS exactly that test, adapted to load the
real `CTD_FEASIBLE_COMBINATIONS_BY_ACTION` from `ensemble-code.js` and assert 72/72 instead of
mock data - fails today (40/5), passes after the fix. This is the test that should be formalized
(not yet implemented, per the task's instruction not to implement the fix yet).

## 7. Verification of This Investigation

- `node --check ensemble-code.js`: syntax OK (both during and after instrumentation).
- `node ensemble-code.test.js`: 9/9 passed (post-revert).
- `node ctd-parameter-coverage.test.js`: 51/51 passed (post-revert) - and, notably, these have
  ALWAYS passed, in every round, because they run under Node, never exercising the Rhino bug.
- `node pilot-ranking-integration.test.js`: 43/43 passed (post-revert).
- `git diff --stat -- library/provengo/meta-spec/ensemble-code.js`: back to exactly
  "185 insertions(+), 1 deletion(-)", same 2 hunks as before this investigation - confirmed the
  temporary diagnostic was fully and cleanly removed.
- No ranking formula, State Feature definition, CTD universe/classification rule, Library
  business logic, or prior research result file was changed. Nothing staged, committed, or
  pushed.

Supporting raw evidence (small, kept for reference): `rootcause_tmp/` - `RhinoIsolatedTest.java`,
`RhinoFixTest.java` (compile with `javac -cp Provengo.uber.jar ...`, run with
`java -cp .;Provengo.uber.jar ...`), `compare.js`/`compare2.js` (Node comparison scripts),
`diag_slim_ws1*.json`/`exported_slim_ws1.json` (captured live/exported data), `cli_evidence_*.txt`
(trimmed real CLI output excerpts).
