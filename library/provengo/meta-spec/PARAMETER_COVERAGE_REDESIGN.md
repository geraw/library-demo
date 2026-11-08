# Parameter Coverage Redesign — Research & Implementation Report

Status: implemented and tested on local branch `parameter-coverage-redesign`, **not pushed, not
merged into `master`**. Additive only: the original `parameterCoverageFunction`/
`parameterCoverageDetails`/`combinedCoverageFunction`/`COVERAGE_WEIGHTS` are byte-for-byte
unchanged and remain independently runnable. The 8 State Coverage features and `rankingFunction`
are completely untouched.

## 1. Current implementation and why it is insufficient

`parameterCoverageFunction`/`parameterCoverageDetails` (`ensemble-code.js`, pre-existing) only
recognize `POST` events whose `data.parameters.description` starts with `"Create: Loan"`/
`"Create: Hold"`, extracting `userId`/`bookId` and counting distinct pairs out of a fixed
`NUMBER_OF_USERS * NUMBER_OF_BOOKS = 16` universe per relation type. Its own comment already
discloses that it only proves a request was *emitted*, not that the SUT accepted it.

**Core weakness, demonstrated with real SUT code** (`library/sut/sut.py`): `add_loan`
(line 244) checks `parse_positive_int` (missing/non-numeric/negative/zero), then referential
existence of userId/bookId (lines 258/260), then the per-user and per-book caps (lines 263/265),
before reaching the success branch. Loan pairs `(1,2)`, `(2,3)`, `(3,4)`, `(4,1)` all exercise the
identical happy-path branch — 16/16 "coverage" is fully achievable while never triggering a cap
rejection, a nonexistent-reference rejection, or a single malformed-request rejection. The metric
measures *numeric ID diversity*, which this SUT's control-flow structure shows does **not**
correspond to *behavioral diversity*: the business-rule-relevant axis is which code branch a
request exercised, not which specific user/book numbers were involved. Meanwhile
`interfaces.library.js` generates far richer invalid-shape diversity (missing/wrong-type/null/
zero/negative/empty fields, per action) than the old metric measures at all.

## 2. Alternatives investigated

| # | Candidate (category) | Verdict | Why |
|---|---|---|---|
| 1 | ID-relationship partition (existing-entity vs nonexistent-entity vs out-of-range) (A) | **Rejected** | Requires replaying model state to know ground truth at each point (not just reading `event.data`) — real implementation-complexity cost; also conceptually borderline-overlapping with "entity existence," a State-adjacent notion. Its main value (catching referential-integrity regressions) turns out to be achievable for free by the chosen design's `REJECTED_BY_RULE` class, without state replay. |
| 2 | True pairwise field-interaction coverage (userId-class × bookId-class) (B) | **Rejected** | `add_loan`/`add_hold` *short-circuit* on the first failing field check (`sut.py:247-265`) — the SUT's response never reveals whether a second field was *also* invalid once the first check already failed. Counting (userId-class × bookId-class) combinations would be counting request-construction diversity the model generates, not response-observable behavioral diversity the SUT can actually distinguish — "inventing coverage units the model/SUT cannot exercise," explicitly against the Phase 3 criteria. |
| 3 | **Request Outcome-Class Coverage (C+D combined)** | **Selected** | See §3. |
| 4 | Finer-grained per-invalid-reason split of #3 (D) | **Deferred, not implemented** | Genuinely higher-resolution (distinguishes MISSING/NULL/ZERO/NEGATIVE/WRONG_TYPE/EMPTY per action instead of one `REJECTED_MALFORMED` bucket), but requires per-action-type reachable-subset bookkeeping (id-based actions never reach EMPTY; string-field actions never reach ZERO/NEGATIVE) to avoid inventing unreachable universe cells, and a larger, harder-to-explain-to-the-advisor universe. Recommended as a possible future refinement, not the shipped default — see §9. |
| 5 | Endpoint × HTTP-method surface coverage (E) | **Rejected** | Too coarse — only ~10 endpoints exist total; any reasonably diverse ensemble saturates this near-instantly, giving near-zero discriminating power. Included to show the "just touch every endpoint" idea was considered and explicitly rejected for triviality, not silently dropped. |

## 3. Final design: Request Outcome-Class Coverage

**Coverage unit**: a pair `(action, outcomeClass)`.

**Universe** (fixed, statically enumerated — not derived from trace data):
`ACTIONS = {createBook, createUser, createLoan, createHold, deleteBook, deleteUser, deleteLoan, deleteHold}`
(exactly the 8 SUT-mutating endpoints that `interfaces.library.js` fuzzes with both a valid and an
invalid-shape variant family), `OUTCOME_CLASSES = {ACCEPTED, REJECTED_BY_RULE, REJECTED_MALFORMED}`.
`|U| = 8 × 3 = 24`.

