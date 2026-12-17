# Stage 4.4 — Generator Capability Analysis: B6 and C1

Scope: B6 and C1 only (B4/B5 covered by a sibling fork). Read-only: no files under
`library/provengo/`, any mutant/SUT/oracle/evaluator file, or any State/ranking/historical-result
file were modified. Two new scratch analysis scripts were run against the existing 120 trace files
in `overnight_research_campaign/data/pools/pool_0..11.json` and the existing Stage 4.3 finder-scan
artifact (`stage4_3_b6_c1_finder_scan_results.json`); no new traces were generated and no SUT was
launched. The real natural-trace generator entry point (`provengo sample` against
`library/provengo`, confirmed by the parent via `generate_pools_p6.sh`) was traced into its actual
model source: `library/provengo/spec/js/interfaces.library.js` (action functions + EventSets),
`library/provengo/spec/js/lib_stories.js` (bthreads: which actions are offered, when, and how
often), `library/provengo/spec/js/dal.js` (Context entities/queries the stories branch on), and
`library/provengo/lib/utils.js` (the generic `readSutList(url, parameters, check)` helper all list
reads funnel through) — confirmed these are the only JS files under `spec/js/`
`[CODE: find library/provengo/spec -name "*.js" → exactly these 3 files]`.

## How the model actually works (architecture, both faults depend on this)

- Every action a bthread can offer is a **hand-written function call** in `interfaces.library.js`
  (e.g. `createLoan`, `verifyBookExists`) — there is no generic/combinatorial action-parameter
  sampler. The set of distinct REST-call *shapes* the model can ever produce is exactly the set of
  distinct call sites in that file. `[CODE: interfaces.library.js:1-627, entire file]`
- `lib_stories.js` wires each action to a **Context query** via `ctx.bthread(name, queryName, fn)`
  or a plain `bthread`/`forEachEvent`. `ctx.bthread` spawns one live "incarnation" per entity
  currently matching `queryName`; the incarnation's body runs **once** (not a loop) unless the body
  itself loops (e.g. `recheckAfterEveryRelationChange`, `verifyActiveLoanAfterRelationshipRemoval`).
  `[CODE: lib_stories.js:57-86, 98, 143-157, 190-221]`
- Critically, when an incarnation calls an action function, that call becomes an **enabled
  candidate event**; Provengo's actual sampler (`provengo sample`) does **not** actuate it
  immediately — it accumulates many candidates from many concurrently-live bthreads and picks among
  them (effectively near-uniformly at each sync point, per the project's own campaign reports
  referenced elsewhere in this repo; the exact EventSelectionStrategy source is in Provengo's Java
  runtime, outside this repo, so its precise selection weights are `UNKNOWN` to this analysis —
  `[HYPOTHESIS: near-uniform random choice among enabled candidates, based on observed trace
  statistics below and prior campaign reports' own framing of "eager deletion" as a sampler-weight
  phenomenon, lib_stories.js:292-296]`). **This means a single-shot check offered right at entity
  creation can still land much later in the actuated trace**, once other bthreads' events keep
  winning selection in the meantime. This is empirically confirmed below for B6's `GET /books?q=`
  check.
- There is **no cross-entity planning logic anywhere in the model**: every bthread in
  `lib_stories.js` is keyed off a single entity or a single relation-change EventSet
  (`AnyRelationChanged`, `AnyLoanChanged`). Nothing in the file ever asks "do two other entities
  jointly satisfy some condition, and if so, do X now." The two multi-entity helper functions that
  exist, `hasUserLoanPlusHoldDifferentBooks` (lib_stories.js:465-480) and the
  `markBookWithMultipleActiveHolds`/`holder_two_book_hold_shape` markers (lib_stories.js:419-480),
  only **detect** that a cross-entity shape has arisen (for ensemble-ranking coverage markers) —
  they never **cause** an action to fire conditioned on it. `[CODE: lib_stories.js:365-480]` This
  is the architectural root cause developed further below.

---

## Task 2 — C1: can the generator produce an unfiltered `GET /loans`?

**(a) An unfiltered `GET /loans` (no query parameters at all) — classification: (1) structurally
impossible at the model/vocabulary layer.**

Every call site in `interfaces.library.js` that reads `/loans` is enumerated below, with its exact
parameters:

