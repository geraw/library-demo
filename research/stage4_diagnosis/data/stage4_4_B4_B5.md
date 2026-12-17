# Stage 4.4 — Generator Capability Analysis: B4 and B5

Scope: B4 and B5 only (B6/C1 handled by a sibling fork). Read-only. No file under
`library/provengo/` was modified; no SUT was launched; no new trace was generated.

Labels: `[CODE: file:line]`, `[ORACLE: ...]`, `[TRACE-EVIDENCE: ...]`, `[HYPOTHESIS: ...]`.
Anything not directly determinable from the inspected source is marked `UNKNOWN`.

## 0. Foundational correction to the probability framing (read this first)

The parent's brief assumed B5 needs "two independent triangulating events to occur in the
right order relative to a specific pair's lifecycle" and gave priors of "0/17" (B4) and
"0/29" (B5) for the cross-pattern-achieving population. Re-deriving directly from
`research/stage4_diagnosis/data/b4_b5_finder_scan_results.json` (itself produced, unmodified,
by the existing `stage4_3_b4_b5_finder_scan.py`) gives different, more precise numbers
[TRACE-EVIDENCE: b4_b5_finder_scan_results.json, full 120-trace scan]:

```
B4 checkpoint distribution: {0: 9, 1: 94, 2: 6, 3: 8, 4: 3}   (max ever reached: 4/9)
B5 checkpoint distribution: {0: 9, 1: 91, 2: 10, 3: 10}        (max ever reached: 3/9)
sub-status counts: B4 {no_cross:82, no_loans:9, ok:17, no_pairs:12}
                    B5 {no_cross:79, no_loans:9, ok:20, no_pairs:12}
```

Checkpoint semantics (from the finder script's own `CP_NAMES`/`CP5_NAMES`, `stage4_3_b4_b5_finder_scan.py:14-38`):

- B4: 2=cross-hold found; 3=+read1 after cross; 4=+delete1 of (u1,b1) after read1; 5=+recreate; 6=+read2; 7=+both hold deletes; 8=+nothing else; 9=+final read.
- B5: 2=cross-hold found; 3=+delete1 of (u1,b1) after cross; 4=+third-user loan on b1; 5=+that third-user's own delete; 6=+u1's loan+delete of an unrelated third book; 7=(both branches); 8=+recreate of (u1,b1); 9=+final delete+read.

**Correction**: B5 never gets past checkpoint 3 in any of the 120 traces. The limiting step
for B5 is not "two triangulating events in sequence" — it is already blocked at the single
earliest subsequent step: no trace that reaches the cross-hold pattern and then deletes
(u1,b1) is ever followed by **any** third user borrowing b1. Of the 20 "ok" (cross-hold
achieved) traces, exactly 10 reach checkpoint 3 (cross + delete1); 0 of those 10 progress
further. For B4, the deepest point reached is checkpoint 4 (3/120 traces): cross-hold, read1,
and delete1 all occur, but none of those 3 traces is ever followed by a recreate of the exact
same pair. So for B4 too, the single bottleneck step is "does *any* subsequent event re-pick
this exact freed pair" — not a complex multi-step dependency.

This matters because it reframes the whole investigation: the question is not "can the
generator sequence a complex multi-step business scenario" (a sequencing/planning question)
but "does the generator's event-selection mechanism ever re-select a just-freed resource
identity when many other equally-valid offers compete for the same sync point" (a pure
distributional question). Section 3 below establishes, from the model source, that there is
no code-level obstacle to this — the generic `createLoan` mechanism handles a freed pair
exactly like any other eligible pair.

## 1. The real generator, end to end

Entry point confirmed by the parent: `phase_6_final_state_validation/scripts/generate_pools_p6.sh`
calls the real Provengo CLI (`provengo.bat --batch-mode sample --overwrite --size 10
--max-length 80 -o <out> .`) against the model project at `library/provengo`. That project's
model source is exactly three files:

