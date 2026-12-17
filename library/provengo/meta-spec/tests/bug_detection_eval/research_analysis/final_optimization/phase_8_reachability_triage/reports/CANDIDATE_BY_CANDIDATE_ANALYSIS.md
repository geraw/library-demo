# Candidate-by-Candidate Reachability Analysis — Phase 8

For each of Phase 7's 7 prioritized candidates (9 predicates counting named siblings), the brief's
7 required points. Predicate code: `scripts/reachability_scan.py`, function `evaluate_trace`.
Search corpus: 162 pool files / 955 traces, as detailed in `REACHABILITY_RESULTS.md`.

---

## 1. `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`

1. **Predicate** (from `dal.js:218-219/238-239`): a `DELETE /books/{id}` or `DELETE /users/{id}`
   REST event whose own `expectedResponseCodes` declare rejection (not 2xx), issued at a moment
   when, for that exact book/user id, both an active loan **and** an active hold exist
   simultaneously (`hasLoanForBook(id) && hasHoldForBook(id)`, or the user-side equivalent).
2. **Search**: all 955 traces, all 162 pools.
3. **Observable?** Yes.
4. **Counts**: 614 trace occurrences, 161 of 162 distinct pools (only 1 pool never reaches it).
5. **Example trace/pool IDs**: `phase_4_final_validation/pools_p4/pool_0.json` traces 1–3 (full list
   of 5 examples in `data/scan_full.json`, key `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`).
6. **Valid vs. invalid**: the predicate only counts a delete attempt whose *model-declared intent*
   was rejection (`expectedResponseCodes` not entirely 2xx) — the same `expectsSuccess` gate the
   existing, unmodified `seven_feature_evaluator.js` uses for the original 7 features, carried over
   deliberately so this script cannot repeat the exact "counted a rejected request as a real state
   hit" bug that evaluator's own header comment documents being fixed for the 2 existing new
   features. Manually re-traced one STRICT example end-to-end (`pool_8.json` trace 6, user 2) by
   hand against the raw REST event sequence; the script's hit matches the manual replay exactly
   (see `TRACE_EVIDENCE.md`).
7. **Sufficiency**: abundant, clearly sufficient. No further generation needed for this candidate.

## 2. `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED`

