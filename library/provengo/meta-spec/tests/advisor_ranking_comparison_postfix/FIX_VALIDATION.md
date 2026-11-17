# CTD Universe Bug Fix - Validation

## 1. Exact code changes

Two changes to `library/provengo/meta-spec/ensemble-code.js` were required - the task-sanctioned
fix alone was not sufficient (discovered during real validation, not assumed).

**(a) `CTD_UNIVERSE` IIFE** (the originally identified bug) - direct indexing instead of an
intermediate per-iteration `const action`/`const combos`:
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

**(b) Three more occurrences of the identical root cause**, found only because real Rhino
validation (not Node, not code review) was carried out as this task required:
- `ctdParameterCoverageDetails`: the nested `for (let test of ensemble) { for (let event of test) { const combo = classifyCtdCombination(event); ... } }` silently reclassified every event in the ensemble as if it were the ensemble's very first event. Fixed by factoring classification+recording into a `classifyAndRecord(event)` helper function, called once per event (its own function-local `combo`, not a loop-body `const`).
- `pilotObservationRecord`: `for (let trace of ensemble) { const traceFeatures = pilotStateFeaturesHitByTrace(trace); traceFeatures.forEach(...) }` had the same issue (the forEach callback kept re-processing trace 0's own feature set on every outer iteration). Fixed the same way - a `recordTrace(trace)` helper function.
- `pilotImportanceWeightedPresence` / `pilotHybridFrequencyImportance`: `const f = STATE_FEATURES[i], w = weights[f];` inside a *single* (non-nested) `for` loop was ALSO affected - `f`/`w` stayed stuck at the first feature (`LOAN_BLOCKED`) for every iteration. Fixed by declaring `f`/`w` with `var` instead of `const` - `var` has no per-iteration binding for Rhino's bug to get stuck on.

All four fixes follow the same principle: **a `const`/`let` declared directly inside a loop body,
then read inside a function call or a callback, does not reliably get a fresh value per
iteration under the Rhino engine Provengo embeds.** `var`, or factoring the loop body into its
own helper function, both avoid it. Verified in complete isolation (no Provengo code involved,
just the bundled `org.mozilla.javascript` classes) - see `RhinoForOfTest.java`,
`RhinoFuncCallTest.java`, `RhinoSingleLoopTest.java`, `RhinoFixTest2.java` in this directory.

**Not fixed** (out of scope - confirmed unused by any ranking score): `ctdParameterCoverageBreakdown`
has the identical pattern but is a reporting/inspection helper never called by any of the 7
pilot functions or the production default - flagged as a known remaining latent issue, not
touched, since it does not affect any score.

`git diff` confirms these are the ONLY changes to the file (plus the pre-existing, unrelated
state-feature-merge line from before this task) - no ranking formula, State Feature definition,
or CTD classification/universe RULE was changed, only the buggy loop constructs that compute them.

## 2. Rhino regression test results

`tests/CtdUniverseRhinoTest.java` (compiled/run against the real `Provengo.uber.jar`'s Rhino
engine, loading the real `ensemble-code.js`): **24/24 passed**, including:
- CTD_UNIVERSE = 72 unique entries, correct per-action breakdown, Node/Rhino identical.
- All 8 functions (7 pilot + production) defined and callable.
- A hand-computable synthetic 2-trace ensemble scores exactly as hand-calculated for
  `ws1BalancedRankingFunction` AND `hy2ProfileBLinearRankingFunction` (the hy2 check specifically
  fails before the `var` fix - confirmed by re-running it against the pre-fix code).
- `perFeatureTraceCount` credits each feature exactly once (not stuck/doubled).

This fails before the fix (confirmed directly: reverting just the CTD_UNIVERSE hunk reproduces
11/19 failures with 40/5 instead of 72/72) and passes after - a true fails-before/passes-after
regression test, run in the actual Rhino environment as the task required, not Node.

## 3. Node regression test results

`ensemble-code.test.js` 9/9, `ctd-parameter-coverage.test.js` 51/51, `pilot-ranking-integration.test.js`
43/43 - all still pass (these never exercised the bug, since Node/V8 does not have it, but
confirm nothing else broke).

## 4. Printed vs. recomputed scores

See `POST_FIX_RERUN_RESULTS.md` - all 8 functions, real `provengo ensemble` runs: printed CLI
rank and independently recomputed score match EXACTLY (diff 0.000) for every one, including the
production default. This was false for every function before the fixes (see
`CLI_RANK_ROOT_CAUSE.md` and this round's own debugging transcript).

## 5. Is the original bug resolved?

Yes, for the scoring-relevant code path, confirmed by real execution, not just code review. The
corrected runtime now optimizes the TRUE State + CTD objective (the one `extract_selected.js`/
Node have always correctly recomputed), not a degenerate proxy. The genetic optimizer's fitness
function and the console's final print both now agree with offline recomputation.

## 6. Remaining limitations

- `ctdParameterCoverageBreakdown` (unused diagnostic helper) still has the same pattern - flagged,
  not fixed (out of scope, never called by any score).
- Disk space on this machine is critically low (see the Final Response) - the full 3-pool rerun
  was not completed; 1 pool's full 8-function comparison was, with exact matches throughout.
- Optimizer non-determinism (no seed) is unchanged by this fix - still a separate, pre-existing
  limitation documented in earlier rounds' reports.