- `library/provengo/spec/js/interfaces.library.js` (627 lines) — REST actions, EventSets, RTV id mapping.
- `library/provengo/spec/js/dal.js` (254 lines) — in-memory Context entities, effects, queries.
- `library/provengo/spec/js/lib_stories.js` (510 lines) — the b-threads that drive behavior (creation, deletion, verification, state-feature markers).

There is no other generator code. No custom Python/JS fuzzer, no planning layer, no
goal-directed search sits between this model and the CLI's sampler.

**Universe size is fixed and tiny**: `NUMBER_OF_USERS = 4; NUMBER_OF_BOOKS = 4`
[CODE: lib_stories.js:3-4]. Every "natural" trace creates users 1-4 and books 1-4
unconditionally, in two unconditional top-level b-threads:
```
bthread("createUsers", function () { for (let id = 1; id <= NUMBER_OF_USERS; id++) createUser(id, userName(id)); });
bthread("createBooks", function () { for (let id = 1; id <= NUMBER_OF_BOOKS; id++) createBook(id, bookTitle(id)); });
```
[CODE: lib_stories.js:259-269]. (Note: this is why `population_stats.json`'s observed user
ids 1-7 / book ids 1-6 across the *whole 120-trace corpus* must come from the hand-built
seeded_B2/seeded_B3 base traces, which use a different, larger fixed universe, not from the
natural population — the natural generator can never produce a user or book id outside 1-4.
This is a minor terminology correction for population_stats.json's framing, not a B4/B5
capability finding.)

**Entity creation builds the full cross-product immediately.** Every time a book is created,
a `user-book` pairing entity is inserted for every existing user; every time a user is
created, one is inserted for every existing book:
```
function createBookEntity(data) { ...; let allusers = ctx.runQuery('User.All'); for (let u of allusers) createUserBook(u.userid, data.id); }
function createUserEntity(data) { ...; let allbooks = ctx.runQuery('Book.All'); for (let b of allbooks) createUserBook(data.id, b.bookid); }
```
[CODE: dal.js:86-98, 109-121]. With 4 users and 4 books this produces all 16 `user-book`
entities early in every trace — the full combinatorial vocabulary for loans/holds exists from
the start, not something the generator has to "discover."

**Action offering is pure precondition-gated event enablement, not planning.** Every
non-trivial action is a `ctx.bthread` keyed to a DAL query; whenever an entity matches the
query, that bthread offers the corresponding REST call as an enabled event:
```
ctx.bthread("createLoan", "UserBook.CanCreateLoan", function (userbook) { createLoan(userbook.userid, userbook.bookid); });
ctx.bthread("createHold", "UserBook.CanCreateHold", function (userbook) { createHold(holdIdFor(...), userbook.userid, userbook.bookid); });
ctx.bthread("deleteUser", "User.CanDelete", function (user) { deleteUser(user.userid); });
ctx.bthread("deleteBook", "Book.CanDelete", function (book) { deleteBook(book.bookid); });
ctx.bthread("deleteLoan", "Loan.All", function (loan) { deleteLoan(loan.userid, loan.bookid); });
ctx.bthread("deleteHold", "Hold.All", function (hold) { deleteHold(hold.holdid, hold.userid, hold.bookid); });
```
[CODE: lib_stories.js:278-313]. Queries:
```
ctx.registerQuery('UserBook.CanCreateLoan', function (e) { return e.type === 'user-book' && !hasLoanForUser(e.userid) && !hasLoanForBook(e.bookid); });
ctx.registerQuery('UserBook.CanCreateHold', function (e) { return e.type === 'user-book'; });  // unconstrained
ctx.registerQuery('Book.CanDelete', function (e) { return e.type === 'book' && !hasLoanForBook(e.bookid) && !hasHoldForBook(e.bookid); });
ctx.registerQuery('User.CanDelete', function (e) { return e.type === 'user' && !hasLoanForUser(e.userid) && !hasHoldForUser(e.userid); });
```
[CODE: dal.js:218-220, 238-251]. **Holds are unconstrained** (any user may hold any book at any
time, regardless of existing loans/holds), which is exactly why the B4/B5 cross-hold
precondition is realized relatively often (17/120, 20/120) — it requires no special
coincidence, just two ordinary unconstrained hold-creates.