1. **Predicate** (`lib_stories.js:74-86`'s own `recheckAfterEveryRelationChange` logic): two
   variants are reported, since the catalog's prose admits an open design question (Phase 7's own
   `TOP_CANDIDATES_FOR_IMPLEMENTATION.md` #2 flags "one marker for the full sequence, or 3
   sub-markers" as undecided):
   - **LOOSE**: a delete is rejected while both loan+hold block an entity; later, a delete on the
     *same* entity succeeds at a moment when neither blocker remains.
   - **STRICT**: LOOSE's condition, **plus** an explicit intervening rejected delete attempt on the
     same entity made while exactly one blocker (not both, not neither) remained — i.e. the full
     3-step reject→reject-again→succeed sequence the catalog entry describes, not just the
     endpoints.
2. **Search**: all 955 traces, all 162 pools.
3. **Observable?** Yes, both variants.
4. **Counts**: LOOSE 108 occurrences / 86 pools; STRICT 108's proper subset at 61 occurrences / 59
   pools (every STRICT hit is also a LOOSE hit, confirmed: `b_only=0` in the pairwise check in
   `data/per_trace_matrix.json`).
5. **Example IDs**: STRICT — `pool_8.json` trace 6 (user 2), `pool_9.json` trace 4 (book 1),
   `pools_p6/pool_11.json` trace 1 (book 3).
6. **Valid vs. invalid**: manually hand-traced `pool_8.json` trace 6 against the raw event log —
   confirmed a genuine reject(both)→[loan removed, re-created]→reject(both again)→[hold
   removed]→reject(one remaining, the recreated loan)→[loan removed]→**succeed** sequence. This is
   a real 3-step pattern, not an artifact of double-counting; the recreate-in-the-middle shows the
   scenario is more intricate in practice than the catalog's idealized description, which is itself
   useful information for implementation.
7. **Sufficiency**: sufficient for STRICT (61 real occurrences across 59 pools is a solid base); the
   LOOSE/STRICT gap (108 vs. 61) is itself the open design question Phase 7 flagged — not resolved
   here, explicitly left for the implementation phase to decide using this data.

## 3. `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`

1. **Predicate** (`dal.js:242-244`, no per-user hold restriction): one `userId` has ≥2 currently
   active holds on ≥2 distinct `bookId`s simultaneously.
2. **Search**: all 955 traces, all 162 pools.
3. **Observable?** Yes.
4. **Counts**: 412 occurrences, 156 of 162 pools.
5. **Example IDs**: `pool_0.json` traces 2, 3, 9 (user 3 holding books {2,4}; user 1 holding books
   {2,4}; etc).
6. **Valid vs. invalid**: only counts holds whose own `expectedResponseCodes` declare success,
   identical gating to #1.
7. **Sufficiency**: abundant.

## 4. `HOLD_CREATED_WHILE_BOOK_ON_LOAN` and its sibling `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`

1. **Predicates** (`interfaces.library.js:546-588`, `dal.js:158-170` — hold creation never inspects
   loan state): (a) a successful hold on book X created while X already has an active loan by a
   *different* user than the holder (catalog's explicit different-user scoping, to avoid overlap
   with `LOAN_AND_HOLD_SAME_PAIR`); (b) the mirror — a successful hold created while X is free,
   resolved the first time a *different* user successfully loans X afterward.
2. **Search**: all 955 traces, all 162 pools.
3. **Observable?** Yes, both orderings.
4. **Counts**: (a) 212 occurrences / 68 pools; (b) 293 occurrences / 137 pools.
5. **Example IDs**: (a) `pool_0.json` traces 1, 3, 5 (holder/book/prior-loaner triples recorded);
   (b) same pool, traces 1, 5, 7.
6. **Valid vs. invalid**: (b) deliberately counts only the *first* subsequent loan after each
   distinct hold instance (tracked per hold, not per book) to avoid inflating the count by
   re-triggering on every later loan of the same book.
7. **Sufficiency**: abundant for both. Pairwise check (`data/per_trace_matrix.json`): both=110,
   (a)-only=102, (b)-only=183, neither=560 out of 955 — the two orderings are **not**
   near-duplicates of each other at the trace level (most traces that hit one don't hit the other),
   which is itself evidence against the "may prove behaviorally identical" redundancy concern Phase
   7 flagged, at least at the observable-scenario level (whether the *SUT* treats them identically
   remains an open, real-replay question, not settled by this phase).

## 5. `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN`

1. **Predicate** (`lib_stories.js:3-4`, `dal.js:246-248`): all 4 books simultaneously on loan (to 4
   distinct users, by R1/R2's mutual exclusivity).
2. **Search**: all 955 traces, all 162 pools — the full available corpus.
3. **Observable?** **No** — not in any scanned trace.
4. **Counts**: 0 / 955.
5. **Example IDs**: none.
6. **Valid vs. invalid**: n/a (no occurrences to classify).
7. **Sufficiency**: search coverage is substantial (955 traces, 11 independent campaigns spanning
   roughly the entire project history, different ranking functions, different pool sizes) — this is
   not a thin sample. See `REACHABILITY_RESULTS.md` for why this is classified
   `REQUIRES_TARGETED_GENERATION` rather than `POSSIBLY_UNREACHABLE`: the model's own code comment
   (`lib_stories.js:292-297`) names "eager to delete" sampler weighting as a known, already-
   identified cause, not a logical barrier (R1/R2 permit the state). **For comparison**, the
   next-most-restrictive local analogue, 2-of-4 simultaneous distinct loans, was not separately
   instrumented in this pass but the saturation predicate's own near-miss states were not tracked
   either — a natural, cheap follow-up (count max concurrent distinct loans per trace) is proposed
   in `PROPOSED_EXPERIMENTAL_PLAN.md`-equivalent discussion in `IMPLEMENTATION_PRIORITY.md` rather
   than invented here without evidence.

## 6. `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` and sibling `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR`

1. **Predicates** (`dal.js:19-21` vs `23-25`, separate entity ids for loan vs. hold): (a) pair
   (u,b) has simultaneous loan+hold (the existing `LOAN_AND_HOLD_SAME_PAIR` precondition), the hold
   is then successfully cancelled, and the loan is confirmed still present in the in-memory replay
   immediately after; (b) the mirror — the loan is returned, hold confirmed to survive.
2. **Search**: all 955 traces, all 162 pools.
3. **Observable?** Yes, both directions.
4. **Counts**: (a) 439 / 161 pools; (b) 417 / 159 pools.
5. **Example IDs**: (a) `pool_0.json` traces 1 (pairs (1,1),(3,1)), `pool_1.json` trace 2 (pair
   (2,1)); (b) `pool_0.json` traces 2, 3, 5.
6. **Valid vs. invalid**: this pair is a **verification-style** feature (per Phase 7's own flag) —
   the DAL cannot actually violate the invariant (loan and hold are structurally separate entity
   ids, `deleteHoldEntity`/`deleteLoanEntity` only ever touch their own id), so "survival" is
   guaranteed by the model and the real research question is whether a *real SUT* preserves the
   same separation — this phase can only confirm the *scenario* (simultaneous pair state → one
   relation removed) is reachable, which it clearly is; it cannot and does not claim anything about
   SUT behavior, consistent with the brief's scope.
7. **Sufficiency**: abundant for both. Pairwise (`data/per_trace_matrix.json`): both=186, (a)-only=253,
   (b)-only=231, neither=285 — again genuinely distinguishable at the trace level, not redundant
   duplicates of each other.

## 7. `USER_RELOANS_SAME_BOOK_AFTER_RETURN`

1. **Predicate** (`dal.js:132-139/141-145`, `loanId(u,x)` deterministic — the fix-complement of
   `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`'s explicit `bookId`-must-differ check,
   `seven_feature_evaluator.js:180-183`): a user returns book X, then later successfully re-loans
   that **same** book X.
2. **Search**: all 955 traces, all 162 pools.
3. **Observable?** Yes.
4. **Counts**: 339 / 155 pools.
5. **Example IDs**: `pool_1.json` trace 8 (user 4, book 2), `pool_2.json` traces 3, 4.
6. **Valid vs. invalid**: tracks return-then-reloan **per exact (user,book) pair**, requiring a
   genuine intervening successful return, not merely "any two loans of the same book by the same
   user regardless of order/overlap" (which would be impossible anyway under R1, but the
   implementation checks the actual return event, not just a later second loan).
7. **Sufficiency**: abundant.

---

**Overall sufficiency judgment**: for 8 of 9 predicates, existing data is clearly sufficient to
proceed straight to implementation without any new generation. Only
`SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` needs targeted generation (lowering deletion-event
sampler weight) before it can be evaluated at all — and that generation step is explicitly out of
this read-only phase's scope.
