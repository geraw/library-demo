# ESS (StrictGuidedRun) Migration to the Single-Event-Actions Architecture

Branch `parameter-coverage-redesign` @ `5e637c6`, `master` @ `44adbe9` (both unchanged before and
after this work). Changes confined entirely to `library/ess-experiment/`: one modified file
(`src/StrictGuidedRun.java`) and one new file (`src/ChooserNameMigrationTest.java`). No git write
performed -- nothing staged, committed, or pushed.

This is the approved implementation of the plan in `ESS_COMPATIBILITY_REPORT.md` (Phase 1
investigation + Phase 2 plan, both read-only). `StrictGuidedRun.java` remains the canonical ESS
implementation; `campaign-v013/V013Match.java` was used only as a technical reference for the new
event structure and was not imported, called, or modified.

## What changed

### 1. `chooserName()` -- action identification

Replaced the old lookup (`data.model.name`, a field the single-event-actions migration removed
entirely) with transport-shape-based naming, ported from `campaign-v013/V013Match.java`'s
`actionName()` logic (not called directly -- reimplemented in `StrictGuidedRun.java` itself so it
stays self-contained):

- `method` (POST/DELETE/GET) + URL path segment (`books`/`users`/`loans`/`holds`) -> base action
  name (`createBook`, `deleteUser`, `readBookDetail`, ...).
- `expectedResponseCodes`: all-2xx -> success name (`"createBook (valid): 3"`); any non-2xx ->
  a distinct `"rejectDeleteUser404 (valid): ..."`-style name, so a rejection can never collide
  with its action's own success name even though both share the same request shape.
- `parameters` (`id`/`userId`/`bookId`/`description`) -> the identity suffix, with a deliberately
  nonexistent id (>= 1,000,000,000) printed as `"missing"` in rejection names only (matching
  `NONEXISTENT_ID`'s existing exclusion of such ids from ever being treated as a real target in
  `chooserNameMatches()`, which was not changed).

Non-REST events, and REST events whose path doesn't start with a known entity segment, still fall
back to `event.getName()` exactly as before.

### 2. `expectsRejection()` -- rejection recognition

Generalized from "expected code is exactly 400" to recognize HTTP 404 (nonexistent/already-deleted
entity) alongside 400 (business-rule rejection, e.g. a stale request). A 2xx response is never
classified as a rejection, confirmed by the new test (below). In practice `chooserName()`'s own
reject-naming already keeps a rejection from matching its action's success name via
`chooserNameMatches()` alone, so `expectsRejection()` now mainly guards the two-phase
REST-send-confirmation path, which is itself dormant under the current model (see next point) --
kept correct rather than left narrower than the model actually needs.

**Follow-up review (same task, before any commit): whitelist, not a non-2xx blacklist.** The
first pass implemented this as "any code outside 2xx" rather than "exactly 400 or 404". Reviewed
specifically for whether that could misclassify an HTTP 5xx, a redirect, or a transport failure as
an "expected business-rule rejection":

- **Transport failures never reach this field at all.** `expectedResponseCodes` is the request's
  own *pre-declared* expectation, attached before the request is sent (it's what the actuator
  later checks the real response against) -- not an observed outcome. A connection failure or
  timeout is a Java-level exception during the actual send, not a value that ever populates
  `expectedResponseCodes`, so there's no code path by which a transport failure could reach this
  function as a code at all.
- **5xx and 3xx are a real risk for the blacklist form, not today but going forward.** Exhaustive
  grep of every literal `expectedResponseCodes` array in `interfaces.library.js` (23 call sites)
  plus `utils.js` (2) confirms only four values are ever declared anywhere in the model, today:
  `200`, `201` (success) and `400`, `404` (business-rule rejection) -- `lib_stories.js` and
  `ensemble-code.js` never set this field at all. So the blacklist and a `{400, 404}` whitelist
  were behaviorally identical *today*. But "any non-2xx" would silently and incorrectly label a
  future `500`/`503`/`429`/`301` as a "business-rule rejection" if one were ever declared for a
  non-business reason (a diagnostic probe, a chaos-test hook) -- exactly the failure mode flagged
  for review, and not something to leave latent just because it's unreachable today.
