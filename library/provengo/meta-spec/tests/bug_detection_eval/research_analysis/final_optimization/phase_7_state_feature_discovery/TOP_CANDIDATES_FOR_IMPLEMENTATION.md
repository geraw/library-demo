# Top Candidates for Implementation — Phase 7

7 candidates selected from the 18-item catalog (within the brief's 5-8 range), combining the priority
ranking (`FEATURE_COMPLEXITY_AND_PRIORITY.md`) with the overlap analysis's "genuinely new, low redundancy
risk" tier. Candidates #15, #16, #17 (likely special cases) and #12, #18 (likely redundant with existing
features' conjunction) are explicitly excluded here, consistent with those findings — not because they
scored low on a single criterion, but because the overlap analysis specifically flagged them as probably
not carrying new information.

For each, the brief's 4 required points: why more promising than the others, what new information it could
add, what fault type it might expose, and what experiment would establish its actual value.

---

### 1. `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` (priority 22, rank 1)
- **Why more promising**: the best-evidenced boundary condition in the catalog — it targets a named,
  specific implementation risk (an AND/OR mutation in `Book.CanDelete`/`User.CanDelete`'s disjunction,
  dal.js:218-219/238-239) that is a well-known, common real-world coding mistake, not a speculative
  business scenario.
- **New information**: none of the 7 existing/candidate features distinguishes *why* a delete was rejected;
  this is the only candidate operating on rejection-cause rather than on co-occurrence for its own sake.
- **Fault type**: boolean-logic/boundary-condition faults (incorrect operator in an eligibility check) —
  these are categorically different from the state/data faults the current 7 features target, and could be
  a genuinely new fault class for this project's inventory, not just a new way to find the same faults.
- **Experiment needed**: implement as a marker (symmetric to the existing 5's `ctx.bthread` style, or in the
  research-layer evaluator first); confirm reachability on the existing 15-21 pools already on disk before
  spending new replay budget; then real-replay comparison against the current 2-feature baseline, same
  protocol as Phase 6.

### 2. `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` (priority 20, rank 2)
- **Why more promising**: the only candidate with direct authorial evidence that the model's own designers
  built specific machinery (`recheckAfterEveryRelationChange`, lib_stories.js:74-86) to keep this exact
  sequence reachable and documented why it matters — it is not a hypothesis invented for this phase, it is
  a scenario the model already goes out of its way to preserve.
- **New information**: the only candidate (besides #6/#7) that scores a *sequence of transitions* rather
  than a static state — a genuinely different scoring character from all 7 existing/candidate features.
- **Fault type**: stale/cached-eligibility faults (an eligibility check evaluated once and not re-checked
  per-relation) — a realistic implementation bug class for exactly this kind of multi-relation guard.
- **Experiment needed**: this is a 3-step sequence marker (reject, reject-again, succeed), more complex to
  implement than a simple state flag — needs a small design decision (one marker for the full sequence, or
  3 sub-markers) made and validated against real traces before scoring it, flagged explicitly as an open
  design question for the next phase.

### 3. `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` (priority 19)
- **Why more promising**: the cleanest, lowest-risk candidate — a direct structural dual of an already-
  validated, currently-retained feature (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`), so its implementation pattern
  and reachability profile are already known to work.
- **New information**: fan-out (user→many books) versus the existing feature's fan-in (book←many users) —
  a different relation-graph shape, confirmed in `ENTITY_RELATIONSHIP_ANALYSIS.md`.
- **Fault type**: a SUT that indexes/validates holds primarily by book (plausible, since the book is the
  scarce resource) might under-handle the symmetric user-side case — e.g. a missing or wrong index on
  `userId` in the holds store.
- **Experiment needed**: lowest-effort implementation in the catalog (mirror the existing feature's logic,
  swap the entity role) — good candidate for a first/pilot implementation to validate the Phase 7→8 pipeline
  itself before investing in the higher-complexity candidates.

### 4. `HOLD_CREATED_WHILE_BOOK_ON_LOAN` (priority 19) — **paired with its sibling #4 in the catalog**
- **Why more promising**: isolates a real, named business ambiguity (hold-as-waitlist vs. hold-as-reservation)
  that the model and interface layer are both silent on, which is exactly the kind of underspecified area
  most likely to diverge between model and SUT.
- **New information**: a temporal-ordering refinement of `BOOK_LOANED_WITH_ACTIVE_HOLD` that the existing
  feature cannot distinguish (it only tests simultaneous existence, never which came first).
- **Fault type**: any SUT-side special-casing of "hold on an unavailable item" (e.g. waitlist notification
  logic, position tracking) that the model does not anticipate at all.
- **Experiment needed**: implement **both** orderings (candidate #4) together as a pair, then run them
  against each other, not just against the baseline — the overlap analysis flags a real chance they turn
  out behaviorally identical, and that comparison is the actual research question, not a side note.

### 5. `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` (priority 19)
- **Why more promising**: the catalog's only global-scope candidate — a structurally different kind of
  feature from every other one examined, and precisely the kind of boundary condition the brief's section 5
  ("do not confuse rarity with importance") anticipates being under-explored.
- **New information**: full-population saturation is not implied or approximated by any local feature,
  however many are combined — genuinely orthogonal information.
- **Fault type**: capacity/resource-accounting bugs (off-by-one counters, cached aggregates, race conditions)
  that by construction can only manifest at or near full utilization.
- **Experiment needed**: reachability must be checked **first**, empirically, before any scoring effort —
  with only 4 users and 4 books and a sampler that is "eager to delete" (lib_stories.js:292-297), it is not
  yet known what fraction of generated pools ever reach this state; this is explicitly the first step in
  `PROPOSED_EXPERIMENTAL_PLAN.md` for this candidate, ahead of implementation.

### 6. `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` (priority 18) — **test jointly with sibling #7**
- **Why more promising**: targets an entity-identity/aliasing fault class grounded in a specific, confirmed
  implementation detail (loan and hold are genuinely separate entities with separate ids in the DAL,
  dal.js:19-21/23-25) that a real SUT could plausibly get wrong by conflating them under one combined key.
- **New information**: a lifecycle/survival axis — whether one relation persists correctly through the
  other's removal — not covered by any co-occurrence-only existing feature.
- **Fault type**: cross-entity aliasing bugs (deleting one relation accidentally corrupts or removes the
  other).
- **Experiment needed**: implement both #6 and #7 (the loan-delete and hold-delete directions) together,
  since the brief's own framing treats them as testing potentially different code paths in a real SUT even
  though the model treats them symmetrically — run both before concluding either adds value.

### 7. `USER_RELOANS_SAME_BOOK_AFTER_RETURN` (priority 17)
- **Why more promising**: the direct logical complement of an already-implemented, already-corrected
  feature (`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`'s explicit bookId-must-differ check,
  seven_feature_evaluator.js:180-183) — cheap to implement by construction (same code, inverted condition)
  and directly answers whether that feature's "different book" restriction is itself meaningful to real
  fault detection or an arbitrary partition.
- **New information**: completes the "re-loan after return" state space (same book vs. different book) that
  is currently only half-covered.
- **Fault type**: soft-delete / stale-reference bugs specific to the identical (user,book) key being
  reused — a narrower, more specific bug class than the different-book case, which exercises mostly loan-
  history bookkeeping instead.
- **Experiment needed**: implement alongside the existing different-book feature and directly compare their
  individual and joint fault-detection value — this pairing is cheap and directly tests whether the earlier
  bug fix's chosen partition ("different book only") was the right one to isolate, or whether the SUT
  doesn't actually distinguish the two cases at all.

## Explicitly set aside, with reasons (not merely omitted)

- **#12 `CROSSED_LOAN_HOLD_THREE_USER_CYCLE`**: Phase 6 already found its 2-cycle parent adds zero
  incremental value on real replay evidence; no source-level reason exists to expect the 3-cycle to differ,
  and it is markedly harder to reach. Not recommended for implementation without a specific reason to
  revisit.
- **#15/#16/#17**: flagged in the overlap analysis as likely special cases of already-implemented features;
  implementing them would mostly test the same underlying mechanism at a different threshold.
- **#18**: likely well-approximated by the conjunction of two already-tracked features; low expected
  marginal information.
- **#2 `SAME_PAIR_MULTIPLE_ACTIVE_HOLDS`, #8's sibling candidates (#10, #11, #13)**: genuinely interesting
  and not dismissed, but held back from this top-7 list in favor of the stronger-evidenced set above;
  `PROPOSED_EXPERIMENTAL_PLAN.md` lists them as a secondary tier worth revisiting once the top 7 are
  evaluated, especially #2, whose reachability question (can the story layer actually create 2 simultaneous
  holds on one pair at all) is a prerequisite check with its own standalone research value regardless of
  whether the feature itself proves useful.