When a query matches more than one entity, the engine offers one event *per matching entity*
in parallel at the same sync point; which one actually fires is decided by Provengo's BP
engine, not by this model. The model source contains no ranking, weighting, or preference
logic among multiple simultaneously-eligible entities anywhere in these three files.

**Reads/verifications are reactive, not planned, but are reliably scheduled.** Every
loan/hold creation or deletion automatically spawns a verification b-thread for it
(`ctx.bthread("verifyLoanExists", "Loan.All", ...)` [CODE: lib_stories.js:190-192],
`forEachEvent("verifyLoanAbsentAfterDeletion", AnyLoanDeleted, ...)` [CODE: lib_stories.js:227-232]).
These are themselves just more enabled events competing for selection at each sync point —
guaranteed to be *offered*, not guaranteed to be *actuated* before the trace ends.

**Identity is tracked exactly, by design, everywhere.** Ids are never drawn from a shared
counter; they are derived deterministically from the entity (`userName(id)`, `bookTitle(id)`,
`holdIdFor(userId,bookId)` [CODE: lib_stories.js:21-30]), and the interface layer remembers
each logical id's actual SUT-assigned id persistently via Provengo's runtime-variable store
(`rtvKey`, `sutIdRef`, `rememberCreatedId` [CODE: interfaces.library.js:81-128]). Every later
action that references "user 1" or "book 2" addresses the *exact same* entity the trace
created earlier — there is no random re-draw of "a" user or "a" book.

**Re-entry into a query is a first-class, already-relied-upon mechanism.** COBP ends a
`ctx.bthread`'s live copy when its entity leaves the query it was spawned from, and spawns a
*fresh* live copy when the entity (re-)satisfies the query again. The model's own comments
confirm this is deliberately exploited elsewhere: "Context ends it when that loan disappears,
including return/recreation of the same user/book pair. A new incarnation receives its own
fresh bthread." [CODE: lib_stories.js:199-204, documenting `verifyActiveLoanAfterRelationshipRemoval`,
but describing general COBP semantics that apply identically to `createLoan`]. This directly
answers whether `createLoan` can re-fire for a pair whose earlier loan was deleted: yes, by the
same generic mechanism, with no special code path for "fresh" vs. "reused" pairs.

**No sampler weighting exists in this project.** `library/provengo/config/provengo.yml`
configures only SSL validation, report/visualization formatting, ensemble size (5), and
`sample.overwrite` — no event-weighting or probability key of any kind
[CODE: provengo.yml:1-34]. A grep for `weight|bias|probability|sampler` across
`library/provengo/spec/` returns exactly one hit, a comment: "The sampler is eager to delete:
a deletion is offered as soon as an entity exists ... Lowering the weight of the deletion
events in the sampler is the remedy; the model itself does not need to change."
[CODE: lib_stories.js:292-296]. This is the model authors acknowledging a known distributional
skew (toward early deletion) and explicitly attributing the fix to sampler-side weighting that,
per the `provengo.yml` config, has **not** been applied — not to any change in the model's
vocabulary. **UNKNOWN**: the exact algorithm the closed-source Provengo CLI binary
(`provengo.bat`) uses to choose among multiple simultaneously-enabled events at a sync point
(uniform random, BP-engine-internal heuristic, or something else) is not determinable from
this repository — it is not open source here. All probability estimates below are therefore
mechanism-informed order-of-magnitude reasoning, explicitly flagged `[HYPOTHESIS]`, never a
measured or guaranteed number.

## 2. Task 3 — B4 capability classification

