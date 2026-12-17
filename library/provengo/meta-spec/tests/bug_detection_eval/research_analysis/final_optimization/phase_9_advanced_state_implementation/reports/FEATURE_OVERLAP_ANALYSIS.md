# Feature Overlap Analysis — Phase 9

Pairwise phi-coefficient correlation (Pearson correlation for two binary variables) over all 955
traces, computed by `scripts/quality_analysis.js`. Raw: `data/quality_analysis_result.json`.

## Among the 5 new features (pairwise)

| Pair | phi |
|---|---|
| `DELETE_BLOCKED` vs `USER_MULTI_HOLDS` | 0.526 |
| `DELETE_BLOCKED` vs `HOLD_WHILE_LOAN` | 0.151 |
| `DELETE_BLOCKED` vs `HOLD_AVAIL_THEN_LOANED` | 0.358 |
| `DELETE_BLOCKED` vs `STRICT_DELETE` | 0.195 |
| `USER_MULTI_HOLDS` vs `HOLD_WHILE_LOAN` | 0.135 |
| `USER_MULTI_HOLDS` vs `HOLD_AVAIL_THEN_LOANED` | 0.241 |
| `USER_MULTI_HOLDS` vs `STRICT_DELETE` | -0.202 |
| `HOLD_WHILE_LOAN` vs `HOLD_AVAIL_THEN_LOANED` (the sibling pair) | 0.246 |
| `HOLD_WHILE_LOAN` vs `STRICT_DELETE` | -0.088 |
| `HOLD_AVAIL_THEN_LOANED` vs `STRICT_DELETE` | -0.137 |

**No pair exceeds the dual-criterion redundancy threshold** (|phi| > 0.7 AND low novelty vs.
retained — see `redundancy_flags: []` in the raw data). The two sibling orderings (`HOLD_CREATED_
WHILE_BOOK_ON_LOAN` / `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`) have only phi=0.246 —
confirming Phase 8's trace-level finding (pairwise matrix: both=110, one-only=102, other-only=183)
that these are genuinely not near-duplicates, now also confirmed at the correlation level.

## New features vs. the 2 retained features

| Pair | phi |
|---|---|
| `DELETE_BLOCKED` vs `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 0.573 |
| `DELETE_BLOCKED` vs `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 0.464 |
| `USER_MULTI_HOLDS` vs `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 0.346 |
| **`USER_MULTI_HOLDS` vs `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`** | **0.749** |
| `HOLD_WHILE_LOAN` vs `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 0.245 |
| `HOLD_WHILE_LOAN` vs `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 0.275 |
| `HOLD_AVAIL_THEN_LOANED` vs `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 0.521 |
| `HOLD_AVAIL_THEN_LOANED` vs `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 0.077 |
| `STRICT_DELETE` vs `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 0.206 |
| `STRICT_DELETE` vs `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | -0.170 |

## Flagged for discussion: `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`

This candidate correlates with the retained `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` at phi=0.749 —
the highest correlation in either table, and above the 0.7 threshold this report otherwise treats
as worth flagging. Combined with its own low **novelty fraction** (only 1.5% of its trace-level
hits occur while `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` is NOT also hit — see
`FEATURE_FREQUENCY_ANALYSIS.md`'s underlying data), this is a real, disclosed signal that at the
*raw trace-population* level, this candidate may be substantially (not necessarily entirely)
overlapping with an already-retained feature.

**This is explicitly NOT treated as a redundancy conclusion here**, for two reasons the brief
requires taking seriously:
1. It is a single mathematical/statistical signal on the full trace corpus, not a fault-detection
   result — this campaign's standing rule (never call a feature redundant from one weak or
   score-only signal) applies.
2. The candidate's own business rationale (`USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` is the
   structural fan-out dual of the retained `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, not of `USER_LOAN_
   PLUS_HOLD_DIFFERENT_BOOKS`) does not predict this particular correlation — the two features
   happen to co-occur often in practice (both require a user already holding something to be
   active), which is a real structural fact worth knowing, but distinct from the conceptual overlap
   question Phase 7 originally assessed.

This flag is carried forward into `FAULT_DETECTION_COMPARISON.md` as a specific question to watch
for in `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`'s individual real-replay result (config
`B_USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`): it had the **fewest real selection changes
vs. baseline A of all 5 candidates** (1 of 11 development pools, see `FAULT_DETECTION_COMPARISON.md`)
— consistent with, though not proof of, the overlap concern raised here.

## Redundancy among the 5 new features: none found

Unlike Phase 5's ablation (3 of the 5 *original* features showed 0/11 impact in real replay) or
Phase 6's finding that 2 earlier candidates added zero value, no pair among these 5 NEW candidates
shows the dual-criterion redundancy signature. This is a mathematical/overlap-only finding; the
real test is `FAULT_DETECTION_COMPARISON.md`.
