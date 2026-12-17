# Feature-Level Analysis

All figures computed from this phase's own 8 fresh, independent pools (80 traces total) via the
corrected evaluator (`extract_pool_features.js`, reusing unmodified `ensemble-code.js` and
`seven_feature_evaluator.js`) — **not** the invalid pre-fix discovery-simulator statistics from
earlier phases.

## Trace-level occurrence (n=80 traces, the largest sample this research program has used)

| Feature | Occurrence | % |
|---|---|---|
| LOAN_BLOCKED | 59/80 | 73.8% |
| BOOK_LOANED_WITH_ACTIVE_HOLD | 58/80 | 72.5% |
| LOAN_AND_HOLD_SAME_PAIR | 54/80 | 67.5% |
| USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 34/80 | 42.5% |
| BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 26/80 | 32.5% |
| USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK | 13/80 | 16.2% |
| CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS | 5/80 | 6.2% |

`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`'s 6.2% (n=80) is consistent with, and refines, Phase 3's
two-pool figures of 0% and 6.7% (n=10 each) — the invalid "31.8%" figure from the original
discovery simulator remains invalid and is not reused. `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`
at 16.2% is a new, larger-sample data point (no directly comparable prior figure).

## CRITICAL finding: binary saturation vs. repetition saturation at ensemble size 5 are very different

Phase 3 established that 4/5 original features are 97.7-100% *binary*-saturated (present in
almost every trace). This phase measured the sharper, decision-relevant quantity — **how many of
the 5 traces in the actually-selected Approach-C ensemble hit each feature** — across all 8
pools:

| Feature | Count (out of 5) in each pool's selected C-ensemble |
|---|---|
| LOAN_BLOCKED | 5,5,5,5,5,5,5,5 — **saturated in all 8/8 pools** |
| BOOK_LOANED_WITH_ACTIVE_HOLD | 5,5,5,5,5,5,5,5 — **saturated in all 8/8 pools** |
| LOAN_AND_HOLD_SAME_PAIR | 5,5,5,5,4,5,5,5 — **saturated in 7/8 pools** |
| USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 3,3,5,5,4,2,4,5 — varies meaningfully |
| BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 1,3,3,4,3,3,3,4 — varies meaningfully, never saturates |
| USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK | 0,1,4,4,1,1,0,1 | varies, mostly low |
| CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS | 0,1,1,0,0,1,1,1 | varies, mostly low/absent |

**3 of the 5 original features (`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, and
`LOAN_AND_HOLD_SAME_PAIR`) are at or essentially at `min(count,5)/5 = 1.0` in literally every
pool's selected ensemble.** Under `mink5`'s formula, these three contribute a **constant, fully
saturated 1.0 credit regardless of which 5 traces get selected** — meaning at ensemble size 5,
the state term's real discriminating power rests almost entirely on the remaining 2 original
features plus whatever new features are included, not on 3/5 of the nominal feature list. This
is a sharper, size-5-specific version of Phase 3's saturation finding, not a contradiction of it —
CONFIRMED from this phase's own data, not re-cited from a prior report.

## Redundancy / complementarity (pairwise φ-coefficient, binary presence, n=80 traces)

| Pair | φ |
|---|---|
| new1 (CROSSED_LOAN_HOLD) × new2 (RELOANS) | **−0.114** |
| CROSSED_LOAN_HOLD × USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 0.300 |
| CROSSED_LOAN_HOLD × BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 0.262 |
| CROSSED_LOAN_HOLD × LOAN_AND_HOLD_SAME_PAIR | 0.179 |
| CROSSED_LOAN_HOLD × BOOK_LOANED_WITH_ACTIVE_HOLD | 0.159 |
| CROSSED_LOAN_HOLD × LOAN_BLOCKED | 0.154 |
| RELOANS × USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 0.375 |
| RELOANS × BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 0.273 |
| RELOANS × LOAN_BLOCKED | 0.263 |
| RELOANS × LOAN_AND_HOLD_SAME_PAIR | 0.233 |
| RELOANS × BOOK_LOANED_WITH_ACTIVE_HOLD | 0.195 |

**The two new features are themselves weakly negatively correlated (φ=−0.114) — they are not
redundant with each other.** Both show weak-to-moderate positive correlation with the original
features (φ range 0.15-0.38, strongest with `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`, the most
semantically related original feature — both involve a user holding one book while loaned
another). None of these correlations are strong enough (all |φ| < 0.4) to call either new feature
logically redundant with any original feature on this data. CONFIRMED (n=80, this phase's own
measurement) that the two new features carry at least partially independent information from the
originals and from each other — this is a necessary, not sufficient, condition for them to be
useful; whether that independent information translates into better fault detection is the
separate question `PRIMARY_ABC_VALIDATION_RESULTS.md` addresses.

## Four distinct outcomes (brief section 10) — distinguished, not conflated

1. **Feature present**: both new features are present somewhere in most pools (7/8 pools have at
   least one trace hitting `CROSSED_LOAN_HOLD`; all 8 have at least one hitting `RELOANS`).
2. **Feature changes the Ranking score**: always true by construction whenever a feature's count
   differs from 0 in the selected ensemble — trivially confirmed, not scientifically interesting
   on its own (this is exactly why Approach A/C scores differ even when they select the *same*
   ensemble, see `PHASE_4_METHODOLOGICAL_VERIFICATION.md` §3.1).
3. **Feature changes the SELECTED ensemble**: measured directly — Approach A and Approach C
   selected the identical ensemble in **7 of 8 pools** (0,1,3,4,5,6,7); they diverged in exactly
   **1 of 8** (`pool_2`: A picked `[0,1,4,8,9]`, C picked `[0,1,4,5,8]` — trace 5 replaced trace
   9). Adding the new features changed the actual selection only 12.5% of the time at this pool
   size — most of the time, the new features change the *score* (outcome 2) without changing the
   *decision* (outcome 3).
4. **A changed ensemble detects additional faults**: addressed with real replay data for `pool_2`
   specifically (the one pool where selection changed) in
   `PRIMARY_ABC_VALIDATION_RESULTS.md`/`PER_FAULT_DETECTION_ANALYSIS.md` — this is the only pool
   where outcome 4 can even in principle be observed as a *consequence* of outcome 3, as opposed
   to coincidentally differing for unrelated reasons.
