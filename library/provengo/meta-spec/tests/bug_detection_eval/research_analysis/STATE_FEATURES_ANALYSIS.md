# State Coverage Features — Analysis

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, master `44adbe9`, both unchanged. **Offline
analysis only** — no new SUT campaign was run. Every number below is computed directly from the
132 real candidates of the 3-fault pilot (`ranking_pilot_3fault/raw_ensembles/` +
`raw_results/`), by loading the real, unmodified `ensemble-code.js` into a Node `vm` sandbox
(`research_analysis/scripts/extract_feature_data.js`) and calling its own exposed functions —
`STATE_FEATURES` was not modified, read, or hand-copied incorrectly (verified by printing it
directly from the loaded sandbox: `['LOAN_BLOCKED', 'BOOK_LOANED_WITH_ACTIVE_HOLD',
'LOAN_AND_HOLD_SAME_PAIR', 'BOOK_WITH_MULTIPLE_ACTIVE_HOLDS', 'USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS']`,
exactly matching `ensemble-code.js:57-61`).

## Headline finding, stated first because it changes how every other number should be read

**All 5 State Features are present in 97.7%-100% of the 132 candidates.** `LOAN_BLOCKED` is
present in literally every single candidate (132/132). The other four are present in 128-131 of
132. **At ensemble sizes 3 and 5, drawn from 10-trace pools (natural or structurally-selected),
State Coverage as currently defined distinguishes almost nothing between candidates** — every
candidate this pilot evaluated reaches almost every feature almost all the time. This is not a
new claim invented for this report: `mink5RankingFunction`'s own doc comment in `ensemble-code.js`
already warns about a "documented ceiling effect" for its MIN-5 term below ensemble size 5; this
analysis shows the underlying *presence* signal the whole State Coverage family is built on is
itself already close to its ceiling at these sizes, for every function, not only `mink5`.

## Per-feature table

