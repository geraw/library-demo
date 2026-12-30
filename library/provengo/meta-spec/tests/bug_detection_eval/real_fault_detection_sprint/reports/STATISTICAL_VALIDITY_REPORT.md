# Statistical Validity Report

This sprint is **exploratory, not confirmatory**. No result below should be read as establishing
that any ranking method or feature configuration is "better" in a general or statistically
significant sense. This report exists specifically to prevent that misreading.

## Sample sizes, stated plainly

- **1 fresh candidate pool, 10 traces.** Not 3 independently generated pools per (track, size)
  cell as the prior 3-fault pilot used — this sprint's time budget allowed for one pool, matching
  the brief's own "reduce the pool transparently" instruction rather than silently reusing old
  pools or pretending a larger campaign ran.
- **22 natural-track candidate ensembles** (8 ranking methods + 3 random seeds, × sizes 3 and 5).
- **3 faults generically evaluable** (B1, F1, F6) against those 22 ensembles — the other 9
  validated faults are NOT_EVALUATED on this track (see `FAULT_ORACLE_APPLICABILITY.md`); they
  are not folded into any method's score as misses.
- **12 faults in the diagnostic track**, each with exactly 1 fixed sequence, cited from a prior
  execution rather than freshly re-run this sprint (disclosed in `INFRASTRUCTURE_REUSE_REPORT.md`).

None of these numbers supports a confidence interval that would be worth reporting as anything
other than "wide." Where `RANKING_COMPARISON_REPORT.md`/`REAL_FAULT_DETECTION_RESULTS.md` state a
difference between methods, treat it as a single-pool observation, not a general claim — the
historical 132-candidate pilot (`RANKING_PILOT_3FAULT_REPORT.md`) remains the much larger (if
still exploratory) evidence base for any claim about ranking-method behavior in general; this
sprint's contribution is a second, independent, much smaller data point plus the 2 new features,
not a replacement for that pilot.

## Known sources of bias/limitation, disclosed

1. **Single pool.** Every ensemble in the natural track was drawn from the same 10 traces. Any
   two methods that happen to select overlapping traces will show correlated results — this is
   not independent evidence of agreement, it is the same underlying data.
2. **`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` is 0/10 on this specific pool** (see
   `FEATURE_VALIDATION_REPORT.md` §5). Any coverage comparison involving Configuration B or D on
   this pool is measuring a feature with literally zero variance here — not a general property
   of the feature (the historical 132-candidate corpus found it present in 31.8% of candidates),
   but a property of this one small sample. Reported, not hidden.
3. **Unequal applicable-evaluation counts across tracks.** If the diagnostic track reports 12/12
   faults "validated" while the natural track reports only 3/12 "evaluated" for the same
   candidates, this is NOT evidence that natural candidates are worse at finding faults — it
   reflects that 9 of those 12 have no generic detector yet, so they were never checked against
   natural candidates at all (NOT_EVALUATED, never counted as a miss).
4. **No claim of ranking-function superiority from this sprint's data alone.** Where
   `combinedCoverageFunctionV3`, `ws1BalancedRankingFunction`, and others tie on this pool
   (observed: identical rank 100.000 for several methods at size 3 — see
   `RANKING_COMPARISON_REPORT.md`), this is consistent with, not independent confirmation of, the
   historical finding that `combinedCoverageFunctionV3` and `ws1BalancedRankingFunction` are
   mathematically identical on the 132-candidate corpus (`research_analysis/ADVISOR_SUMMARY_HEBREW.md`).
5. **The diagnostic track's 12 faults were also used to develop and validate the oracle logic
   itself** (full disclosure carried over from `ORACLE_VALIDATION_REPORT.md` and the Hebrew
   advisor summary) — they are not independent held-out evidence of oracle correctness, only of
   infrastructure reproducibility.
6. **Formulas were fixed before any fault outcome was observed.** The 4 experimental ranking
   alternatives (`src/experimental_ranking_functions.js`) were written and reviewed before Phase F
   produced any detection result, and were not adjusted afterward. This is stated here as a
   process fact, checkable against file modification order in `logs/`, not merely asserted.

## What would be needed before any claim here could be called confirmatory

A pre-registered, much larger pool count (the historical pilot's own 3-pools-per-cell design is
a reasonable reference point), a fault set with generic detectors for more than 3 of the 12
validated faults, and — ideally — an external, held-out SUT variant not used to build the
oracles themselves. None of that was attempted or claimed to have been attempted here.
