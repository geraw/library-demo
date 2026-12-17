# State Feature Revalidation

## Original 5 features (Approach A) — re-verified via the repetition-count lens, not just binary coverage

Phase-3-era analysis (`research_analysis/STATE_FEATURES_ANALYSIS.md`) measured **binary**
coverage (present/absent per candidate) and found 97.7–100% saturation across all five on the
132-candidate pilot. Brief section 4.1 explicitly warns this does not mean the features are
useless: "A Feature that appears in almost every Ensemble may still provide useful information
through repeated occurrence... Do not remove an original Feature solely because its binary
coverage is saturated."

This phase's own stability data (`PHASE_4_READINESS.md` §3.1) confirms the repetition-count
signal is real and load-bearing: `mink5RankingFunction`'s formula is built entirely on
`min(trace_count_hitting(f), 5)/5` — repetition count, not presence — and that formula is what
discriminates the 252 candidate ensembles per pool into a real (if tied) ranking at all (Approach
A: 1 exact tie on 2 of 3 pools, 6 on the third — far fewer ties than Approach B's 21–90, see
`FEATURE_DISCRIMINATION_RESULTS.md`). **Conclusion: keep all 5 original features — CONFIRMED
they retain discriminating power through repetition count even where binary presence is
saturated.**

## New feature 1 — `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`

Re-read `checkCrossed()` in `real_fault_detection_sprint/src/seven_feature_evaluator.js`
(unmodified since the sprint): fires when two *distinct* users each hold an active loan on a book
the other currently holds (a genuine cross-hold, both directions required). Business
justification: this is the direct structural precondition most likely to interact with multi-user
hold/loan fault families (F3/F4/C3's own precondition shapes in `state_fault_adapters.py` also
pivot on hold/loan cross-references). Occurrence in this phase's 3 fresh pools: see
`FRESH_CANDIDATE_REPORT.md` — nonzero in at least one pool, reinforcing (not re-deriving) the
prior correction of the invalid 31.8% figure to the corrected 0%/6.7% range. **Implementation:
CONFIRMED correct** (symmetric both-direction check, no off-by-one on "two distinct users").

## New feature 2 — `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`

Re-read against `dal.js` as this phase's own readiness task (brief section 4.2 explicitly
requires re-verifying the corrected implementation against the DAL, not just trusting Phase 3's
account of it). `dal.js`'s loan model enforces **at most one active loan per user** at a time
(the same invariant `pilotObservationRecord`'s own `activeLoans` tracking in
`seven_feature_evaluator.js` encodes via a `Map` keyed by `userId`). The evaluator's condition —
`everReturned.has(userId) && (!priorBooks || !priorBooks.has(bookId))` — requires (a) this user
has returned at least once before, AND (b) the book now being loaned is not one already in this
user's full loan history. Both conditions are necessary for the feature's own name ("reloans...
different book") to be true, and neither is redundant with the other. **CONFIRMED consistent with
`dal.js`'s one-active-loan invariant — no change made, matches Phase 3's finding exactly.**

## Redundancy check between the two new features and the five original ones

Both new features are defined over strictly more entities/steps (two users × two books for
feature 1; a loan→return→reload sequence for feature 2) than any original feature, which are all
single-snapshot, ≤2-entity conditions. No logical subsumption in either direction was found by
inspection. Empirical correlation across the 3 independent pools generated this phase is reported
in `FEATURE_DISCRIMINATION_RESULTS.md`, not claimed here from inspection alone.

## Scope note (brief section 4.3)

The other eight originally-discovered candidate features were **not** re-opened this phase.
Section 4.3 only calls for additional discovery "if the existing ten candidates do not provide a
sufficiently meaningful validated Feature set" — two independently-justified, implementation-
correct, non-redundant features already clear that bar, so no new discovery was performed
(avoids brief section 13's "do not become another infrastructure-development project").
