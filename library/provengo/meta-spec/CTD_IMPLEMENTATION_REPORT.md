# CTD Parameter Coverage — Implementation Report

Branch `parameter-coverage-redesign` @ `424c04c` (working tree, uncommitted). Implements the
26-unit design proposed in `CTD_REDESIGN_ANALYSIS.md`. Not committed or pushed, per instruction.

## 0. Pre-implementation reconfirmation

Re-verified against the actual merged `interfaces.library.js` (not re-cited from the prior
report) before writing any code:

- **26-unit count**: re-derived by grepping every `verifyRejectedDescription(...)` call site for
  "no longer exists"/"does not exist" text, action by action. Confirmed, no discrepancy:
  createBook=1, createUser=1, createLoan=6, createHold=6, deleteBook/User/Hold=3 each,
  deleteLoan=3. **26 total, unchanged from the proposal.**
- **DELETED vs VALID_NONEXISTENT**: confirmed exact text per action (`"the reader/book no longer
  exists"` vs `"...does not exist"` for create; `"the book/reader/hold/loan no longer exists"` vs
  `"...does not exist"` for delete) - fully consistent, phrasing follows one template
  (`verifyRejectedDescription`) everywhere.
- **deleteLoan's joint classes**: re-confirmed from `tryToDeleteNonexistingLoanAndExpectError`
  (both ids sent plain/unresolved) and `tryToDeleteDeletedLoanAndExpectError` (both RTV-resolved)
  - no generator mixes one deleted + one fine id for a loan *delete*. No discrepancy found.

## 1. The signature question (note 2b) — resolved without extending any function

`classifyCtdCombination(event)` still takes **one event**, unchanged signature, unchanged
callers. DELETED does not need cross-trace history: the deciding text
(`event.data.parameters.description`) is written by the *specific* interface function called
(`tryTo*WithDeleted*` vs `tryTo*WithNonexistent*`) at construction time, already present on that
single event, independent of the SUT's actual response - same "classify the submission, not the
outcome" principle the design already used. No model-layer (`lib_stories.js`) change was needed
or made.

## 2. Code changes (`library/provengo/meta-spec/ensemble-code.js`, CTD section only)

- `CTD_ACTION_ROUTES` (new): maps HTTP verb + URL path regex → action name, replacing the
  `data.model.name`-prefix lookup.
- `CTD_ACTION_SPEC`: fields now declare `source: "parameters"` (ids, uniform for create *and*
  delete) or `source: "body"` (title/name only), plus an optional `deletedPattern` per id field.
  `deleteLoan` is `{ joint: true, deletedPattern, nonexistentPattern }` - classified directly from
  description text, not per-field.
- `ctdExtractFieldValue`/`ctdExtractRawValues` (rewritten): read `data.parameters[name]` or
  JSON-parsed `data.body[name]` per field; `null` for joint specs (handled separately).
- `ctdIdentifyAction` (new): verb + path → action, replacing `data.model.name` parsing.
- `classifyCtdCombination` (rewritten): identifies the action, reads `description` once, applies
  each field's classifier, then overrides `VALID`→`DELETED` if `deletedPattern` matches; joint
  actions go through a separate 3-way branch straight off `description`.
- `CTD_FEASIBLE_COMBINATIONS_BY_ACTION`: replaced with the 26-unit table from §0.
- `CTD_UNIVERSE_SIZE` comment and the one docstring mentioning "72" updated to 26.

**Untouched, as instructed:** `classifyCtdIdValue`/`classifyCtdStringValue` (generic, no failing
case required a change), the Rhino-safe `CTD_UNIVERSE` build loop and `classifyAndRecord` closure,
`ctdParameterCoverageFunction`/`Breakdown`/`coverageBreakdownV3`/`combinedCoverageFunctionV3`,
`STATE_FEATURES`/`distinctStateFeaturesHit`/`rankingFunction`, `GOALS`/`described`/`countMetGoals`,
and all 7 pilot ranking functions. Confirmed via `git diff`'s hunk ranges - every change sits
between the old `classifyCtdStringValue` and `ctdParameterCoverageDetails`, nothing before or
after.

## 3. Tests

**`ensemble-code.test.js`: 9/9 passed, unchanged** (State Coverage only, not touched by this
redesign).

**`ctd-parameter-coverage.test.js`: fully rewritten, 58/58 passed** (was 32/51 passing
pre-redesign against now-obsolete fixtures). New coverage includes:
- DELETED vs VALID_NONEXISTENT with the **identical numeric id** (`id=1`, T4a-d) - the core new
  distinction, plus a business-rejection case confirming it stays `VALID`, not a new class.
