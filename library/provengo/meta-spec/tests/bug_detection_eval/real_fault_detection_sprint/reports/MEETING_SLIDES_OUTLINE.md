# Meeting Slides Outline (5–7 slides)

## Slide 1 — Research objective
Does richer State Coverage (2 new features) and better ranking selection find more REAL faults
than the existing approach and random selection, under a fixed test budget? Not optimizing
coverage scores for their own sake — optimizing for actual fault detection.

## Slide 2 — Existing coverage limitations (recap, grounded in prior work)
- 5 existing State Features are 97.7–100% saturated on the 132-candidate historical corpus.
- 20/26 CTD units present in literally every candidate.
- `combinedCoverageFunctionV3` (production) and `ws1BalancedRankingFunction` are mathematically
  identical on that corpus.
- Only 3 of 12 validated faults (B1, F1, F6) have a generic detector that works on arbitrary
  candidates; B1 was never detected (0/132).

## Slide 3 — Two new State Features, validated this sprint
- `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` (strongest historical phi=0.463, but 0% on this
  sprint's fresh 10-trace pool — disclosed, not smoothed over).
- `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` — a real correctness bug found and fixed in this
  sprint's own implementation (see `FEATURE_VALIDATION_REPORT.md`) before any performance claim
  was made.
- 15/15 unit tests pass, including the explicit "rejected request ≠ state change" regression
  guard the brief required.

## Slide 4 — Experimental setup, this sprint
- 1 fresh, independently-generated 10-trace pool (hashes recorded, 36s generation).
- 8 ranking methods (7 research + production) + 4 new experimental alternatives + random
  baseline, sizes 3 and 5, identical pool and budget for every method.
- 4 feature configurations (A: original 5, B/C: +1 new feature each, D: both).

## Slide 5 — Actual fault-detection results
- B1: 0/22 (never detected, any method) — matches historical 0/132.
- F1 & F6: 7 of 8 ranking methods detected BOTH, at both sizes (14/14 cells).
- Production `combinedCoverageFunctionV3`: detected only F1 — tied random's best seed, missed F6.
- Random baseline: F6 never detected (0/6); F1 only in 1 of 3 seeds.
- Headline: ranking (research functions) clearly beats random here, but the function currently
  in production is the one exception that does not.

## Slide 6 — Interpretation and limitations
- n=10 pool, n=22 ensembles, 3 generically-evaluable faults — exploratory, not confirmatory.
- Null results are reported as null, not reframed as wins.
- The two tracks (natural-candidate vs. fixed-sequence diagnostic) are never mixed.

## Slide 7 — Next research direction
- Build generic, precondition-aware detectors for the other 9 validated faults (today only
  possible via fixed hand-crafted sequences) — the single highest-leverage next step, since it
  is what currently caps the natural-candidate track at 3/12 faults.
- Re-run the ranking comparison across multiple independently-generated pools (this sprint ran
  exactly one, for time-budget reasons) before treating any method's edge as more than anecdotal.