| Feature | Business meaning (from `lib_stories.js`/`dal.js`, as implemented) | Frequency (of 132) | Saturated? | Redundancy | Detection association (phi vs F1 / F6; B1 undefined — see below) | Recommendation |
|---|---|---|---|---|---|---|
| `LOAN_BLOCKED` | A loan attempt was correctly rejected because the book or reader was already involved in a loan | **132/132 (100%)** | **Yes, fully** | N/A (constant — redundancy undefined) | undefined (constant) | **Investigate further** — a feature that is always true in every candidate this pilot drew cannot discriminate rankings; either its trigger is nearly unavoidable at this trace length, or its marker fires too easily relative to the business state it's meant to flag |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | A book has an active loan while also having an active hold | 131/132 (99.2%) | Nearly | **phi=1.00 with `LOAN_AND_HOLD_SAME_PAIR`** (perfectly redundant in this data), phi=0.70 with `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | F1: phi=0.148, F6: phi=0.130 | **Modify or merge** — see redundancy finding below |
| `LOAN_AND_HOLD_SAME_PAIR` | The *same* (user, book) pair has both an active loan and an active hold | 131/132 (99.2%) | Nearly | **phi=1.00 with `BOOK_LOANED_WITH_ACTIVE_HOLD`** | F1: phi=0.148, F6: phi=0.130 | **Modify or merge** — identical presence pattern to `BOOK_LOANED_WITH_ACTIVE_HOLD` across all 132 candidates; as measured, these two markers never fire independently of each other in this corpus |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | A single book has ≥2 simultaneous active holds | 129/132 (97.7%) | Nearly | Moderate: phi=0.57 with the loan/hold pair above, phi=0.40 with `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` — the *least* redundant of the four non-`LOAN_BLOCKED` features | **Strongest association with F6** (phi=0.227) | **Keep** — most information-distinct of the five, and the only one whose business meaning (concurrent holds on one book) plausibly aligns with F6's own precondition (a return while a different user holds the book) |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | One user simultaneously has an active loan on one book and an active hold on a different book | 130/132 (98.5%) | Nearly | phi=0.70 with `BOOK_LOANED_WITH_ACTIVE_HOLD`/`LOAN_AND_HOLD_SAME_PAIR`, phi=0.40 with `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | **Strongest association with F1** (phi=0.211) — and this is exactly F1's own documented precondition (`fault_oracles.py`'s `check_F1`: "a user with a hold on book A requests a valid loan for a different, available book") | **Keep** — directly aligned with a known, real fault precondition; do not remove on the basis of its redundancy with the loan/hold pair, since it is the one with the clearest causal story |

**B1's association is `undefined` for every feature, not zero** — B1 was detected 0/132 times in
this pilot (confirmed directly against `raw_results/pilot3fault_raw.csv`'s `detected_B1` column,
every value 0), so the outcome vector has no variance to correlate against. This is reported as
undefined, not as "no relationship," per the explicit instruction not to force a numerical result
the data cannot support.

## 1-7, as asked

1. **Individual feature frequency**: table above — all five between 97.7% and 100%.
2. **Pairwise co-occurrence/redundancy**: computed for all 10 pairs
   (`research_analysis/scripts/analyze_features.py`'s `state_redundancy` output, saved in
   `feature_analysis_output.json`). The one standout: `BOOK_LOANED_WITH_ACTIVE_HOLD` and
   `LOAN_AND_HOLD_SAME_PAIR` are **perfectly correlated (phi=1.0) across all 132 candidates** —
   in this corpus, whenever one is present so is the other, and whenever one is absent (the rare
   1/132 case) so is the other.
3. **Feature redundancy**: directly follows from (2) — one genuinely redundant pair identified
   with real evidence, not three (the original five minus `LOAN_BLOCKED`, which is constant
   rather than redundant with anything — a constant feature isn't "redundant," it is simply
   uninformative in this dataset).
4. **Feature correlations with detection**: table above; all modest (0.026-0.227), all in the
   direction one would expect given each feature's known business meaning, none strong enough to
   support a confident ranking recommendation on their own (n=132, 2 of 3 faults with any
   variance to measure against at all).
5. **Distribution across pools**: per-pool presence rates are in `feature_analysis_output.json`
   (`per_pool_rate` per feature); given the near-universal saturation, pool-to-pool variation in
   presence is minor (a handful of percentage points at most) — the Fault-Relevant track's
   structural selection (entity revisit depth, fanout, concurrent holds) did not meaningfully
   change these rates, consistent with `CANDIDATE_GENERATION_DESIGN.md`'s own observation that
   its metrics were motivated by different (body/state) faults, not these state features.
6. **Relationship with F1/F6 detection**: `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` for F1,
   `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` for F6 — both sensible given each fault's documented
   precondition, both real but modest associations.
7. **Do the existing features miss important business-rule interactions?** Yes, demonstrably:
   **none of the five features has any relationship to B1** (by construction, since it's never
   detected) because B1's precondition — a multi-step hold-queue ticket hand-off across 4 users
   and 2 books (`fault_oracles.py`'s `check_B1`) — has no corresponding *state marker* in
   `lib_stories.js`/`dal.js` at all. The existing five features describe simple concurrent-holds/
   loan-plus-hold situations; they do not describe *sequenced, multi-step hand-off* situations.
   This is a concrete gap, not a guess: B1 is reachable (`ALL_FAULTS_REACHABILITY_REPORT.md`,
   `PROVEN_REACHED`) but has zero correlated state signal in 132 real candidates, which is exactly
   what you would expect if no existing feature tracks the state B1 actually depends on.

## Recommendations (evidence-based, not removal-by-rarity)

- **Do not remove any feature for being rare** — none of the five is rare; all are near-universal.
  The problem this data reveals is the opposite of rarity: **near-total saturation**, which is a
  distinct failure mode from rarity and needs a distinct fix (a stricter/compound trigger
  condition, not a weighting change).
- **`BOOK_LOANED_WITH_ACTIVE_HOLD` and `LOAN_AND_HOLD_SAME_PAIR`**: *Investigate further* before
  deciding merge vs. keep-both. Their perfect co-occurrence in this specific 132-candidate corpus
  could mean they are truly redundant everywhere, or could mean this corpus (10-trace pools,
  natural + one structural-selection scheme) never exercises the specific business situation
  where they'd diverge (e.g. a hold on a book loaned to someone else where the SAME pair relation
  does not hold) — the state model in `dal.js` should be read again specifically for whether such
  a divergent case is possible at all before concluding they should be merged.
- **`LOAN_BLOCKED`**: *Investigate further*, not remove. A feature with a real, meaningful
  business trigger (a correctly-rejected loan) that fires in literally every candidate at this
  scale is suspicious in the *other* direction from the usual "remove rare features" instinct —
  it suggests either the model generates loan-rejection scenarios so routinely that this feature
  cannot help differentiate *small* ensembles (3-5 traces), or the marker condition itself is
  broader than intended. Confirming which requires reading `markLoanBlockedSubConditions`/
  `markLoanBlockedViaBothRescan` in `lib_stories.js` against real trace content, not done in this
  offline pass — recorded here as the identified evidence gap.
- **`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`** and **`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`**: **Keep.**
  Both show the most real-data redundancy-independence among the five, and both show the
  strongest (if still modest) association with an actual, validated fault's detection — the most
  evidence-supported "keep" recommendation this analysis can make.
- **A new feature category is worth proposing, not retrofitting into the existing five**: a
  *multi-step hand-off/sequencing* feature family, to give B1-like faults any state signal at all
  — proposed with explicit fault-motivation disclosure in `NEW_RANKING_FUNCTION_PROPOSALS.md`,
  not implemented here (Task restriction: do not modify State Coverage definitions).

## Evidence gaps (explicitly flagged, not papered over)

- This analysis used only the 132 candidates from the 3-fault pilot (2 tracks × 2 sizes × 3 pools
  × 11 candidates). It does not draw on the original size-3/size-5 ranking evaluations
  (`ranking_eval_ensemble3/`, `ranking_eval_post_fuzzing/`) for feature-level detail, because
  those campaigns' own raw data records aggregate State/CTD *percentages* per run, not which
  *specific* feature was hit — recomputing that from their raw ensemble files was out of this
  task's time budget and is flagged here as missing evidence, not inferred.
- The "near-saturation" finding is specific to **10-trace pools at ensemble sizes 3 and 5**. It
  is not established whether larger pools or larger ensembble sizes would show the same ceiling —
  a direct, cheap, offline-only follow-up (no new SUT calls) would be to recompute these same
  State Feature presence statistics against the larger raw samples already on disk
  (`ranking_pilot_3fault/pools/track2_fault_relevant_raw/*_raw.json`, 15 traces each) at larger
  synthetic ensemble sizes — not done in this pass, recorded as a concrete next step.