Read-only actions (`readBookDetail`, `readLoans`) are **deliberately excluded**: their
search/read routes always return 2xx for any well-formed id (`sut.py`'s search/get routes have no
business-rule-rejection branch distinct from the malformed-id branch) — a `REJECTED_BY_RULE` cell
for them would be a universe slot the SUT structurally cannot ever produce. Verified from the
actual route bodies, not assumed.

**Classification** (`classifyRequestOutcome`, `ensemble-code.js`): for each event, read
`data.model.name` (already set by `requestOneOfDirect` on every such event, e.g.
`"createLoan (invalid - userId is zero): 3/7"`). Parse the leading `<action> (` segment; if
`action ∉ ACTIONS`, ignore. Parse the parenthesized label:
- starts with `"invalid"` → `REJECTED_MALFORMED` (collapses the model's finer per-field reason
  labels into one class — see §2 row 4 for why).
- starts with `"valid"` → read `data.expectedResponseCodes` (already *live-verified* against the
  real SUT during `provengo sample` generation — Provengo's REST actuator fails the run on a
  mismatch, and the model's own DAL EventSets, e.g. `interfaces.library.js:212`'s `AnyBookAdded`,
  already rely on `hasExpectedCode()` as their success signal — this project's own prior
  investigation, RESEARCH_SUMMARY.md/Phase 9A, established that `provengo sample` makes real live
  HTTP calls; this design inherits that established fact rather than re-deriving it from scratch
  this session). Contains 200/201 → `ACCEPTED`; otherwise → `REJECTED_BY_RULE` (a well-formed
  request the SUT still rejected: a cap conflict, "Loan already exists", a nonexistent-reference
  400, a not-found/already-deleted 404 — `sut.py:258-265` is exactly the code this class targets).

Any event missing `data.model.name`, with an unrecognized action, with a label that is neither
`"valid"` nor `"invalid"`-prefixed, or with a non-array-like `expectedResponseCodes`, classifies
to `null` and is silently ignored (handles missing/malformed trace entries per Phase 3 point 9).

**Scoring**: `requestOutcomeCoverageFunction(ensemble) = |⋃ᵢ classify(traceᵢ's events) \ {null}| / 24 × 100`
— a `Set` union across all traces in the ensemble, so repeated hits of the same unit (within one
trace or across traces) count once. Deterministic (pure function of trace data), monotonic
(adding a trace can only add Set members, never remove one — confirmed by test T4a/T4b).

**Why this meets the 10 Phase-3 criteria**: recognizably Parameter (per-event request-shape/
outcome diversity), not renamed State (no entity-relationship predicate, no cross-entity query —
verified no unit corresponds to anything the 8 State features represent); rewards meaningful
diversity, not arbitrary IDs (confirmed: repeating the same unit with different userId/bookId
values does NOT raise the score — test T3f/T4b); explicit universe (24, hardcoded); well-defined
normalization (`/24`); deterministic (test T5); works for multi-trace ensembles (Set union, same
pattern as every other coverage function in this file); handles missing/rejected/malformed
entries (returns `null`, ignored — tests T2a-T2k); minimal overlap with the 8 State features
(by construction — different data source, different semantic axis).

**Combined score (V2)**: `combinedCoverageFunctionV2`/`coverageBreakdownV2`, a **separate**
function from the existing `combinedCoverageFunction`/`coverageBreakdown` (which still uses the
OLD parameter metric, completely unchanged) — `combined = 100 × (wState × state + wParam × parameter)`.

