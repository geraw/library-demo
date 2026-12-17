# State Feature Inventory

## Original 5 (STATE_FEATURES in ensemble-code.js, unmodified throughout)

```
LOAN_BLOCKED
BOOK_LOANED_WITH_ACTIVE_HOLD
LOAN_AND_HOLD_SAME_PAIR
BOOK_WITH_MULTIPLE_ACTIVE_HOLDS
USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS
```

Binary-coverage saturation (Phase 3, n~220 traces): 4/5 at 97.7-100%.
**Size-5-specific repetition saturation (Phase 5, n=80 traces, 8 pools' selected C-ensembles,
CONFIRMED from raw data this phase):** `LOAN_BLOCKED` and `BOOK_LOANED_WITH_ACTIVE_HOLD` hit
`count=5/5` in all 8/8 pools; `LOAN_AND_HOLD_SAME_PAIR` in 7/8. These three contribute a
**constant 1.0 credit under `mink5`'s formula regardless of which 5 traces are selected** — at
ensemble size 5, their real discriminating power is already exhausted. The other two
(`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`, `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`) vary meaningfully and
never saturate — these two carry essentially all of Approach A's real discriminating power at
size 5.

**Retain all 5 — do not remove any on saturation grounds alone** (per every phase's own explicit
rule: binary/repetition saturation is not evidence of irrelevance, only of reduced marginal
information at the sizes tested so far). CONFIRMED finding, PRELIMINARY implication (not yet
tested whether this saturation pattern holds at size 3 or 10 — `ENSEMBLE_SIZE_EXPERIMENT_PLAN.md`
in v5 flags this explicitly as the next thing to check).

## Ten originally-discovered candidates — validation status

Only 2 of the original 10 candidates ever passed implementation/correctness validation:

| Feature | Status |
|---|---|
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | VALIDATED |
| `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | VALIDATED (bug found + fixed: originally counted rejected re-loans as successful; corrected, then re-verified against `dal.js`'s one-active-loan-per-user invariant in Phase 3 — CONFIRMED consistent) |
| (other 8) | Never re-opened — "discover more only if necessary" (brief §4.3) was judged unnecessary since 2 validated, non-redundant, business-rule-justified features already existed. UNKNOWN whether any of the 8 would validate; not investigated. |

## Corrected occurrence figures (use these; do not reuse the invalid 31.8% figure)

| Feature | Sample | Occurrence |
|---|---|---|
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | Phase 3, pool A (n=10) | 0% |
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | Phase 3, pool B (n=10) | 6.7% |
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | Phase 5, 8 pools (n=80, largest sample used) | 6.2% |
| `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | Phase 5, 8 pools (n=80) | 16.2% |

The old "31.8%" figure traced to the pre-bugfix discovery simulator and is invalid everywhere it
was previously cited. **CONFIRMED** (re-derived from source reports this phase, consistent across
Phase 3 and Phase 5's independent measurements at two different sample sizes).

## Redundancy (Phase 5, φ-coefficient, n=80, CONFIRMED from raw data read this phase)

The two new features are weakly *negatively* correlated with each other (φ=−0.114 — not
redundant) and weak-to-moderately positively correlated with the originals (φ range 0.15-0.38,
all |φ|<0.4 — not logically redundant with any original by this measure). Strongest correlation
of either new feature is with `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (φ=0.30 and 0.375
respectively) — the most semantically related original feature (both involve a user holding one
book while loaned another).

## Four distinct outcomes of adding the new features (Phase 5, size 5, 8 pools) — do not conflate

1. **Present**: yes, in most pools (7/8 for crossed-loan-hold, 8/8 for reloans).
2. **Changes the ranking score**: trivially yes, always, whenever count≠0.
3. **Changes the selected ensemble**: yes, in **1 of 8 pools (12.5%)**.
4. **A changed ensemble detects more faults**: **no** — in the one pool where selection changed
   (pool_2), the detected-fault set was byte-identical either way (`{F1,F2,F5,F6}`).

**CONFIRMED** this phase, from Phase 5's raw replay data, independently re-checked against the
unified CSV built this phase (`data/unified_experimental_dataset.csv`).