| Function | Call | Parameters passed |
|---|---|---|
| `verifyBookAbsentFromLoans(id)` | `readSutList("/loans", {bookId: sutBookIdRef(id), description: ...}, ...)` | `bookId` only `[CODE: interfaces.library.js:330-333]` |
| `verifyUserAbsentFromLoans(id)` | `readSutList("/loans", {userId: sutUserIdRef(id), description: ...}, ...)` | `userId` only `[CODE: interfaces.library.js:400-403]` |
| `verifyLoanExists(userId,bookId)` | `readSutList("/loans", {userId:..., bookId:..., description:...}, ...)` | both `[CODE: interfaces.library.js:500-508]` |
| `verifyLoanAbsent(userId,bookId)` | `readSutList("/loans", {userId:..., bookId:..., description:...}, ...)` | both `[CODE: interfaces.library.js:510-518]` |

**There is no fifth call site.** `grep`-equivalent manual enumeration of every `readSutList("/loans"` occurrence in the file confirms exactly these four, and all four always pass at least one of
`userId`/`bookId`. The underlying helper, `readSutList(url, parameters, check)`
`[CODE: lib/utils.js:80-84]`, is itself generic and **would** accept `parameters = {}` mechanically
— so the *SUT-facing transport layer* could technically express an unfiltered call — but **no
bthread in the entire model ever constructs that call**. Since Provengo's sampler can only select
among events that some live bthread actually offers, and no bthread offers this one, the unfiltered
read is never even a candidate, regardless of sampling probability. This is a true **VOCABULARY
GAP** at the story/action layer, not a SUT-capability or probability issue.

**Trace-evidence confirmation** (new script, `stage4_4_b6_c1_gaps.py`, run against all 120 traces
in `pool_0..11.json`): **0/120 traces contain any `GET /loans` call lacking both `userId` and
`bookId` in its parameters** — 685 total `/loans` GET calls across the corpus, 433 with `userId`,
431 with `bookId`, 179 with both, **zero with neither**
`[TRACE-EVIDENCE: stage4_4_b6_c1_gaps.py output, full 120-trace scan]`. This is a direct, 100%
match to the code-level prediction — **upgrading Stage 4.3's C1 finding from HYPOTHESIS to
CODE-confirmed fact**: Stage 4.3 had written "the generator's own source code was not inspected in
this pass to confirm the root cause" `[quoting stage4_3_B6_C1.md:238-241]`; that gap is now closed.

**(b) A filtered `GET /loans` followed later by an unfiltered one — classification: (1) structurally
impossible**, for the same reason as (a): since no unfiltered call exists in the vocabulary at all,
no ordering of it relative to a filtered call can occur either.

**(c) Two or more distinct active loan pairs before a filtered read — classification: (2) supported
and in fact routinely sampled.** `createLoan` is offered by `ctx.bthread("createLoan",
"UserBook.CanCreateLoan", ...)` `[CODE: lib_stories.js:278-280]`, which fires once per
currently-loanable (user,book) pair; with `NUMBER_OF_USERS = NUMBER_OF_BOOKS = 4`
`[CODE: lib_stories.js:3-4]` there are many such pairs, and nothing serializes their creation, so
several independent loans routinely coexist. Confirmed empirically: **106/120 traces (88%) already
have ≥2 distinct loan pairs**, and **103/106 of those also have a filtered `GET /loans` after both
exist** `[TRACE-EVIDENCE: stage4_3_b6_c1_finder_scan_results.json, reused from Stage 4.3, not
recomputed]`. This part of C1's precondition is abundant, not gapped.

---

## Task 2 — B6: can the generator produce the required `GET /books?q=` pattern?

**(a) `GET /books?q={bookId}` at all — classification: (2) supported and routinely sampled.**
`verifyBookExists(id)` → `readSutList("/books", {q: sutBookIdRef(id), ...}, ...)`
`[CODE: interfaces.library.js:320-323]` and `verifyBookAbsentFromBooks(id)` → the same shape
`[CODE: interfaces.library.js:325-328]`. 423 total `GET /books?q=` calls occur across the 120-trace
corpus `[TRACE-EVIDENCE: stage4_4_b6_c1_gaps.py]`.