**Flagged explicitly, not silently decided** (per this task's own authorization boundary): the
old combined function's weights object is a 3-way shape (`{state, parameter:{loan,hold}}`)
because the old metric had two independently-weightable sub-components. The new metric is a
single unified score, so its weights object is necessarily the simpler 2-way shape
(`{state, parameter}`) — a *structural* consequence of the redesign, not an arbitrary choice. The
actual numeric split (`COVERAGE_WEIGHTS_V2 = {state: 0.5, parameter: 0.5}`, mirroring the old
default's overall split) is a **provisional default only**, exactly the kind of decision this
task reserves for an explicit advisor/user discussion — it is not adopted as a final production
value and does not touch `COVERAGE_WEIGHTS`.

## 4. Implementation — exact files and functions changed

- `library/provengo/meta-spec/ensemble-code.js` (the only file touched — no instrumentation
  changes needed in `lib_stories.js`/`interfaces.library.js`/`dal.js`/`sut.py`, since both fields
  the new metric reads are already present on every REST event): adds `OUTCOME_ACTIONS`,
  `OUTCOME_CLASSES`, `OUTCOME_UNIVERSE_SIZE`, `classifyRequestOutcome`,
  `requestOutcomeCoverageDetails`, `requestOutcomeCoverageFunction`, `COVERAGE_WEIGHTS_V2`,
  `validateCoverageWeightsV2`, `coverageBreakdownV2`, `combinedCoverageFunctionV2`. Nothing
  pre-existing in this file was modified or removed.
- `library/provengo/meta-spec/tests/request-outcome-coverage.test.js` (new) — 39 tests.
- `library/provengo/meta-spec/tests/compare_param_coverage.js` (new, research tool) — exhaustive
  old-vs-new real-data comparison script.

## 5. Validation

- `node request-outcome-coverage.test.js`: **39/39 pass** (classification correctness,
  missing/malformed-entry handling, empty/one/multi-trace ensembles, duplicate-unit
  non-double-counting, full-universe saturation at exactly 100 (not an overshoot), monotonicity,
  determinism, noise-independence, weight validation/hard-failure, old-metric non-interference).
- `node ensemble-code.test.js` (pre-existing suite): **19/19 pass, unmodified** — confirms zero
  regression to State Coverage or the old Parameter Coverage.
- **Real Provengo evaluation**: started the live reference SUT (port 23242), generated 10 fresh
  traces via the real `provengo sample` CLI (`products/paramcov_sample10.json`). Ran the real
  `provengo ensemble -a brute-force --ranking-function=requestOutcomeCoverageFunction` CLI end to
  end — **caught and fixed one real bug this surfaced that the Node test harness had NOT caught**:
  `Array.isArray(codes)` throws `"Cannot find default value for object"` under the real Rhino
  engine when reading `expectedResponseCodes` from a persisted samples file, even though the
  identical check passes in the Node `vm` sandbox used by the unit tests. Fixed with a duck-typed
  array-like check (`typeof codes === "object" && typeof codes.length === "number"`, iterating by
  index instead of `.indexOf`) — the same class of Rhino-wrapped-value quirk
  `extractLoanOrHoldCreateParams`'s own pre-existing comment already documents for userId/bookId.
  Re-ran after the fix: CLI completed successfully (exit 0).

## 6. Comparison — old vs new, on identical real trace data (10 fresh traces, exhaustive C(10,5)=252 enumeration)

| | OLD `parameterCoverageFunction` | NEW `requestOutcomeCoverageFunction` |
|---|---|---|
| Whole-10-trace-pool score | 21.875 | 70.833 |
| Distinct units hit (whole pool) | 7/32 (4 loan pairs, 3 hold pairs) | 17/24 |
| Max score across all 252 ensembles | 21.875 | 70.833 |
| Top-tied-tier size | 13/252 (5.2%) | 71/252 (**28.2%**) |
| Distinct score values across all 252 ensembles | 6 | 4 |
| Pearson correlation between the two scores (same 252 ensembles) | — | **−0.27** (weak negative) |
| Best-old-pick's NEW score vs NEW's true max | 62.500 vs 70.833 | — |
| Best-new-pick's OLD score vs OLD's true max | — | 15.625 vs 21.875 |
| Same ensemble picked by both metrics? | **No** | |

**Per-trace unit coverage** (new metric, computed on each of the 10 individual traces alone):
every trace already hits 10-15 of the 24 units by itself. Across the whole 10-trace pool, 4 of
the 8 actions' `REJECTED_BY_RULE` cell (`deleteBook`, `deleteUser`, `deleteLoan`, `deleteHold`)
was **never hit by any trace** — only `createLoan`/`createHold`'s business-rejection cells were
reached (8-9 of 10 traces each).

**Investigated why the new metric's top tier is larger (less discriminating at the max) than the
old one, per Phase 6's explicit requirement rather than hiding it**: the per-trace data above
shows each individual trace, at the current `max-length 80` generation budget, already contains
high request-shape diversity (the model fuzzes variant selection on every action call, many times
per trace) — so almost *any* 5-trace sub-ensemble already reaches a similar ceiling on this axis.
This is a property of the generator's current fuzzing density, not a flaw in the 24-unit universe
or classification logic (confirmed working correctly and richly observable on real generated
data: 17/24 at the whole-pool level, 10-15/24 per individual trace). A larger pool and/or longer
individual traces would plausibly sharpen this metric's discrimination (more genuinely-marginal
traces competing for the remaining rare `REJECTED_BY_RULE` cells) — **this was not empirically
confirmed**, because generating a larger pool (attempted at n=30) produced a ~1GB sample file
that exceeded Node's string-length limit (`ERR_STRING_TOO_LONG`, ~536MB cap) when read via
`JSON.parse` for the local exhaustive-enumeration script — a genuine, disclosed resource
constraint of the same kind this project's own history already documents for the Java CLI's
heap limits at large pool sizes, now also observed independently in plain Node. Reported as an
open question, not papered over.

**A separate, important finding about the `provengo ensemble` CLI itself** (not a flaw in this
design): running the real CLI's own brute-force search with `--ranking-function=` set to either
the OLD or the NEW custom function, on the identical 10-trace pool, produced the **exact same
5 selected traces** in both cases (confirmed by fingerprinting each output file's trace
serializations) — and when the written output files were re-scored independently (the
already-established workaround this file's own pre-existing comment documents for the OLD
function's "rank 0.000" CLI-progress-log quirk), neither selected ensemble came anywhere close
to either metric's true exhaustively-computed maximum (66.667/15.625 actual vs 70.833/21.875
true max). This extends the already-documented CLI quirk: for a *custom*, non-default ranking
function name, Provengo's own closed-source optimizer's actual *selection*, not just its printed
progress-log number, appears unreliable — both old and new custom functions converged to an
identical, clearly-suboptimal pick. This is Provengo's own tool limitation, not something this
design change caused or can fix; the reliable workaround (used throughout this investigation and
the project's own prior history) is independent local re-scoring of the written output, or exact
local enumeration for small pools.

## 7. Research interpretation

**What is established**: the new metric is correctly implemented, richly observable on real
generated traces, measures a genuinely distinct axis from both State Coverage and the old
Parameter Coverage (confirmed via negative correlation and non-identical ensemble selection), and
directly targets the old metric's demonstrated core weakness (achieving full coverage while never
exercising a business-rule or malformed-request rejection branch).

**What remains uncertain**: whether the new metric's discrimination (top-tier size, distinct
score values) improves at a larger pool size or longer trace length — the natural next
experiment, blocked this session by a disclosed resource constraint, not by a design flaw.
Whether `REJECTED_BY_RULE` for delete-side actions is reachable at all within the current
generator's typical story structure (not observed in this 10-trace sample) is also open — a
reachability question about the *generator's* current behavior, not about whether the SUT
*has* such a branch (it does, confirmed by code).

