# Ensemble Size Research — Questions and Controlled Design

## 1. What existing data already shows about size 3 vs. 5

`ranking_pilot_3fault` ran both sizes under otherwise identical protocol. Re-reading its own
numbers (`RANKING_FUNCTION_AUDIT.md` §4, `FAULT_DETECTION_EXPERIMENT_AUDIT.md` tables):

- Detection rates were higher at size 5 than size 3 in 3 of 4 track/fault combinations
  (`RANKING_PILOT_3FAULT_REPORT.md` §7) — unsurprising (more traces, more chances to hit a
  precondition), but the one exception (F1, Fault-Relevant track: 11/33 at size 3 vs. 32/33 at
  size 5) is a large, pool-concentrated swing (`track2_size3_pool1`/`pool3` specifically), not a
  smooth monotonic trend. **CONFIRMED pattern exists; CONFIRMED it is not pool-independent; root
  cause UNKNOWN** (the source report itself flags this as needing a closer look, not yet
  explained).
- `mink5RankingFunction`'s own formula is **declared, in its own source comment, to only behave as
  designed at ensemble size ≥ 5** (`RANKING_FUNCTION_AUDIT.md` §1) — this is a real,
  size-dependent property of one specific function's formula, not a generic size effect across
  all 8.

## 2. Is a single best function likely to differ by size?

**HYPOTHESIS, well-motivated but untested directly.** `mink5`'s documented degradation below size
5 is concrete evidence that *at least one* function's effective behavior is size-dependent by
construction. Whether this changes which function ranks best (not just how well `mink5`
specifically performs) has not been measured — no existing report compares function *rankings*
(as opposed to each function's own score) across sizes using the same pools.

## 3. Proposed controlled design (not run — design only, per brief's Part 7 instruction)

- **Independent variable 1**: ranking function (8 levels, including production).
- **Independent variable 2**: ensemble size (3 levels: 3, 5, 10).
- **Held fixed**: same pool per (function × size) comparison cell — i.e., every function at every
  size draws from the *same* set of independently-generated pools, so size and pool-identity are
  not confounded.
- **Separating formula effect from size effect**: for each pool, compute each function's score on
  *all* candidate ensembles of a given size (exhaustive enumeration where feasible, as
  `ranking_eval_post_fuzzing` already did at `C(10,5)=252`; at size 3 from a 10-trace pool,
  `C(10,3)=120`, also exhaustively enumerable; at size 10 from exactly a 10-trace pool there is
  only 1 ensemble, so size 10 requires a larger pool, e.g. 15-20 traces, to leave any selection
  problem at all). Comparing the *exhaustive distribution* per function per size (not just the
  genetic optimizer's single pick) isolates formula behavior from optimizer/search effects, which
  is exactly the distinction `ranking_eval_post_fuzzing`'s correction made necessary.
- **Measurements**: per-size, per-function distribution of scores (mean/max/percentile rank of the
  genetic optimizer's actual pick within that distribution); per-size fault-detection rate (where
  oracles are generically applicable: currently only B1/F1/F6).
- **Success criterion for "is a size-independent function a reasonable objective"**: if the
  *relative ranking* of the 8 functions by fault-detection correlation (not raw score) is stable
  across sizes 3/5/10, a size-independent choice is supportable. If the ranking reorders between
  sizes, the research question shifts to "which size is this testing campaign actually going to
  use in practice" rather than "which function is universally best."

## 4. Why size 10 specifically needs a larger pool

A pool of exactly 10 traces offers only one possible size-10 ensemble (all of them) — no selection
problem exists, so no ranking function can be exercised at all. This is a straightforward
corollary of the pool/ensemble-size relationship already used correctly elsewhere in this program
(e.g. `ranking_eval_post_fuzzing`'s choice of 10-trace pools specifically to make `C(10,5)=252`
exhaustively enumerable) — not a new analytical claim, but worth stating explicitly since the
brief names size 10 as a level to consider and no existing report has actually tested it.

## 5. Recommendation

Treat ensemble-size sensitivity as a **first-class independent variable in the next confirmatory
experiment** (see `NEXT_EXPERIMENT_PROTOCOL.md`) rather than fixing size at 5 by convention (the
current production default). The existing size-3-vs-5 data is suggestive but too thin (3 pools,
one unexplained anomaly) to settle whether a size-independent ranking function is achievable.