- Negative tests for infeasible combinations (`createLoan:DELETED,DELETED` - real but
  outside-universe, T6a-f), confirming `CTD_UNIVERSE_SIZE === 26` exactly.
- A full 26-unit synthetic-fill test (T7) confirming `ctdParameterCoverageBreakdown` hits all 26
  with zero outside-universe classifications, and scores exactly 100.
- Malformed/missing metadata safety (T10a-i): no method/url, non-string method/url, null event,
  no data, unparseable JSON body - all return `null`/a safe class, never throw.
- `deleteLoan`'s joint classification exercised directly (T9b-d).

## 4. Real-runtime validation (not just unit tests)

1. Generated a **fresh** real `provengo sample --size 8 --max-length 80` against a live `sut.py`
   on this exact working tree (8 traces, 622 events).
2. Ran the redesigned `ctdParameterCoverageDetails` against that real trace via Node `vm`:
   **26/26 units hit, score 100, 0 outside-universe classifications** - confirms the 26-unit
   universe isn't just theoretically complete, it's reachable in one small real sample.
3. Ran the **actual Provengo CLI** (`provengo ensemble --ranking-function=combinedCoverageFunctionV3
   --size=5`) against that same sample, through the real Rhino engine (not Node): the
   GeneticOptimizer completed and reported **rank 51.923** - non-zero, and consistent with a
   50/50 state+CTD blend where both terms now contribute. **CTD Parameter Coverage is confirmed
   no longer silently zero**, in the real runtime, not just in a mocked test.

## 5. Scope compliance

`git diff --stat`: only `ensemble-code.js` and `ctd-parameter-coverage.test.js` changed (278
insertions/198 deletions). No ranking-formula, State Coverage, GOALS, `interfaces.library.js`,
`lib_stories.js`, or `master` changes. Nothing staged, committed, or pushed. All raw traces and
historical experiment results untouched (new sample saved only to the gitignored
`products/run-source/`).

## 6. Known limitation (superseded - see §7)

Only one 8-trace real sample was used for runtime confirmation (step 4.1) - sufficient to prove
non-zero/reachable, not a statistically broad validation. A larger confirming sample is
recommended before treating this as fully characterized, same caveat `CTD_REDESIGN_ANALYSIS.md`
already flagged.

**Correction (2026-11-17): the §4.3 "rank 51.923" result above was not actually a correct,
fully-functioning real-runtime score - it was a different, real production bug that happened to
produce a plausible-looking non-zero number. See §7.**

## 7. Rhino const-in-indexed-loop bug - found, confirmed, fixed, re-validated

**Found:** a follow-up, read-only review (before any commit) independently recomputed §4.3's exact
ensemble with `combinedCoverageFunctionV3` and got **100**, not 51.923 - a real, unexplained
discrepancy on the *same* ensemble, same ranking function. Investigated live (see
`tests/discrepancy_investigation/DISCREPANCY_INVESTIGATION.md` for the full writeup, decompiled
bytecode, and reproduction commands/logs).

**Root cause, confirmed with very high confidence:** this Rhino build caches the first value of a
`const`/`let` declared *inside* a loop body when that declaration indexes an array by the loop
counter (`const x = arr[i]`) - `x` keeps referring to `arr[0]` on every later iteration even though
`i` itself advances correctly, and even though re-indexing `arr[i]` directly (no intermediate
variable) is correct every time. Reproduced three times live against the real CLI, then reduced to
a minimal, deterministic, single-threaded, no-concurrency 3-line Rhino script with no dependency
on this project at all - ruling out the GeneticOptimizer's parallel fitness evaluation as a factor.

This is a broader trigger than the `CTD_UNIVERSE`/`ctdParameterCoverageDetails` fix documented in
the code's own comments from the earlier fix round (which described the risk only for a *nested
loop or callback* reading a stale outer binding). A single, non-nested loop that merely does
`const x = arr[i]` and reads `x`'s properties in the *same* iteration is **also** affected - which
is exactly why this review's earlier manual inspection (looking only for the nested-loop/callback
shape) did not flag it.

**Two affected sites, both newly introduced or newly exercised by this redesign:**

1. **`ctdIdentifyAction`** (on the live scoring path): `const route = CTD_ACTION_ROUTES[i]` inside
   `for (let i = 0; i < CTD_ACTION_ROUTES.length; i++)`. Effect: every event was tested only
   against `CTD_ACTION_ROUTES[0]` (`createBook`); anything else returned `null` from
   `ctdIdentifyAction`, so `classifyCtdCombination` also returned `null` and the event was silently
   excluded from CTD classification entirely. Only `createBook:VALID` was ever reachable - exactly
   why §4.3 scored 1/26 = 3.846% CTD (not 0%, since `createBook` calls were present), combined with
   a correct 100% State score: `100*(0.5*1 + 0.5/26) = 51.923`, matching the old rank to three
   decimals. This function is new in this redesign (replaced the old `data.model.name` lookup), so
   it was never covered by the earlier fix round.