**(b) Using the identity (id) of a book created earlier in the *same* trace — classification: (2)
supported and routinely sampled, not merely "theoretically possible."** Both call sites above pass
`sutBookIdRef(id)`, a late-bound reference to the *specific* book's own previously-recorded SUT id
`[CODE: interfaces.library.js:92-94, 97, rtvKey/sutIdRef machinery]` — this is inherently
identity-preserving by construction; the model has no notion of a "fresh random id" for this call
at all. Confirmed empirically: **92/120 traces (77%) contain ≥1 such identity-aware `q=` call on a
book created earlier in the same trace** `[TRACE-EVIDENCE: stage4_4_b6_c1_gaps.py]`.

**(c) Positioned after the qualifying hold relationships already exist — classification: (2)
supported and routinely sampled.** Because of the asynchronous-offer/delayed-actuation behavior
described above (`verifyBookExistsAfterCreation` is offered once, at creation, but the *sampler* may
not actuate it until much later), the identity-aware `q=` read commonly lands after holds on that
book already exist: **86/120 traces (72%)** have such a call land while a hold on that exact book is
currently active `[TRACE-EVIDENCE: stage4_4_b6_c1_gaps.py]`. This is a direct, previously-unverified
confirmation that B6's precondition (c) is **not** a gap by itself.

