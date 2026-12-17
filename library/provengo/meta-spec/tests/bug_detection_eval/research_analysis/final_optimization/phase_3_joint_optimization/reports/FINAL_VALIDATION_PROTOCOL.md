# Final Independent Validation Protocol (not run this phase)

## Why this is needed

Every result in this phase (and in Phases 1/2/4/5 before it) was produced on the same 11 pools,
repeatedly reused across every experiment. No number anywhere in this research line has yet been
checked against data that was not already looked at while choosing what to test. This protocol
defines, before any such data exists, what "independent" would mean here.

## Frozen configuration (do not change after seeing results)

- **Ranking function**: `hy3ProfileALogRankingFunction`, Approach A, native 50/50 weight (the
  shortlist's leading configuration) -- decided now, not after seeing the validation outcome.
- **Feature set**: 5 original `STATE_FEATURES`, unchanged.
- **CTD**: current full 26-unit universe, unchanged (the Reduced-CTD variant is a *separate*,
  explicitly-labeled follow-up track, never mixed into this primary validation run).
- **Ensemble size**: 5.
- **Tie-breaking**: deterministic lowest-lexicographic-index.
- **Fault inventory**: the 9 faults with any real applicability on natural traces observed so far
  (B1, F1, F2, F3, F4, F5, F6, C3, B2) -- **excluding C1**, which has shown `NOT_APPLICABLE` on
  every one of 251+ ensembles examined across all phases to date; including it would only ever
  contribute a constant `NOT_APPLICABLE` and dilute the applicable-rate denominator for no
  information. (If a future phase finds a natural trigger for C1, it re-enters the inventory with
  that finding documented, not silently.)
- **Random baseline**: included, same pools, same budget, for comparison (per every prior phase's
  practice).

## Candidate pools

**Must be newly generated, independent-seed pools that no prior phase has touched for any
purpose** -- not a re-split of the existing 11, not a pool used during this phase's weight-grid or
Experiment-A tuning. Target **at least 15, ideally 20-30** independent pools (enough for the
sign/Wilcoxon tests that were explicitly not run this phase to become meaningful). Record
generation seed, command, and trace-hash per pool, per every prior phase's established discipline.

## Statistical plan (decided now, not after seeing data)

- **Primary metric**: distinct faults detected per selected ensemble, pool as the paired unit.
- **Primary test**: Wilcoxon signed-rank test, hy3-Approach-A vs. random baseline, two-sided,
  alpha=0.05, on the frozen candidate pools only.
- **Secondary**: same test, hy3 vs. hy2 (not expected to differ much, per this phase's n=11
  finding, but worth checking at a sample size that could actually detect a real small effect).
- **Stopping rule**: fixed at the pre-registered N pools above; no early stopping on a favorable
  interim result, no extending the sample if the result is unfavorable.
- **Multiple comparisons**: 2 primary pairwise tests declared above; no additional ad hoc
  comparisons to be added after seeing the data without flagging them as exploratory.

## What would change the recommendation

If hy3-Approach-A does not beat random at the pre-registered alpha on fresh pools, that is a valid
and reportable outcome -- the correct conclusion would be that this research line's entire
ranking-function comparison has been tuned to idiosyncrasies of the original 11 pools, not a
reason to quietly rerun with a different formula until something clears the bar.