| Sub-behavior | Classification | Evidence |
|---|---|---|
| (a) two users and two books | **(2) Always present, unconditionally** (stronger than "supported but never sampled" — it is guaranteed every trace) | `[CODE: lib_stories.js:259-269]`, 4 users + 4 books created in every trace, no precondition |
| (b) reciprocal cross-hold (u1 holds b2, u2 holds b1, where u1 loans b1, u2 loans b2) | **(2) supported, generic unconstrained mechanism, realized reasonably often** | `[CODE: lib_stories.js:282-284 createHold ctx.bthread]`, `[CODE: dal.js:242-244 UserBook.CanCreateHold — unconstrained]`. `[TRACE-EVIDENCE: 17/120 "ok" sub-status]` |
| (c) a loan deletion | **(2) supported, generic, if anything over-sampled** (authors' own comment calls deletion "eager") | `[CODE: lib_stories.js:307-309 deleteLoan ctx.bthread]`, `[CODE: lib_stories.js:292-296 comment]` |
| (d) **re-creation of the exact same (user,book) pair after its loan was deleted** | **(2) supported but never sampled in this corpus** — NOT a vocabulary or dependency gap | `[CODE: lib_stories.js:278-280 createLoan ctx.bthread, keyed to UserBook.CanCreateLoan, re-offered for the same entity once it re-satisfies the query — same code path as any other eligible pair]`, `[CODE: lib_stories.js:199-204, general COBP re-incarnation semantics]`, `[CODE: dal.js:246-248 — the query only checks current loan-freedom of both sides, with no memory of or preference against recently-used pairs]`, `[TRACE-EVIDENCE: 0/120 ever recreate; deepest point reached is checkpoint 4 (3/120 traces) — cross+read1+delete1 present, recreate absent]` |
| (e) subsequent filtered reads | **(2) supported, automatically scheduled, frequently realized but budget-dependent** | `[CODE: lib_stories.js:190-192 verifyLoanExists, 227-232 verifyLoanAbsentAfterDeletion — both fire automatically on the triggering event]`, `[TRACE-EVIDENCE: 11/17 cross-pattern traces reach a post-cross read (checkpoint ≥3)]` |
| (f) release of both relevant holds | **(2) supported, generic, unreached in this corpus only because nothing gets far enough to need it** | `[CODE: lib_stories.js:311-313 deleteHold ctx.bthread]`, `[TRACE-EVIDENCE: 0/120 reach checkpoint 7, where it would matter]` |

**Answer to the critical (d) sub-question**: the model has *no* "re-loan preference" mechanism
and *no* bias against just-freed pairs — `UserBook.CanCreateLoan` is a pure, memoryless
current-state predicate [CODE: dal.js:246-248]. A freed pair is offered on exactly the same
footing as every other currently-eligible pair, among however many are enabled at that sync
point (up to 16 total user-book combinations, minus whichever are already entangled
elsewhere). The reason 0/120 ever recreate is sampling probability given this competition, not
any structural exclusion.

## 3. Task 3 — B5 capability classification

| Sub-behavior | Classification | Evidence |
|---|---|---|
| (a) complete B4 pattern as prerequisite | same as B4(b) above | `[TRACE-EVIDENCE: 20/120 "ok"]` |
| (b) third, distinct user borrowing the just-released book | **(2) supported, generic — the model has no notion of "third" at all; any loan-free user is an equally eligible candidate** | `[CODE: lib_stories.js:278-280, dal.js:246-248 — same createLoan mechanism as any other pairing]`. `[TRACE-EVIDENCE: 0/120 — in fact the precondition (delete of (u1,b1) after cross-hold) is reached by only 10/120, and 0 of those 10 are ever followed by this step]` |
| (c) original user borrowing+returning an unrelated third book | **(2) supported, generic — moot in this corpus**, never reached because (b) already fails first | same mechanism as above; `[TRACE-EVIDENCE: 0/120 reach checkpoint 6, where this matters]` |
| (d) recreate+delete of original pair after (b)+(c) | **(2) supported, generic — moot**, same reasoning as B4(d) | `[TRACE-EVIDENCE: 0/120 reach checkpoint 8]` |
| (e) final filtered read | **(2) supported, automatic — moot** | `[CODE: lib_stories.js:190-192/227-232]`; `[TRACE-EVIDENCE: 0/120 reach checkpoint 9]` |

**Answer to the B5 coordination question** (does the model prefer/avoid recently-freed
resources, or is selection memoryless?): memoryless. `hasLoanForUser`/`hasLoanForBook`
[CODE: dal.js:68-78] only ever check the *current* snapshot of `Loan.All`/`Hold.All`; nothing
in the DAL or story layer records *history* (who held what before, how recently a resource was
freed). There is no code that could implement a "prefer" or "avoid" policy even if someone
wanted to — the queries that gate eligibility are stateless predicates over the live entity
set, not over any trace-history feature.

**Important correction carried from Section 0**: B5 does not actually require the engine to
successfully fire "two independent triangulating events in the right order." It is already
fully blocked at the much earlier, single-event step (b) — no triangulation complexity is even
reached in this corpus. The apparent "two-step coordination problem" framing in the original
brief does not match what the checkpoint data shows.

## 4. The five general-purpose model-capability questions

(i) **Preserve entity identities across operations** — **Yes**, by design, not a gap at all.
`[CODE: lib_stories.js:21-30 deterministic id derivation]`, `[CODE: interfaces.library.js:81-128
rtvKey/sutIdRef/rememberCreatedId — persistent logical-id-to-SUT-id mapping]`. Every action
addresses a specific, previously-created entity by its logical id; there is no random
re-selection of "some" entity.

(ii) **Deliberately reuse a just-released resource** — **No** such preference exists anywhere
in the model. `[CODE: dal.js:246-248 UserBook.CanCreateLoan — stateless, memoryless predicate]`.
A freed resource is treated identically to any other currently-eligible resource. Whether the
closed-source engine's own offer-selection has any implicit recency bias is `UNKNOWN` —
nothing in the model requests or implements one.

(iii) **Coordinate operations across several users within one trace** — **Only incidentally**,
as a byproduct of the full-cross-product entity population (`[CODE: dal.js:86-98, 109-121]`)
making many users' events simultaneously enabled; there is no bthread of the form "once user A
does X, make user B do Y." `[CODE: no such construct found in lib_stories.js]` — confirmed
absent after reading the full file.

(iv) **Enforce ordering dependencies between actions** — **Yes, but only one step
ahead (reactive precondition-gating), never multi-step goal-directed planning.**
`[CODE: every ctx.bthread in lib_stories.js:278-313 is keyed to a DAL query encoding exactly
one local precondition]`. There is no search, lookahead, or multi-step sequencing construct
anywhere in the three model files — the model can express "X requires Y to be currently true"
but never "do A, then B, then C to reach state S."

(v) **Select a resource based on its current business state** — **Yes at the coarse
eligibility-filter level** (`UserBook.CanCreateLoan`, `Book.CanDelete`, `User.CanDelete`
`[CODE: dal.js:218-220, 238-251]` all gate *which* entities are offered at all), **no at the
fine-grained preferential level** — once more than one entity passes a query, every matching
entity gets an offer in parallel with no ranking or weighting among them; final selection among
simultaneously-valid candidates is left entirely to the closed-source engine (`UNKNOWN`
algorithm).

## 5. Task 4D table

| # | Behavior | CAN | Code evidence | Preconditions | Empirical frequency | Estimated probability | Confidence | Explanation |
|---|---|---|---|---|---|---|---|---|
| 3 | Re-creating a `(user,book)` loan after that exact pair's previous loan was deleted | **Yes (Conditional)** | `[CODE: lib_stories.js:278-280]` createLoan ctx.bthread keyed to `UserBook.CanCreateLoan`; `[CODE: dal.js:246-248]` stateless eligibility query; `[CODE: lib_stories.js:199-204]` general COBP re-incarnation on query re-entry | the pair's prior loan must be deleted; neither side must be claimed by a different pairing in the interim; remaining trace budget (≤80 REST events) must suffice; the engine must select this specific offer over however many others are enabled | **0/120** traces ever recreate; deepest approach is checkpoint 4 (3/120: cross+read1+delete1, no recreate) `[TRACE-EVIDENCE: b4_b5_finder_scan_results.json]` | Not independently measurable — engine's offer-selection algorithm is closed-source/`UNKNOWN`. Mechanism-based order-of-magnitude only `[HYPOTHESIS]`: at the sync point right after a delete, this is one of potentially several (≤16 total user-book combinations, minus already-entangled ones) equally-eligible createLoan offers, additionally competing against delete/hold/verify-read offers at the same point — a rough "one among several-to-a-dozen enabled events, needed within an 80-event budget" order of magnitude, not a vanishingly small or structurally zero probability | **Medium** (structural support is code-certain; the numeric probability is not measurable from this repo) | **Distribution gap**: fully expressible and correctly sequenced by existing code; purely a matter of this specific offer never winning selection within budget in this corpus |
| 4 | A third distinct user acting on a book after its previous loan was released | **Yes (Conditional)** | `[CODE: lib_stories.js:278-280, dal.js:246-248]` — identical generic mechanism; the model has no concept of "third-ness" to special-case at all | original pair's loan deleted (itself only reached in 10/120 traces); a different user currently loan-free; remaining budget | **0/120** — and the precondition state (delete after cross-hold) itself occurs in only 10/120 `[TRACE-EVIDENCE: b4_b5_finder_scan_results.json, B5 checkpoint distribution, max ever = 3/9]` | Similar reasoning to row 3: this is one of up to 3 "other user" choices for re-pairing with the freed book, competing with many other simultaneously-enabled events `[HYPOTHESIS]` | **Medium** | **Distribution gap** (primary) + **observation gap** (secondary — the terminal verifying read is a further, separately-improbable requirement layered on top) |

## 6. Task 4E root-cause classification

- **Row 3 (B4 recreate-after-delete)**: **DISTRIBUTION GAP** (primary). No secondary cause —
  not vocabulary (same code path as any loan creation), not dependency (the one real
  precondition, "prior loan deleted," is correctly enforced and is in fact satisfied in all 3
  deepest-reaching traces), not identity-parameter (ids are tracked exactly), not observation
  (the read-after-recreate step is never even reached, so it cannot be the binding constraint
  here). `[CODE: lib_stories.js:278-280, 199-204]` `[TRACE-EVIDENCE: checkpoint distribution]`.

- **Row 4 (B5 third-user-after-release)**: **DISTRIBUTION GAP** (primary) — identical
  reasoning to row 3, compounded by the fact that the precondition state itself is rarer
  (10/120 vs. the implicit "any point after a cross-hold" population). **OBSERVATION GAP**
  (secondary) — even if the triangulation occurred, a final filtered read would still need to
  be separately sampled afterward, adding one more never-free probability multiplier
  `[CODE: lib_stories.js:190-192]`. Not vocabulary, not dependency, not identity-parameter, for
  the same reasons as row 3.

## 7. Summary of what this means for the generator-capability question

Neither B4 nor B5's missing conditions are blocked by anything the model's vocabulary, entity
model, or dependency-enforcement logic lacks. Every single step required by both faults'
triggering sequences — cross-holds, deletions, re-creation of a specific freed pair, a third
user's independent loan-and-return on a freed book, filtered reads — is already expressible by
an existing, generic, unconditional b-thread, with exact identity tracking throughout. What is
genuinely absent is any mechanism — in the model or (as far as can be determined) in the
sampler's configuration — for making event selection *history-aware*: preferring, or even just
reliably eventually choosing, a specific past identity over the many other equally-valid
offers competing at the same sync point, within a fixed ≤80-event budget. This is a pure
distributional/sampling characteristic of undirected precondition-gated random sampling over a
small but combinatorially-offered universe, not a capability ceiling of the model itself.
