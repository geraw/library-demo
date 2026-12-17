# State Redundancy Analysis (feeds Sections 2, 6, 7, 10)

Synthesizes `STATE_SEMANTIC_ANALYSIS.md` (logical redundancy), `STATE_FREQUENCY_AND_SATURATION.md`
(correlation), `EXHAUSTIVE_SUBSET_ANALYSIS.md`/`INDIVIDUAL_FEATURE_CONTRIBUTION.md` (empirical
score + real-replay redundancy) into one per-feature redundancy verdict, explicitly separating
logical from empirical redundancy per Section 4's instruction.

| Feature | Logical redundancy | Empirical redundancy (this campaign + prior real replay) | Verdict |
|---|---|---|---|
| `LOAN_BLOCKED` | None found | 0/11 pools when removed (Phase 5, real replay, 2 independent experiments); 0/12 score-sensitive here (fold), 1/12 (comp, neutral outcome) | Redundant **empirically**, not logically |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | None found | 0/11 pools (Phase 5); 1/12 here (fold), and the one case is a strict GAIN when removed | Redundant empirically; this campaign adds a real case where its removal *helps* |
| `LOAN_AND_HOLD_SAME_PAIR` | None found | 0/11 pools (Phase 5); same combo/outcome as `BOOK_LOANED_WITH_ACTIVE_HOLD` above (they co-occur in the one sensitive case) | Redundant empirically |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | None found | Costs 3/11 pools (Phase 5); this campaign's own LOO replay confirms a real loss (pool_5, -1 fault) in an independent context | **Not redundant — the clearest KEEP case in the whole set** |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | None found | Individually necessary (Phase 6, real replay); 0/12 LOO sensitivity in this campaign's full-12 context (both archs) | Mixed signal — necessary in the 2-feature context (Phase 6), zero marginal effect once 10 other features are already present (this campaign) — **context-dependent, not a contradiction** |
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | None found by itself, but Phase 7's catalog flags its length-3 generalization as likely-redundant *given this feature's own zero-value finding* | **Zero** measurable fault-detection value (Phase 6, real replay); 0/12 LOO sensitivity here; rarest feature on this population (3.3%) | Redundant |
| `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | None found (direct complement of catalog item #8, never implemented) | 0/12 LOO sensitivity here; **no dedicated real-replay ablation exists prior to this campaign** — this campaign's 0/12 is the only fault-detection-relevant evidence so far | **Insufficient evidence** — a real null on one experiment, not a validated elimination |
| `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | Semantically distinct (targets rejection *cause*, Section 4) | Phase 9's original claim (value vs. baseline) does not survive correct re-integration (prior campaign); 1/12 LOO sensitivity here (fold), real outcome = neutral tie | Empirically weak evidence of value so far |
| `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | Structural dual of `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, not implied by it (Section 4) | Same non-survival as above; 1/12 LOO sensitivity here, real outcome = a trade (B3↔B2), not a clean gain or loss | Real but ambiguous signal |
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | Temporal refinement of `BOOK_LOANED_WITH_ACTIVE_HOLD` (implies it) | Most score-sensitive feature in the whole set (2/12); both real-replay outcomes favor its *removal* for B3 detection specifically | **Flagged for scrutiny — possibly counterproductive**, not simply "redundant" |
| `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | Reverse-ordering sibling of the above, also implies `BOOK_LOANED_WITH_ACTIVE_HOLD` | 0/12 LOO sensitivity under both architectures — the cleanest empirical-redundancy case among the 5 advanced features | Redundant |
| `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT` | Strongest source-grounded case for genuine novelty in the whole catalog (`lib_stories.js:74-86`'s own doc-comment) | 0/12 LOO sensitivity here — **but this is also the rarest feature on this population (3.3%, 4/12 pools)**, so near-zero marginal selection impact is expected from low frequency alone, not necessarily from lack of value | **Insufficient evidence — rarity, not demonstrated unimportance** |

## The key distinction this analysis preserves, per the brief's own repeated instruction

"Zero LOO sensitivity" is being read as **empirical redundancy under this specific 12-pool
population**, never as proof of logical redundancy or of true unimportance — three features above
(`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`, `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`,
`ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT`) are explicitly
classified UNRESOLVED rather than RETIRE in `FINAL_STATE_SELECTION_DECISION.md`, precisely because
their null result rests on either a small sample, low frequency, or the absence of any prior
dedicated ablation — exactly the "do not eliminate a feature merely because a small experiment
found no difference" standard this whole research line has enforced since Phase 5.
