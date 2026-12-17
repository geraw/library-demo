# Final Feature Set Definitions (frozen before the main comparison)

Frozen immediately after Phase 4's readiness check (section 3), before any pool was scored or any
fault outcome was observed. Source of truth: `ranking_framework_v4/src/extract_pool_features.js`
and `select_ensemble.py`, both of which read these names directly from the real,
unmodified `ensemble-code.js` (`STATE_FEATURES` constant) and the real, unmodified
`real_fault_detection_sprint/src/seven_feature_evaluator.js` (`NEW_FEATURES`), rather than
hand-copying the names into this document.

## Approach A — Original (5 features)

```
LOAN_BLOCKED
BOOK_LOANED_WITH_ACTIVE_HOLD
LOAN_AND_HOLD_SAME_PAIR
BOOK_WITH_MULTIPLE_ACTIVE_HOLDS
USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS
```

This is the reference configuration — exactly `STATE_FEATURES` in `ensemble-code.js`, unchanged.

## Approach B — Validated New (2 features)

```
CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS
USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK
```

Both passed semantic/implementation validation prior to this phase (see
`STATE_FEATURE_REVALIDATION.md` for the re-check performed in this phase) and were selected using
development data and business-rule reasoning only — **not** using any independent-pool fault
outcome. Of the ten originally-discovered candidates, only these two had already passed
correctness validation; the other eight were not re-opened this phase (brief section 4.3 permits
new discovery "only if necessary" — it was not necessary, since two validated, non-redundant,
business-rule-justified features already exist).

## Approach C — Combined (7 features = A ∪ B)

```
LOAN_BLOCKED
BOOK_LOANED_WITH_ACTIVE_HOLD
LOAN_AND_HOLD_SAME_PAIR
BOOK_WITH_MULTIPLE_ACTIVE_HOLDS
USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS
CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS
USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK
```

Disjoint union, no duplication (enforced by `tests/test_select_ensemble.py::
test_approach_feature_sets_no_duplication`, which asserts `len(set(A+B)) == 7`).

## Ranking formula used for all three approaches (unchanged mathematical structure)

`mink5RankingFunction`'s formula, exactly as in `ensemble-code.js:629-632` /
`pilotMinKState`/`pilotObservationRecord` (:516-552), reimplemented in the research layer only so
the **feature list** feeding the state term can vary while the **CTD term and the 0.5/0.5
weighting stay fixed**:

```
state_term(F) = (1/|F|) * sum over f in F of  min(trace_count_hitting(f), 5) / 5
ctd_term       = (# CTD units hit by the ensemble) / 26      <- identical across A/B/C, never varies
score          = 100 * (0.5 * state_term(F) + 0.5 * ctd_term)
```

`F` is `{A-features}`, `{B-features}`, or `{C-features}` depending on approach; everything else
— the ensemble's traces, the CTD universe, the 0.5/0.5 weighting, the ensemble size (5), the
optimizer (exhaustive search, not GeneticOptimizer — see `EXPERIMENTAL_PROTOCOL.md`), and the
tie-break rule — is held identical across A, B, and C within each pool.

## Why mink5, not a different one of the 8 functions

Chosen per brief section 6.1: "a repetition-sensitive or MIN-style function may be appropriate...
justify based on its mathematical properties rather than historical fault-detection performance."
`mink5` is explicitly documented in `ensemble-code.js` as "Validated at ensemble size 5 (this
repo's production default)" — this experiment fixes ensemble size at 5 (brief section 6), so this
is a direct size match, not a performance-based pick. A second, mathematically distinct function
(`hy3ProfileALogRankingFunction` — log-damped frequency rather than MIN-k redundancy) was
scoped as a stretch goal but not reached this phase given the time budget actually spent on real
SUT replay (see `NEXT_RESEARCH_STAGE.md`).

## Normalization caveat (brief section 6.2 — stated here, not hidden in results)

Approach A's state term is averaged over 5 features; B's over 2; C's over 7. The SAME
`min(count,5)/5` per-feature credit is used in all three, but the **denominator differs**, so raw
scores across A/B/C are **not on the same scale** and must not be compared as if they were (e.g.
Approach B's ceiling score structurally depends on only 2 terms, so it saturates or craters far
more coarsely than A or C — see `FEATURE_DISCRIMINATION_RESULTS.md`'s tie-count table). This is
flagged here before any result is presented, per brief section 9's "do not compare raw Ranking
scores across different Feature configurations as if their scales were automatically
equivalent."