2. **`ctdParameterCoverageBreakdown`** (diagnostic/reporting only - not on the score path, which
   uses `ctdParameterCoverageFunction`/`ctdParameterCoverageDetails` instead): the identical
   pattern on `const action = actions[i]`. Effect: every iteration wrote to the same
   `perAction["createBook"]` key, so the breakdown report collapsed to one action instead of eight.
   Pre-existed this redesign but was apparently never exercised against a real multi-action Rhino
   run before (Node-only tests pass trivially since Node doesn't have this bug), so it sat latent.

**Fix applied** (both sites, same technique, mirroring `CTD_UNIVERSE`'s already-safe IIFE style -
direct indexing, no intermediate per-iteration `const`):

```js
// ctdIdentifyAction
for (let i = 0; i < CTD_ACTION_ROUTES.length; i++) {
    if (d.method === CTD_ACTION_ROUTES[i].method && CTD_ACTION_ROUTES[i].path.test(path)) {
        return CTD_ACTION_ROUTES[i].action;
    }
}
```
```js
// ctdParameterCoverageBreakdown - combos/action looked up via actions[i] directly throughout,
// including inside the inner loop and the final perAction[actions[i]] assignment.
```

No classification rules, route definitions, feasible-combination tables, or scoring formulas were
changed - only the unsafe intermediate bindings were removed. `git diff` confirms the edits are
scoped to exactly these two loop bodies.

**Regression testing:**
- `ensemble-code.test.js`: **9/9 passed**, unchanged.
- `ctd-parameter-coverage.test.js`: **58/58 passed**, unchanged (Node alone cannot see this bug -
  it is Rhino-specific - so an unchanged Node pass count is expected and was never sufficient on
  its own).
- `test_v013.py` (Gera's validation suite): **8 tests, 7 OK + 1 skipped** (env-var-gated Java
  compile check, same as every prior run) - no regression.
- **New**: `tests/CtdIdentifyActionRhinoTest.java`, executed through the real
  `Provengo.uber.jar`-bundled Rhino engine (not Node) - **16/16 passed**, including all 8 action
  routes individually (`createBook` through `deleteLoan`), `ctdParameterCoverageBreakdown.perAction`
  correctly showing all 8 keys, an 8-distinct-action ensemble correctly hitting 8 distinct CTD
  units, `CTD_UNIVERSE_SIZE` unchanged at 26, and 5 repeated single-threaded calls staying
  consistent.

**Real-runtime re-validation**, fresh sample + ensemble (not reusing §4's artifacts):
- CLI (`provengo ensemble --ranking-function=combinedCoverageFunctionV3 --size=5`): **rank
  100.000**.
- Independently recomputed in Node against the exact written `ensemble.json`: `state=1,
  parameter=1, combined=100` - agrees with the CLI exactly (0 tolerance needed; this ensemble
  happened to reach full coverage, which is itself only possible now that more than one action can
  be classified at all).
- Directly confirmed multiple distinct action types classified in this real ensemble (not just a
  round score): `createBook` 1/1, `createUser` 1/1, `createLoan` 6/6, `createHold` 6/6, `deleteBook`
  3/3, `deleteUser` 3/3, `deleteHold` 3/3, `deleteLoan` 3/3 - all 8 actions, all units.
- `CTD_UNIVERSE_SIZE` confirmed unchanged at 26 throughout.

**Invariants reconfirmed unchanged:** all 7 pilot ranking functions, all 5 `STATE_FEATURES`,
`GOALS`, no fuzzing-related code reintroduced (`grep -i fuzz` matches only the explanatory comment
noting fuzzing is gone). `master` unchanged at `44adbe9`; backup branch
`parameter-coverage-redesign-backup-ece67d7` unchanged at `ece67d7`. Nothing staged, committed, or
pushed.

**§4.3's "rank 51.923...consistent with a 50/50 blend" framing was therefore wrong** - it was
numerically consistent with a 50/50 blend, but only because the CTD half was itself broken in a way
that happened to produce a plausible-looking non-zero number, not because the redesign was working
correctly end-to-end. The real-runtime validation in this section (100.000 CLI rank, independently
confirmed, with 8/8 action types verified individually) is the first validation of this redesign
that is actually trustworthy against the real Rhino engine.
