# Large-Scale Feature Frequency Analysis (Section 5)

## Scope and method

Computed real occurrence/co-occurrence statistics across all 120 traces (10 traces × 12 pools) of
the overnight campaign's B2/B3-seeded "enriched" population — the only population currently used
in this campaign's active experiments. Used the real, unmodified evaluators throughout
(`pilotStateFeaturesHitByTrace` for the original 5, `seven_feature_evaluator.js` for the 2
additional, `advanced_feature_evaluator.js` for the 5 advanced). Script: `scripts/frequency_and_correlation.js`,
raw output: `data/frequency_and_correlation.json`.

**Not separately computed**: a parallel run on a purely "natural" (non-seeded) population. All of
this campaign's prior experiments (overnight, corrected_ranking_state_optimization) already use the
enriched population as their working set, so reporting on it directly is the number this campaign's
own decisions are actually made against; a natural-population comparison is listed as a real,
undone follow-up in `FINAL_STATE_SELECTION_DECISION.md`.

## Trace-level frequency (n=120) and pool-level availability (out of 12)

| Feature | Trace freq. | Pool availability | Category |
|---|---|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 45.0% | 12/12 | common |
| `LOAN_BLOCKED` | 44.2% | 12/12 | common |
| `LOAN_AND_HOLD_SAME_PAIR` | 42.5% | 12/12 | common |
| `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | 39.2% | 12/12 | common |
| `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 33.3% | 12/12 | common |
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 29.2% | 12/12 | common |
| `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 27.5% | 12/12 | common |
| `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 21.7% | 11/12 | moderate |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 20.8% | 11/12 | moderate |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 19.2% | 11/12 | moderate |
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | 3.3% | 3/12 | **rare** |
| `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT` | 3.3% | 4/12 | **rare** |

No feature is fully saturated (100% trace frequency) or fully absent (0% / 0 pools) on this
population — the two rarest (`CROSSED_LOAN_HOLD...`, `ENTITY_DELETE...STRICT`) still each appear in
multiple distinct pools, so neither is "unreachable," only genuinely infrequent. Per Section 5's
own instruction, rarity alone is not treated as elimination grounds below — `CROSSED_LOAN_HOLD`'s
elimination case (made in `STATE_REDUNDANCY_ANALYSIS.md`) rests on Phase 6's real-replay zero-value
finding, not on this frequency number.

## Strongest pairwise correlations (phi coefficient, all 12×11/2=66 pairs computed)

| Pair | phi |
|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` × `LOAN_AND_HOLD_SAME_PAIR` | 0.950 |
| `LOAN_BLOCKED` × `BOOK_LOANED_WITH_ACTIVE_HOLD` | 0.882 |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` × `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 0.874 |
| `LOAN_BLOCKED` × `LOAN_AND_HOLD_SAME_PAIR` | 0.831 |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` × `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 0.782 |
| `LOAN_BLOCKED` × `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 0.759 |
| `LOAN_AND_HOLD_SAME_PAIR` × `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 0.751 |

The three most-correlated original features (`LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`,
`LOAN_AND_HOLD_SAME_PAIR`) — already independently found to be individually dispensable in Phase
5/6's real-replay leave-one-out analysis — are also the three that correlate most strongly with
each other here (0.83-0.95), consistent with (though not proof of) Phase 5's finding: high mutual
correlation on this population is the kind of pattern that would make three nearly-redundant
markers individually removable without losing much signal, matching what the real replay evidence
already independently showed. **This frequency/correlation evidence is corroborating context, not
new proof** — per Section 5's own "do not eliminate a feature solely because of occurrence
frequency" instruction, the actual elimination decision for these three rests on Phase 5/6's
fault-detection replay evidence, carried forward in `STATE_REDUNDANCY_ANALYSIS.md`.

`DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` correlates strongly (0.75-0.78) with exactly this same
cluster — an expected finding given its semantic definition (Section 4) requires both a loan and a
hold to co-occur, which is close to the union of what `LOAN_AND_HOLD_SAME_PAIR`/`BOOK_LOANED_WITH_ACTIVE_HOLD`
already detect. This is flagged as a genuine candidate for empirical (not logical) redundancy
investigation in `STATE_REDUNDANCY_ANALYSIS.md`, not asserted as settled here.