**Why the design is defensible without relying on unproven bug-detection claims**: every
component is justified in terms of real, cited SUT control-flow branches (`sut.py`'s
check-ordering), not a claim that this metric finds more bugs — exactly mirroring this whole
project's established epistemic discipline (Phases 14-24) of justifying State Coverage features
by business-rule structure rather than by retrofitted mutation-detection results.

## 8. Git status

- Branch: `parameter-coverage-redesign` (local only).
- Commits: `8a1ee05` ("feat: add redesigned Parameter Coverage (request outcome-class
  coverage)") on top of `master`'s current tip (`3f99f3e`, which already includes the merged
  State Coverage work from PR #4, `cf9d8e4`).
- **Nothing pushed to any remote. Nothing merged into `master` or any other branch.**
  `master`'s own 8 State Coverage features, `lib_stories.js`'s newest commit (the advisor's
  `verifyActiveLoanAfterRelationshipRemoval` addition, confirmed additive and unrelated before
  branching), and all historical research artifacts remain exactly as they were.

## 9. Next steps before production integration

1. Discuss and explicitly decide the `COVERAGE_WEIGHTS_V2` state/parameter split with the
   advisor (currently a flagged, provisional 50/50 default, not adopted).
2. Decide whether to keep the coarse 3-class design as the shipped default, or invest in the
   deferred finer-grained per-invalid-reason variant (§2 row 4) — only justified if the coarse
   version's discrimination genuinely proves too weak at realistic pool sizes.
3. Re-run the pool-size/trace-length sensitivity analysis with a memory-safe approach (streaming
   JSON parsing, or scoring directly against the live SUT during generation rather than a
   persisted file) to resolve the open question in §7.
4. Report the `provengo ensemble` CLI's custom-ranking-function selection-reliability issue (§6)
   as a tooling caveat for any future production use of either the old or the new Parameter
   Coverage metric via that CLI path.
5. If adopted, decide whether `combinedCoverageFunctionV2` replaces `combinedCoverageFunction` in
   production, or both remain available side by side (current state: both independently runnable).
