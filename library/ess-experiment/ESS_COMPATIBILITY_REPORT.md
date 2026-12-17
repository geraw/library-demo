# ESS (StrictGuidedRun) Compatibility with the Single-Event-Actions Architecture

Branch `parameter-coverage-redesign` @ `5e637c6`, `master` @ `44adbe9` (both verified unchanged
before and after this investigation). Read-only throughout: `interfaces.library.js`,
`lib_stories.js`, `dal.js`, `ensemble-code.js`, the seven ranking functions, State Coverage, and
CTD were inspected but not modified. No git write performed. This report is the one new file.

**This is a genuinely separate research track from the seven-ranking-function work** in this
same branch - no file under `library/ess-experiment/` was touched by, or touches, any of that
work, and this investigation does not merge the two.

## Bottom line

**ESS is partially broken, in exactly one well-isolated place, and the fix is already
prototyped and proven elsewhere in this repo.** `StrictGuidedRun.java`'s core "is this event the
step's target action" check (`chooserName`/`chooserNameMatches`) depends on a field
(`data.model.name`) that the single-event-actions migration removed entirely - so under the
current model, **every scenario gets stuck at step 1**, full stop. Everything else this
investigation checked - identity/parameter binding, the no-fallback single-pass algorithm,
`BProgramRunner`/`Actuator` integration, and the scenarios' own business-logic meaning - is
sound and does not need to change. This is not a core-model problem: the fix is confined entirely
to `StrictGuidedRun.java`'s own matching helpers, and a working reference implementation of
exactly this fix already exists in this repository (`campaign-v013/V013Match.java`), independently
built and already validated (`test_v013.py` passes repeatedly throughout this research program).

## Phase 1 — findings, in the order asked

### 1. Which event names/structures does ESS currently expect?

The old two-phase/variant model: a descriptive chooser name at `data.model.name` (e.g.
`"createLoan (valid-standard): 1/1"`), identity fields at `data.parameters` directly, or (its
documented fallback paths) `data.model.parameters`/`data.variant.parameters`. Confirmed by direct
code reading (`chooserName()`, `extractParameters()`, `src/StrictGuidedRun.java:5837-5864`).

### 2. Does it rely on the old two-phase chooser/REST-send mechanism?

Yes, explicitly - the file's own header comment (lines 63-87) documents that `createLoan`'s
`stillRelevant` recheck specifically needed the two-phase shape (`isTwoPhaseChooser`/
`isRawRestSend`/`awaitingConfirmation`), and that every other action was already single-sync
even before this migration. Under the new model this distinction is moot, not broken:
`isTwoPhaseChooser` (`data.get("model")==null && data.get("variant")!=null`) is now always
`false` (neither field exists), and `isRawRestSend` (`"REST".equals(lib) && data.get("model")==null`)
is now always `true` for any REST event - which is *actually correct* for a model where every
action is single-sync, just not for the reason its own comment states. **No fix needed here.**

### 3. Does exact target-action matching still work?