**(d) Positioned after the *final relevant hold-release* — classification: (3) supported only
through specific, uncoordinated generator/model branches (timing is possible but un-targeted).**
**37/120 traces (31%)** have an identity-aware `q=` call on a book land strictly after a hold on
that same book was created and then released `[TRACE-EVIDENCE: stage4_4_b6_c1_gaps.py]`. So the
*raw timing ingredient* B6 needs is not rare in isolation. **Yet Stage 4.3's finder found 0/120 true
B6 candidates, including in the two richest-relationship traces in the whole corpus**
`[TRACE-EVIDENCE: stage4_3_B6_C1.md:118-122, pool_7/slot_6 and pool_9/slot_7, reused unchanged]`.
The reconciliation: B6 does not need *one* late `q=` read — it needs **two** `q=`-on-`b1` reads in a
precise bracket (one *before* `b1`'s deletion, establishing the stale snapshot lease; one *after*
the second hold's release, to observe the resurrection) *and* a 3-user/2-book cross-loan/cross-hold
structure *and* a specific delete ordering (loan-return → hold-partial-drain → book-delete →
second-loan-return → hold-final-drain) `[ORACLE: fault_oracles.py:349-365, reused from Stage
4.3 Task 2]`. Each individual ingredient is common (27-77%), but the model has **no mechanism that
conditions any one ingredient's timing on the others being simultaneously true** — see the
architecture note above. The joint probability of all of them aligning, under effectively
independent per-entity offers, compounds down to ~0 over 120 samples. This reclassifies the
bottleneck more precisely than Stage 4.3 could: it is not that the read's shape+timing "never
naturally occurs" in any one dimension (Stage 4.3's phrasing), but that **no one dimension's
occurrence is coordinated with the others' occurrence** — a compounding **DEPENDENCY GAP**, not a
vocabulary gap and not strictly a fixed-branch-timing gap either.

---

## Task 4D — CAN vs. HOW LIKELY

| Behavior | CAN | Code evidence | Preconditions | Empirical frequency (120) | Estimated probability/trace | Confidence | Explanation |
|---|---|---|---|---|---|---|---|
| **1. `GET /loans` with no filter** | **No** | `interfaces.library.js`: all 4 `/loans`-reading call sites (`verifyBookAbsentFromLoans:330-333`, `verifyUserAbsentFromLoans:400-403`, `verifyLoanExists:500-508`, `verifyLoanAbsent:510-518`) always pass ≥1 of `userId`/`bookId`; `lib/utils.js:80-84`'s `readSutList` is generic but is never invoked with empty parameters anywhere in the model | N/A — not a preconditions issue, the action is absent from the model's vocabulary entirely | **0/120** (0 unfiltered calls out of 685 total `/loans` GETs) | **0, exactly** — this is not an estimate from sparse sampling; it follows deductively from the complete enumeration of call sites, which is exhaustive (only 3 JS files exist under `spec/js/`, confirmed by directory listing) | **High** | True vocabulary gap: the sampler cannot select an event no bthread ever offers, independent of any sampling-probability question |
| **2. `GET /books?q=<id>` where id was touched earlier in the same trace** | **Yes** | `interfaces.library.js:320-328` (`verifyBookExists`/`verifyBookAbsentFromBooks`), both built on `sutBookIdRef`, an inherently identity-preserving late-bound reference (`:92-97`) | A book must have been created earlier in the trace (always true when this read fires, since both triggering bthreads — `ctx.bthread("verifyBookExistsAfterCreation","Book.All",...)` at `lib_stories.js:143-145` and `forEachEvent("verifyBookAbsentFromBooksAfterDeletion", AnyBookDeleted, ...)` at `:159-161` — are themselves triggered by that same book's creation or deletion) | **92/120 (77%)** | **Cannot be calculated as a single mechanism-derived number**: the action is offered deterministically (once per book creation, once per book deletion — i.e. up to `2 × NUMBER_OF_BOOKS` = 8 offers/trace in the "natural" model config), but *whether and when* each offer is actuated depends on the sampler's competing-candidate selection at every sync point, which is outside this repo's JS source (Java runtime, `UNKNOWN` weighting). The 92/120 empirical frequency is the only defensible number; it should not be presented as "the generator's true per-trace probability" | **Medium** (High for vocabulary/offer-existence; Medium for the frequency-vs-probability distinction, since the sampler's real selection weights are unverified) | Supported-and-commonly-sampled at the vocabulary level; what's *not* supported is coordinating its exact position relative to other entities' state (see Task 2(d) and Task 4E) |

---

## Task 4E — Root Cause Classification

**1. Unfiltered `GET /loans` → Primary: VOCABULARY GAP.** No secondary cause applies — the gap is
total and unconditional: `readSutList` is generic enough to carry it (`lib/utils.js:80-84`), but
every one of the exactly-four call sites in `interfaces.library.js` that could invoke it always
attaches a filter `[CODE: interfaces.library.js:330-333, 400-403, 500-508, 510-518]`. Trace evidence
(0/685 unfiltered among all `/loans` reads, 0/120 traces) is 100% consistent with a vocabulary-level
absence and rules out a merely-low-probability (DISTRIBUTION GAP) explanation, since a true
distribution gap would still show rare nonzero occurrences over 685 independent read events —
`[HYPOTHESIS: this zero-over-685 pattern is the strongest form of evidence available short of
reading the Provengo Java sampler itself, which is outside this repo and therefore UNKNOWN; the
inference from "zero call sites in the only 3 model files" to "zero capability" is direct code
reading, not a statistical inference, so it is not weakened by the sampler being a black box]`.

**2. `GET /books?q=<id>` identity-aware, correctly timed (full B6 pattern) → Primary: DEPENDENCY
GAP; secondary: DISTRIBUTION GAP.** Primary, because the individual read action, its identity-aware
parameterization, and even late-timing placement are all independently common (77%, 72%, 31%
respectively, per Task 2 above) — the bottleneck is specifically the *model's inability to
condition one bthread's action timing on another, unrelated bthread's relationship state*
(`lib_stories.js` has zero cross-entity trigger logic beyond passive coverage markers,
`:365-480`). Secondary DISTRIBUTION GAP, because even granting perfect coordination were somehow
sampled by chance, the *compound* event (3 users, 2 books, specific hold/loan cross-structure, 2
correctly-bracketed `q=` reads, a 5-step delete ordering) is a low-probability conjunction of
several independently-moderate-probability ingredients, which 120 samples is far too small a
population to be expected to hit by chance alone — consistent with Stage 4.3's 0/120 finding even
in the two structurally-richest traces in the corpus.

---

## Summary of verified vs. hypothesis

- **Verified by direct code reading** `[CODE]`: C1's unfiltered-`/loans` vocabulary gap is now
  proven exhaustively (all three model files read in full; all `/loans`-GET call sites enumerated).
  B6's `q=` action is proven identity-preserving and commonly-offered by construction.
- **Verified by new, reproducible static trace scan** `[TRACE-EVIDENCE]`: 0/120 unfiltered
  `/loans` calls (685/685 filtered); 92/120 traces with identity-aware `q=`; 86/120 with that `q=`
  landing while a hold is active; 37/120 with it landing after a hold release.
- **Remaining HYPOTHESIS, explicitly flagged, not further reducible from this repo's source**: the
  exact per-step selection probability the real Provengo Java `EventSelectionStrategy` assigns to
  each enabled candidate at a sync point is `UNKNOWN` — only empirical frequency over 120 samples is
  defensible, per the task's own statistical constraint.
