# Semantic and Reachability Analysis (Section 4)

For each of the 12 features: business-logic meaning, required entities/relationships/ordering,
state-vs-transition character, model reachability, and logical-redundancy relationships to other
features — grounded in `dal.js`/`lib_stories.js`/`interfaces.library.js` source (read-only), per
Phase 7's original source citations (re-verified, not re-derived from scratch) plus this campaign's
own Section 5/6/7 empirical findings where they bear on redundancy.

| # | Feature | Entities | Character | Model-reachable | Logically implied by another feature? |
|---|---|---|---|---|---|
| 1 | `LOAN_BLOCKED` | 1 user or book (derived relation over ALL existing pairs) | state (reactive, recomputed on every new entity) | Yes — common | No |
| 2 | `BOOK_LOANED_WITH_ACTIVE_HOLD` | 1 book, 2 users (loaner, holder) or 1 (same user) | state | Yes — common | No (distinct from #3: same-user vs. any-user) |
| 3 | `LOAN_AND_HOLD_SAME_PAIR` | 1 user, 1 book | state | Yes — common | No (distinct from #2: requires same user) |
| 4 | `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 1 book, ≥2 users | state | Yes — common | No |
| 5 | `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 1 user, ≥2 books | state | Yes — common | No |
| 6 | `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | 2 users, 2 books (cyclic) | state | Yes but rare — requires 2 loans + 2 cross-holds to co-occur | **Empirically, not logically, subsumed**: Phase 6 found it adds zero fault-detection value over {4,5}, but no source-level proof that it is logically *implied* by any single existing feature — its zero-value finding is an empirical correlation result (Phase 5/6 real replay), not a logical-redundancy proof. Keep this distinction (per Section 4's own "distinguish logical redundancy from empirical correlation" instruction). |
| 7 | `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | 1 user, ≥2 books, sequential | **transition** (requires a return then a new loan — the only original-7 feature that is inherently sequential, not a pure state marker) | Yes — common (no rule limits re-loaning, dal.js confirms) | No |
| 8 | `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 1 book or user | state (observed at a rejected-delete event) | Yes — common (dal.js's `||`-disjunction for delete-eligibility makes "both block" a frequent sub-case of "either blocks") | No — targets a *rejection cause*, not co-occurrence for its own sake; distinct axis from #2/#3 |
| 9 | `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 1 user, ≥2 books | state | Yes — common | No — structural dual of #4 (book-side fan-in vs. user-side fan-out), not implied by it |
| 10 | `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 2 users, 1 book | **transition** (ordering-sensitive: hold created strictly after the loan) | Yes — common | Temporal refinement of #2 (one of its two possible orderings); #2 does not imply this, this implies #2 |
| 11 | `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 2 users, 1 book | **transition** (reverse ordering of #10) | Yes — common (this campaign's own `exhaustive_subset_sweep.js` found it fires 0/12 LOO-sensitivity on these 12 pools, see `STATE_REDUNDANCY_ANALYSIS.md`) | Same relationship to #2 as #10, opposite ordering; #10 and #11 are logically disjoint (cannot both describe the same loan/hold pair) but both imply #2 |
| 12 | `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT` | 1 book or user | **transition** (3-step sequence: both-blocked rejection → one-blocker rejection → success) | Yes — explicitly, per `lib_stories.js:74-86`'s own `recheckAfterEveryRelationChange` and its doc-comment singling out this exact scenario | No — the only feature in the set that is a 3-event sequence rather than a 1- or 2-event state/transition; implies #8 occurred at least once in its history (the first rejection) but is strictly stronger |

## Key semantic distinction this campaign surfaces explicitly

Features 1-5, 6, 8, 9 are **state markers** (true the instant a qualifying relationship exists,
regardless of how it got there). Features 7, 10, 11, 12 are **transition/sequence markers** (require
a specific *order* of events, not just a final state) — this is exactly Phase 7's own "state vs.
transition" distinction (its catalog items #6, #7, #9 made the same point) and it matters for
Section 6's complementary-architecture scoring: a transition feature's count is bounded by how many
times the specific ordering occurs in an ensemble, which tends to be smaller and sparser than a pure
state marker's count — consistent with this campaign's `STATE_FREQUENCY_AND_SATURATION.md` finding
that the transition-type features (7, 10, 11, 12) have markedly lower occurrence rates than the
state-type features.

## Logical vs. empirical redundancy — the one correction this section makes to Phase 7's own framing

Phase 7 flagged candidates #12, #15, #16, #17 (its own numbering; not all implemented) as "likely
redundant special cases" based on **source-code reasoning alone** (e.g., "no threshold concept
exists, so a 3-hold variant is a special case of the 2-hold feature"). That is genuine logical
redundancy — the special case literally cannot occur without the general case also being true. By
contrast, `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`'s "zero value" finding (Phase 6) is **empirical**:
nothing in the DAL *implies* one feature from the other; they simply never diverged in the real
replay sample tested. Section 4 explicitly asks this distinction to be drawn, and `STATE_REDUNDANCY_ANALYSIS.md`
treats these two kinds of redundancy differently in the final classification (logical redundancy is
decisive on its own; empirical null results get an UNRESOLVED-leaning classification unless the
sample is large, per this campaign's own discipline).