**No - confirmed broken.** `matchesChooser()` (the function every step-advance decision goes
through, line 5950-5954) requires `chooserNameMatches(chooserName(event), step.action)` to be
true. `chooserName()`'s only working lookup path reads `data.model.name`; that field no longer
exists on any event (confirmed directly in the current `interfaces.library.js`/`dal.js`, and
independently corroborated by `campaign-v013/README_v013.md`'s own dated survey, 2026-11-16: "no
`data.model = {name, valid}` block, no valid/invalid variant names"). `chooserName()` therefore
always falls through to `event.getName()`, which in the current model is just the bare HTTP verb
(`"POST"`/`"DELETE"`/`"GET"` - confirmed the same way). `chooserNameMatches` requires the name to
*start with* the action (e.g. `"createLoan"`) and *contain* `"valid"`; `"POST"` satisfies neither.
**Every scenario's first step never matches, so no scenario advances past step 1** - independently
confirmed by `campaign-v013/README_v013.md`'s own line: *"Effect of the new model: Every step
STUCK at step 1 (name is `"POST"`)"*.

A second, narrower gap in the same area, caught by cross-checking against `campaign-v013`'s
survey rather than by my own code reading alone: **`expectsRejection()` only recognizes HTTP 400**
(line 5943, `((Number) c).intValue() == 400`), but the current model's business-rule rejections
also use 404 (nonexistent/deleted entity - confirmed throughout this research program's own CTD
work, e.g. `"the book does not exist"` → `expectedResponseCodes:[404]`). `campaign-v013`'s own
table: *"Rejection = expected code 400 only, never a target... 404 checks not recognised; no
rejection can be a scenario step."* Any future scenario wanting to target a 404-style rejection as
its own step would silently fail to recognize it as such (today's 37 scenarios don't appear to
need this - none use `expectBlocked`/rejection-targeting in a way this gap would hit immediately,
but it is a real, confirmed limitation to fix alongside the name-matching issue, not a new one).

### 4. Do the target actions still exist in the new architecture?

**Yes.** Every `action` string used across the scenario catalog (`createUser`, `createBook`,
`createHold`, `createLoan`, `deleteLoan`, `deleteHold`, `deleteBook`, `deleteUser` - confirmed by
reading the full `Step`/`Scenario` definitions) maps directly onto an HTTP operation that still
exists, unchanged in business meaning, in the current `interfaces.library.js`. The *capability*
being tested was never removed - only the *name* ESS uses to recognize it.

### 5. Does parameter extraction/event selection need adaptation?

**Parameter extraction: mostly no.** `extractParameters()`'s *primary* path (`data.parameters`
directly) already matches the current model exactly (confirmed: every current event carries its
identity fields there). Its two fallback paths (`data.model.parameters`/`data.variant.parameters`)
are now dead code (harmless - never reached, since neither field exists - but worth removing for
clarity during the fix, not because they cause any wrong behavior).

**Event selection (the `select()`/`AbstractEventSelectionStrategy` plumbing): no adaptation
needed.** This machinery just asks BPjs "what's on offer" and applies `matchesChooser` to decide;
once `matchesChooser`'s own name-matching input is fixed, this layer needs no change.

### 6. Do the existing ESS scenarios remain semantically valid?

**Yes.** Scrutinized the full `scenarios1()` table (business sequences like "create user → create
book → create hold → create loan", with explicit identity binding so later steps refer back to
the *same* user/book/hold) - every one of these sequences describes a business operation that
still exists and still behaves the same way in the current model (none of them depend on fuzzing,
malformed requests, or the removed variant-generation layer at all - they are pure, legitimate
business-rule sequences, exactly the kind of thing `interfaces.library.js`'s still-present
`tryTo*AndExpectError` functions and plain create/delete operations already support). No scenario
needs rewriting for architectural reasons.

### 7. Which previous ESS results remain valid, and which need rerunning?

**None of `StrictGuidedRun.java`'s own historical runs can be treated as validated against the
current single-event-actions model** - it has never successfully run against it (confirmed: it
gets stuck at step 1 for every scenario, so it could not have produced a meaningful result here
yet). The specific finding this tool is known for in this research program (the
`UserBook.CanCreateLoan` staleness bug, fixed upstream at commit `c37722b` on branch
`guided-ess-reachability-check`) remains historically valid **as a finding about the
pre-single-event-actions model** - it is not invalidated, but it has not yet been re-confirmed
against the current model either; re-running after the fix below would be the natural way to
reconfirm it still holds (the underlying `dal.js`/business-rule fix it validated was not reverted
by this migration, per the merge-reconciliation work already done in this research program's
other track, but "not reverted" and "re-verified by this specific tool" are different claims).

