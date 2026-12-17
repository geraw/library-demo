# Existing Feature Redundancy Analysis

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, unchanged. The original 5 features'
definitions in `ensemble-code.js`/`lib_stories.js` were not modified. All numbers below are
measured on the 132 real 3-fault-pilot candidates (cross-validated simulator, 0 mismatches
against real `Ctrl` markers — see `STATE_FEATURE_CATALOG.md`).

## The question this document answers directly: is the redundancy structural, or caused by
## candidate generation?

**Answer, with evidence: one direction is structural (a logical theorem of the model); the other
direction's apparent redundancy is a candidate-generation artifact, not a model property.**

### Direction 1 — `LOAN_AND_HOLD_SAME_PAIR → BOOK_LOANED_WITH_ACTIVE_HOLD` (structural)

Read directly from `lib_stories.js:436-446`: `LOAN_AND_HOLD_SAME_PAIR` fires only when the
*same* `(userid, bookid)` pair has both an active loan and an active hold. By definition, that
book then has both a loan and a hold present (just from that one pair) — which is exactly
`BOOK_LOANED_WITH_ACTIVE_HOLD`'s own trigger condition (`hasHoldForBook`/`hasLoanForBook`, which
do not check *which* user holds vs. loans). **This is a logical theorem, true for any possible
execution of the model, not an empirical observation** — confirmed with 0 counterexamples across
132 candidates (the "B-only" cell below is necessarily always empty, by construction, not by
chance).

### Direction 2 — `BOOK_LOANED_WITH_ACTIVE_HOLD → LOAN_AND_HOLD_SAME_PAIR` (NOT structural, but
### empirically total in this corpus)

`BOOK_LOANED_WITH_ACTIVE_HOLD`'s trigger only requires *some* loan and *some* hold on the same
book — `dal.js`'s `UserBook.CanCreateHold` is unconditional, so a book loaned to user A can
legitimately be held by a *different* user B without the pair ever matching (this is exactly the
precondition the validated faults F2 and F5 depend on, and both are regularly detected in this
same dataset — `ORACLE_VALIDATION_REPORT.md`). **This direction is not a theorem.** Yet measured
across all 132 real candidates, the "A-only" cell is also empty:

| | `LOAN_AND_HOLD_SAME_PAIR` present | `LOAN_AND_HOLD_SAME_PAIR` absent |
|---|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` present | 131 | **0 (A-only)** |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` absent | **0 (B-only, structurally impossible)** | 1 |

**Interpretation**: whenever this corpus's candidates reach *any* book-level loan+hold
co-occurrence at all, they also, apparently always, happen to include a same-pair instance
somewhere in the same ensemble — most plausibly because the model's small entity universe (few
distinct users/books per trace) and `provengo sample`'s own random-walk algorithm make a
same-pair hit highly likely to accompany *any* loan+hold co-occurrence, not because the two
conditions are logically tied. **This explanation is plausible and consistent with the evidence,
but not independently proven in this pass** — confirming it would require either a targeted
guided sequence that deliberately creates a cross-user (not same-pair) loan+hold situation
*without* ever also creating a same-pair one in the same ensemble (a `StrictGuidedRun`-style
probe, not attempted here, per the no-new-SUT-campaign restriction), or recomputing this same
cross-tabulation against the original, larger size-3/size-5 campaigns' raw data (not done in this
pass — flagged as the concrete next check, not performed).

## Other pairwise relationships among the 5 (reused from the prior task's own measurement,
## re-verified here)

| Pair | phi | Structural or empirical? |
|---|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` ↔ `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 0.70 | Empirical only — logically independent (one is book-centric with no same-user requirement; the other is user-centric and explicitly requires *different* books) |
| `LOAN_AND_HOLD_SAME_PAIR` ↔ `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 0.70 | Empirical, and in fact these two describe near-opposite relationships (same pair vs. explicitly different books) — a high correlation here is a genuine, non-obvious empirical finding, not an artifact of shared logic |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` ↔ others | 0.40-0.57 | Empirical only |

The `LOAN_AND_HOLD_SAME_PAIR`/`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` 0.70 correlation is worth
flagging on its own: these two features describe **structurally unrelated, almost contradictory**
business situations (one same pair, one explicitly different books for the same user) yet
co-occur 70% of the time in this corpus — strong, independent evidence that **feature
co-occurrence in this dataset is driven substantially by the small entity universe and the
generation process, not by any logical relationship between features**, reinforcing the main
conclusion of this document from a second angle.

## Does correlation mean logical equivalence? — explicit answer, per the task's warning

**No, demonstrated directly rather than merely asserted**: `LOAN_AND_HOLD_SAME_PAIR` and
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` correlate at 0.70 while being logically close to mutually
exclusive in their *intended* business meaning (and, checked directly, not *actually* mutually
exclusive — nothing prevents an ensemble from reaching both via different traces/entities, which
is exactly what happens 70% of the time). This is the clearest evidence in this analysis that
**high empirical correlation on this specific corpus must not be read as a logical relationship**
— the one genuine logical implication found (`LOAN_AND_HOLD_SAME_PAIR → BOOK_LOANED_WITH_ACTIVE_HOLD`)
was established by reading the code, not by observing phi=1.0; the phi=1.0 observation then
*additionally* revealed that the reverse direction is also empirically total in this corpus,
despite not being a theorem — two different findings, correctly kept distinct.

## Recommendation

- Treat `LOAN_AND_HOLD_SAME_PAIR → BOOK_LOANED_WITH_ACTIVE_HOLD` as an established logical fact;
  any future feature redesign that removes `BOOK_LOANED_WITH_ACTIVE_HOLD` on the grounds that
  `LOAN_AND_HOLD_SAME_PAIR` "covers" it would be acting on solid ground for *that one direction*.
- Do **not** treat the reverse as established — removing `LOAN_AND_HOLD_SAME_PAIR` on the
  assumption that `BOOK_LOANED_WITH_ACTIVE_HOLD` always implies it would be acting on an
  unconfirmed generalization from one specific, small corpus.
- *Investigate further* (not merge, not keep unchanged) before any production change, using the
  concrete follow-up named above (a guided cross-user, non-same-pair probe, or re-checking against
  independent historical campaign data).
