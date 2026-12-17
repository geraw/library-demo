# Proposed Experimental Plan — Phase 7 → Phase 8 (not executed this phase)

This phase ran **no code, no traces, no replays** — everything below is a proposal for review and approval,
per the brief's explicit scope restriction.

## Step 0 — Reachability triage (before writing any feature code)

Several top candidates have an open reachability question that is cheap to answer and should be answered
**before** investing implementation effort:
- `SAME_PAIR_MULTIPLE_ACTIVE_HOLDS` (#2): does the story layer's `createHold` b-thread, tied to the
  always-true `UserBook.CanCreateHold` query, actually re-fire for the same pair while an earlier hold on
  that pair is still open? This is a question about COBP/`ctx.bthread` re-entry semantics for an
  unconditional predicate, answerable by inspecting a handful of existing raw traces (already on disk from
  prior phases) for any pair with 2+ simultaneously-open holds, without generating anything new.
- `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` (#14): what fraction of existing development pools ever reach
  4 simultaneous loans? Also answerable from already-persisted traces (Phase 2-6 development pools), no new
  generation needed.
- `USER_WITH_THREE_OR_MORE_SEQUENTIAL_LOANS` (#10): same kind of check, 3+ loan/return cycles by one user
  in existing traces.

This step is pure analysis of already-existing data and should be done first, cheaply, and would directly
inform which of the top 7 (and the secondary tier) are worth implementing at all.

## Step 1 — Implement as a standalone research-layer evaluator (not touching the production model)

Follow the existing, already-validated pattern in `seven_feature_evaluator.js`: a fresh, independent
implementation that replays each trace's REST events with the `expectsSuccess` gate (the fix for the
"counted rejections as successes" bug documented in that file), rather than reusing or modifying
`lib_stories.js`'s `ctx.bthread` markers or `ensemble-code.js`. This keeps the production model and ranking
code completely untouched, consistent with every prior phase's integrity requirement.

## Step 2 — Development-pool scoring pass (math/selection only, like Phase 6's 128-subset analysis)

Score the already-existing development pools (the same 11+ pools used across Phases 2-6) under each
candidate individually and the top-7 jointly, before running any new SUT replay. This reuses already-
generated traces and costs no new disk/compute, and would immediately surface candidates with near-zero
reachability (consistent with Step 0) before they reach the replay stage.

## Step 3 — Real fault-detection replay for the candidates that clear Steps 0-2

For each surviving candidate (individually, and the natural pairs identified in
`TOP_CANDIDATES_FOR_IMPLEMENTATION.md`: #3/#4 together, #6/#7 together, #7(`USER_RELOANS_SAME_BOOK...`)
against its existing different-book sibling), run the same real-replay comparison protocol Phase 6 used:
frozen configuration, the current 2-feature baseline as the control, paired pools as the unit, full
six-status outcome vocabulary, development pools first.

## Step 4 — Independent validation, only for whatever challenger emerges

Exactly Phase 6's pattern: freeze before generating fresh pools, generate genuinely new independent pools,
pre-register a non-inferiority margin, do not alter the challenger after seeing independent results.

## Explicit non-recommendations for this plan

- Do **not** implement #12, #15, #16, #17, #18 as a first move — implement them only if a specific reason
  emerges to revisit (e.g., if the top-7 experiments reveal something that makes a previously-dismissed
  special case newly interesting).
- Do **not** skip Step 0 to save time — several of the highest-priority-scored candidates are exactly the
  ones with the most reachability uncertainty, and an unreachable feature cannot be evaluated by replay no
  matter how well-motivated its business logic is.