**Campaigns v001-v012** (frozen-input replays, per `campaign-v013/README_v013.md`'s own framing:
"v012 → v011 → v009 → v006 → v004 keep replaying their frozen inputs and remain the historical
evidence") remain valid as historical evidence of the old architecture, untouched and not
re-runnable against the new one by design (they replay frozen, not live, input).

**Campaign v013 is a separate, already-compatible track - not what this task investigated, but
worth distinguishing clearly so it isn't confused with `StrictGuidedRun.java`'s own state.** It
runs its own harness (`V013GuidedSuiteHarness.java`/`V013Scenarios.java`/`V013Match.java`) against
the live single-event-actions model and has been passing throughout this entire research program
(`test_v013.py`, run repeatedly elsewhere in this session, consistently 7 OK + 1 environment-gated
skip). It is evidence that adapting this family of tooling to the new architecture is both
necessary and already demonstrated to work - not a substitute for fixing the canonical
`src/StrictGuidedRun.java` itself, which is what Phase 1 was asked to assess.

## Phase 2 — migration plan (changes isolated to `library/ess-experiment/`; no core-model change needed)

No "stop and explain" trigger was found - every required change is confined to
`StrictGuidedRun.java`'s own matching helpers. Nothing in `interfaces.library.js`/`lib_stories.js`/
`dal.js`/`ensemble-code.js` needs to change, and nothing about Gera's business logic is at fault -
the business logic ESS targets is intact; only ESS's own, separate way of recognizing it is
stale.

1. **Replace `chooserName()`'s body** with transport-shape-based naming (method + URL path +
   `expectedResponseCodes` + `parameters`) instead of the now-gone `data.model.name` lookup. A
   complete, working reference implementation already exists:
   `campaign-v013/V013Match.java`'s `actionName()` - it reconstructs a
   `"createBook (valid): 3"`-style string from exactly those fields, which is *already
   compatible* with the existing `chooserNameMatches()` heuristic without touching that function
   at all. Porting this logic in is the single highest-leverage change.
2. **Extend `expectsRejection()`** to recognize any 4xx (or at minimum also 404), not only 400 -
   `V013Match.actionName()`'s own rejection-naming approach (`"rejectDeleteUser404 (valid): ..."`)
   shows one proven way to fold this into the same transport-shape naming step instead of patching
   `expectsRejection` separately.
3. **Remove the now-dead fallback paths** in `extractParameters()` (`data.model.parameters`,
   `data.variant.parameters`) for clarity - optional, not required for correctness, since they are
   simply never reached, not wrong.
4. **No change needed** to: `Step`/`Scenario`/`matchesIdentity`/`applyBinds`, the no-fallback
   single-pass harness (`main()`, `BProgramRunner`/`Actuator` wiring), or the scenario catalog's
   own business content (per Phase 1 Q6).
5. **Preserve exactly** (per the task's explicit requirement, and confirmed nothing above
   threatens these): the strict single-pass, no-retry, no-fallback algorithm itself; the
   `expectBlocked`/`expectReached` feasibility-criteria framing; every scenario's own target
   action sequence and identity-binding structure; and the ability to reproduce the original
   `guided-ess-reachability-check` finding once re-run.

## Tests needed

- Re-run the full existing scenario catalog (37+ scenarios) against the live reference SUT after
  the fix, checking that every `expectReached`/`expectBlocked` scenario resolves as originally
  expected under the new model - not assumed, since the underlying business rules could in
  principle have shifted subtly even though Phase 1 found no evidence of that.
- A small, targeted unit check (mirroring `campaign-v013/test_v013.py`'s own "classifier, trigger
  predicates" tests) confirming the ported naming logic produces the exact expected string for a
  representative sample of current event shapes (create/delete, success/400/404) before trusting
  it against the full catalog.
- Re-run specifically the `UserBook.CanCreateLoan`-related scenario(s) to reconfirm that finding
  still holds under the current model (Phase 1 Q7).

## Summary table: exact files

| File | Change needed | Scope |
|---|---|---|
| `library/ess-experiment/src/StrictGuidedRun.java` | `chooserName()` body replaced (transport-shape naming); `expectsRejection()` extended to 4xx; dead fallback paths in `extractParameters()` optionally removed | Only this file |
| `library/ess-experiment/campaign-v013/V013Match.java` | None - read as reference/reusable logic, not modified | Reference only |
| `interfaces.library.js` / `lib_stories.js` / `dal.js` / `ensemble-code.js` | None | Untouched |

Nothing staged, committed, or pushed. No historical ESS result deleted or overwritten. Waiting
for approval before implementing any of the above.
