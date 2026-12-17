# State Feature Comparison (original 5 + new 2), trace-level

**Data**: same 110-trace extraction set as `CTD_UNIT_LEVEL_ANALYSIS.md`. All 7 features' real
per-trace hits (originals via the unmodified `ensemble-code.js` marker-matching; new 2 via the
unmodified, bug-fixed `seven_feature_evaluator.js`).

## Occurrence and saturation

| Feature | Trace-level fraction | Pool-level occurrence (of 11) | Saturated? |
|---|---:|---:|---|
| LOAN_BLOCKED | 0.727 | -- | No |
| BOOK_LOANED_WITH_ACTIVE_HOLD | 0.718 | -- | No |
| LOAN_AND_HOLD_SAME_PAIR | 0.673 | -- | No |
| USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 0.455 | -- | No |
| BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 0.318 | -- | No |
| USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK (new) | 0.191 | -- | No |
| CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS (new) | 0.055 | -- | No |

(Pool-level occurrence omitted as a separate column -- every feature occurs in at least one trace
in every one of the 11 pools except the rarest; see raw `data/ctd_feature_analysis.json` for exact
per-pool breakdowns if needed.) **None of the 7 features is saturated or dead at the trace level**
-- unlike CTD, where 5/26 units are exactly constant, every state feature carries *some* signal.

## Redundancy (pairwise Pearson r, |r| > 0.5 shown)

| Pair | r |
|---|---:|
| BOOK_LOANED_WITH_ACTIVE_HOLD | LOAN_AND_HOLD_SAME_PAIR | 0.898 |
| LOAN_BLOCKED | BOOK_LOANED_WITH_ACTIVE_HOLD | 0.842 |
| LOAN_BLOCKED | LOAN_AND_HOLD_SAME_PAIR | 0.748 |
| LOAN_BLOCKED | USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 0.559 |
| BOOK_LOANED_WITH_ACTIVE_HOLD | USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 0.531 |

**3 of the 5 original features (LOAN_BLOCKED, BOOK_LOANED_WITH_ACTIVE_HOLD,
LOAN_AND_HOLD_SAME_PAIR) are substantially correlated with each other (r=0.75-0.90) on this pool
set** -- real, measured redundancy among the *originals*, not just a hypothesis. Neither new
feature appears in any |r|>0.5 pair with anything.

## New features vs. CTD

| Feature | Correlation with per-trace CTD-unit count |
|---|---:|
| CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS | **-0.007** |
| USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK | 0.223 |
| (for reference) LOAN_BLOCKED | 0.691 |

`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` is **essentially uncorrelated with CTD** (r=-0.007) --
genuinely orthogonal information, not a CTD proxy -- but it is also the rarest feature of all 7
(5.5% of traces), so this orthogonal signal is thin. `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` has
a weak positive CTD correlation (0.22), closer to (but still much weaker than) the original
features' CTD correlation.

## Interpretation

This gives a concrete, source-grounded account of *why* Experiment A's Approach B (new-only)
underperforms: it is not that the 2 new features are individually broken -- both have real,
non-zero, unsaturated signal -- but neither is anywhere near as common as the originals they would
replace (5.5%/19.1% vs. 32-73%), so an ensemble selector relying on them alone has far less to
discriminate on, which is exactly the "90 exact ties" finding in `RANKING_STATE_INTERACTION.md`.

## Confidence

Occurrence, saturation, and correlation figures: **CONFIRMED** (exhaustive over all 110 traces).
Causal link from "rarity" to "Approach B's weaker fault detection": **PLAUSIBLE**, consistent with
but not independently proven beyond the two reported observations.