- **Correction applied:** replaced the blacklist with an explicit whitelist,
  `BUSINESS_REJECTION_CODES = Set.of(400, 404)`, confined to `StrictGuidedRun.java` only. No
  other file, the ESS selection algorithm, historical campaigns, or any ranking function was
  touched.
- **New regression coverage** (`ChooserNameMigrationTest.java`): HTTP 500, 503, 301, and 429 all
  now assert `expectsRejection() == false`; an event shaped like a transport failure (REST event
  with no `expectedResponseCodes` field at all) also asserts `false`; HTTP 400/404 still assert
  `true` after the change. **24/24 passed** (the original 17 plus 7 new).
- **Real-runtime re-verification:** reran the full 542-scenario catalog against the live SUT after
  the fix -- **identical result**: 409/409 `REACHED`, 133/133 correctly blocked, 0 `STUCK`, 0
  `BUG`, 0 errors, 0 no-progress aborts. The whitelist tightening is a no-op on every scenario that
  exists today (confirming the exhaustive-grep claim empirically, not just by code reading) while
  closing the latent misclassification risk for codes that don't exist yet.

`chooserName()`'s own reject-naming (`success = !codes.isEmpty(); for (code) if (code<200||>=300)
success=false;`, used only to construct a descriptive string for matching, not a pass/fail guard)
still uses the broader non-2xx form and was deliberately left as-is -- out of scope for this
review, lower-impact (worst case an unmatched descriptive name, never a false success/rejection
classification), and the task asked for a minimal, confined correction. Noting it here for
visibility, not as an open defect.

### 3. Everything else -- unchanged, as planned

- `isTwoPhaseChooser`/`isRawRestSend`/`awaitingConfirmation`: left untouched. Per the Phase 1
  investigation, these are now vacuously `false`/`true` respectively for every event (neither
  `model` nor `variant` exists anymore), which is *correct* for a model where every action is
  single-sync -- just not for the reason their own comments describe. No behavior change needed.
- `extractParameters()`: simplified to its one real path (`event.data.parameters`). The two old
  fallback paths (`data.model.parameters`, `data.variant.parameters`) were confirmed dead
  (neither field exists under the current model) and removed for clarity, per the compatibility
  report's optional cleanup item -- not a behavior change.
- `Step`/`Scenario`/`matchesIdentity`/`applyBinds`/`matchesChooser`, the no-fallback single-pass
  harness (`main()`, `runScenario()`, `BProgramRunner`/`Actuator` wiring), and the full scenario
  catalog (hand-written + 501 sample-derived) -- none modified.

## Tests

### New: `src/ChooserNameMigrationTest.java`

Reflection-based unit test against hand-built single-event-actions-shaped `BEvent`s (no Rhino/CLI
needed -- pure JVM, mirrors `campaign-v013/test_v013.py`'s "classifier" tests). Covers every item
Phase 2 called for:

- POST and DELETE action identification (`createBook`, `createLoan` with `userId`/`bookId`
  identity, `deleteBook`, `deleteLoan` with its two-segment `/loans/{userId}/{bookId}` path).
- Endpoint matching robust to a query string and the entity-path lookup.
- Parameter extraction (`extractParameters` reads `event.data.parameters` directly).
- Exact target matching: case-sensitive (no fuzzy matching), and a 10+-digit nonexistent id is
  excluded exactly as `NONEXISTENT_ID` already required.
- HTTP 400 and 404 rejection handling, and that a 2xx response is never classified as a rejection.
- A rejected `createLoan`/`deleteBook` attempt never matches its own action name via
  `chooserNameMatches()`, even though it shares the same request shape as a real success.
- Non-REST events still fall back to `event.getName()`.

Compile and run (from `library/ess-experiment/`, Windows-style classpath -- the POSIX-style
`/c/...` form silently drops the jar from the classpath under Git Bash, so use backslashes):

```
javac -cp "C:\Program Files\Provengo\Provengo Cli\Provengo.uber.jar" -d out src/StrictGuidedRun.java src/ChooserNameMigrationTest.java
java -cp "out;C:\Program Files\Provengo\Provengo Cli\Provengo.uber.jar" ChooserNameMigrationTest
```

**Result: 17/17 passed, 0 failed** (initial run); **24/24 passed, 0 failed** after the
`expectsRejection()` whitelist follow-up review added 7 more cases (5xx/redirect/transport-failure
non-classification) -- see "Follow-up review" under item 2 above.

### Existing: `campaign-v013/test_v013.py`

No file under `campaign-v013/` was modified by this migration (confirmed via `git status`), so
this suite's own prior passing state is untouched by construction -- it exercises an entirely
separate harness (`V013Match`/`V013Scenarios`/`V013GuidedSuiteHarness`), not
`StrictGuidedRun.java`. A courtesy re-run was started as an extra sanity check but was taking
unexpectedly long against the live SUT and was stopped rather than left blocking this report; it
was not touching any file this task changed, so it does not gate this migration's own evidence
(the new unit test and the full real-runtime run below).

### Real runtime: `StrictGuidedRun` against the live Provengo model

```
java -cp "out;C:\Program Files\Provengo\Provengo Cli\Provengo.uber.jar" StrictGuidedRun ../provengo
```

Ran the full existing catalog -- 542 scenarios (37 original hand-written + 501 sample-derived,
nothing added or removed) -- against the live `python sut.py` (localhost:23242) and the current
`library/provengo` model, SUT reset before every scenario exactly as before.

| Outcome | Count | Meaning |
|---|---|---|
| `REACHED` | 409 | Every `expectReached` scenario reached its full target sequence |
| `OK: correctly blocked` | 133 | Every `expectBlocked` scenario was blocked at the expected point |
| `STUCK` (unexpected) | 0 | No positive scenario failed to reach its target |
| `BUG: REACHED` (unexpected) | 0 | No blocked scenario was wrongly reached |
| `[ERROR]` | 0 | No runtime exceptions |
| "giving up" (no-progress abort) | 0 | No unintended fallback or stall anywhere in the run |

409 + 133 = 542/542 accounted for, every one resolving to its originally expected outcome. Before
this fix, per the compatibility report, every single scenario got stuck at step 1 (`chooserName()`
always returned the bare HTTP verb, which never matched any target action) -- this is the first
time `StrictGuidedRun.java` has successfully run against the single-event-actions model at all.

Sample transcript line confirming exact-identity tracking still works correctly across multiple
live entities (two holds on two different books for the same user, each with its own bound id,
from the "One user holds TWO different books simultaneously" scenario):

```
>>> step 4/5 reached via: createHold (valid): 1 1/1   bindings={book2=2.0, book1=1.0, user=1.0}
>>> step 5/5 reached via: createHold (valid): 2 1/2   bindings={book2=2.0, book1=1.0, user=1.0}
```

The historical `UserBook.CanCreateLoan` staleness finding (fixed upstream at `c37722b`) is
re-confirmed as still holding under the current model: every loan-staleness/busy-pair scenario in
the catalog (e.g. "2.9.3-extreme Second active Loan for the SAME user on a DIFFERENT book (should
be BLOCKED)") resolved `OK: correctly blocked` in this run.

## Historical preservation -- confirmed

- Campaigns `v001`-`v012` and `campaign-v013`: no file touched (`git status` shows no change
  under either path).
- Prior ESS reports (`HOME_HANDOFF_20261019_v001.md`, `RESEARCH_CHECKPOINT_20261019_v001.md`,
  `run-output.txt`, `ESS_COMPATIBILITY_REPORT.md`): untouched.
- Scenario catalog: unchanged in content (same 542 scenarios, same business meaning); only the
  *matching* logic that recognizes them against live events was fixed.

## Final git status

```
 M library/ess-experiment/src/StrictGuidedRun.java
?? library/ess-experiment/src/ChooserNameMigrationTest.java
?? library/ess-experiment/ESS_MIGRATION_REPORT.md
```

(`library/ess-experiment/out/` and `ESS_COMPATIBILITY_REPORT.md` were already untracked before
this task.) Current branch `parameter-coverage-redesign`, HEAD still `5e637c6`, `master` still
`44adbe9` -- both confirmed unchanged. Nothing staged, committed, or pushed. Waiting for approval
before any git write.
