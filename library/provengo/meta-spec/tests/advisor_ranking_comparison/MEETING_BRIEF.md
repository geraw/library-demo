# Meeting Brief - Ranking Function Research

## 1. Research Objective

Screen candidate ranking functions for Provengo's ensemble-selection mechanism, combining State
Coverage and CTD Parameter Coverage, to find a small set worth evaluating later against real bug
data (a separate, not-yet-done step owned by the mutation-testing track).

## 2. Current Implementation

- **5 State Features**: `LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`,
  `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`.
- **72 feasible CTD combinations** (symmetry-reduced parameter-class combinations across
  create/delete actions on users/books/loans/holds).
- Both reused unmodified by every ranking function below - no duplicated classification logic.

## 3. The 7 Ranking Strategies

| Function | Idea |
|---|---|
| `ws1BalancedRankingFunction` | 50/50 State+CTD baseline (matches production default) |
| `mink2RankingFunction` / `mink3` / `mink5` | State credit requires 2 / 3 / 5 traces to independently confirm a feature (redundancy threshold) |
| `iw2ProfileBRankingFunction` | Subjectively weights one feature (`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) higher |
| `hy2ProfileBLinearRankingFunction` / `hy3ProfileALogRankingFunction` | Combine per-feature trace frequency with importance weighting (linear vs. log-damped) |

## 4. Pilot + Robustness Summary

20 candidates were screened offline on 150 synthetic 5-trace ensembles (40 real traces). Main
finding: CTD coverage saturates quickly (low variance across ensembles) while State Coverage
varies widely - so simple linear/nonlinear combinations of the two collapse onto nearly
identical rankings. A robustness pass (3 ensemble sizes, 4 independent trace subsets) confirmed
this and also showed `NL2_harmonic` (not selected) and, more surprisingly, `IW2_profileB`'s
apparent independence were partly artifacts of mixing heterogeneous trace pools - documented
honestly rather than hidden. The 7 above were kept for genuine, size/subset-robust differences in
ranking behavior (not bug-detection evidence - we have none).

## 5. Results of the 24 Real Provengo Executions

3 repetitions x 8 functions (7 selected + production default), real `provengo sample`/`ensemble`
runs. Mean overlap between any two functions' selected ensembles: **2.76/5 traces** - genuinely
different selections, not cosmetic. CTD coverage stayed in a tight band (mean 73-77% per
function) regardless of which function ran; State Coverage varied far more (20-80% raw range).
Full tables: `main_results.csv`, `function_summary.csv`, `ensemble_overlap.csv`.

## 6. Three Key Research Findings

1. **Different ranking functions cause Provengo's real optimizer to select measurably different
   ensembles** (mean 2.76/5 overlap, only 2% identical) - the offline pilot conclusions hold up
   against the real tool.
2. **CTD coverage is comparatively insensitive to the ranking function used; State Coverage is
   highly sensitive** - prioritizing state does not come at a large, consistent CTD cost here.
3. **The genetic optimizer did not always beat random selection from the same pool** (19/24 real
   runs yes, 5/24 no) - now explained, not just observed (Section 8).

## 7. CLI Rank Investigation Findings

Investigated by decompiling the installed CLI (`Provengo.uber.jar`,
`testory/coverage/GeneticOptimizer*.class`, `testory/runmodes/EnsembleMode.class`) - not
speculation.

**Confirmed facts:**
- The genetic optimizer's fitness function genuinely calls the `--ranking-function`-specified
  function on every candidate during the search (`GeneticOptimizerHelper.lambda$fitness$0`
  calls `rankingFunction.rankTestSuite(subset)`, then scales by 10000 and truncates to an
  integer only because the genetics library (Jenetics) requires a `Comparable` fitness type -
  this scaling is internal to the search and not what gets printed).
- The console's printed `rank` is ALSO computed by calling the correct, user-specified function
  (`EnsembleMode.rankATestSuite`) - directly on the SAME final `TestPlan` object just returned by
  the optimizer and about to be written to `ensemble.json`. **It is not a different or
  default/fallback function, and not an intermediate candidate.**

**Leading hypothesis, not yet fully confirmed** (ran out of time to trace the final two
conversion steps): the console print and our own score, recomputed independently from the
written `ensemble.json`, still numerically disagree in a way that is not uniform in direction
(sometimes the console number is higher, sometimes lower). The most likely explanation is a
representational difference between the live in-memory ensemble object scored at print time and
the fully-resolved JSON we read afterward (e.g., RTV template placeholders like `@{BOOK3}`
possibly still unresolved at print time, which would change CTD classification). **This does not
appear to affect the optimization itself** - the search consistently uses one representation
throughout its run - only the two external-facing numbers (console log vs. our offline
recomputation) disagree. We treat our offline recomputation (on the real written file) as the
authoritative number throughout every report so far.

## 8. Optimizer Limitations

Checked against existing data plus the decompiled search parameters - no new experiments run:
- Same candidate pool and same ranking function were confirmed used by both the optimizer and
  the random baseline within each repetition (by construction of the experiment scripts).
- The genetic search uses an early-stopping convergence rule (`Limits.byFitnessConvergence`,
  confirmed in bytecode) on top of the 30-generation cap - it can stop well before using the full
  budget once the population plateaus.
- At this experiment's pool size (10 traces, `C(10,5)=252` possible 5-subsets), the 500-draw
  random baseline is **near-exhaustive** - it samples close to twice the entire search space by
  count. A small, heuristic genetic search is not guaranteed to beat a near-exhaustive random
  search at this tiny scale, independent of generation count. **This is the best-supported
  explanation for the 5/24 underperformance cases** - not necessarily "30 generations is too
  few" in isolation.

## 9. What Is Verified vs. Uncertain

**Verified**: 5 state features and 72 CTD units unchanged and correctly reused; all 7 functions
deterministic and byte-exact against the offline pilot formulas; optimizer and console both call
the correct, specified function; 24 real executions completed and cross-scored; CTD/State
coverage patterns reproduced with real Provengo runs, matching the offline pilot/robustness
conclusions.

**Uncertain**: the exact numeric gap between the console's printed rank and our own
recomputation (leading hypothesis above, not fully traced); whether a larger pool or different
generation budget would change the optimizer-vs-random picture; whether `IW2_profileB`'s
flagged instability (robustness report) would resolve with more independent trace pools.

## 10. Three Decisions for the Advisor

1. Accept the current 7-function shortlist as-is for the next (bug-detection) phase, or drop the
   flagged, least-robust `IW2_profileB` first?
2. Is it worth a short follow-up to fully trace the console-rank discrepancy (Section 7), or
   treat it as a known CLI quirk and move on, since it doesn't appear to affect optimization?
3. Before the bug-detection phase: rerun with a larger pool (so random-vs-optimizer is a fairer
   comparison) and more repetitions, or proceed directly to bug-detection evaluation with the
   current shortlist?
