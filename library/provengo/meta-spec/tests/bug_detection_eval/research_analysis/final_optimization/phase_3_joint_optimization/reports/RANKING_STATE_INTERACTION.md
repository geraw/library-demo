# Experiment A: Ranking Function x State Feature Interaction

**Scope**: `hy3ProfileALogRankingFunction` and `hy2ProfileBLinearRankingFunction` (Phase 2's two
retained primary candidates), each under Approaches A (5 original features) / B (2 new features
only) / C (combined 7), on all 11 existing pools (`v4_pool_0/1/2`, `v5_pool_0..7`). Ensemble size 5,
exhaustive enumeration (all `C(10,5)=252` combos per pool), deterministic lowest-lexicographic
tie-break. **These are development/model-selection pools reused from Phases 4/5 -- not independent
validation data** (see `FINAL_VALIDATION_PROTOCOL.md` for what independent validation would need).

Real fault-detection data for every one of the 66 (pool, function, approach) selections was
obtained with **zero new SUT replay** -- every selected ensemble happened to coincide with one
already replayed in Phase 2 or Phase 4/5's cache (verified by exact pool+index match, not assumed;
see `src/build_global_reuse_index.py`). This is itself informative: it confirms how concentrated
the "good" ensembles are across this pool set, consistent with the heavy score-saturation already
documented in `ranking_framework_v3/v4`.

hy3's reimplementation for B/C reuses Phase 5's `select_ensemble_hy3.py` unmodified (already
validated against the real CLI, score 96.854 at `[0,2,6,7,8]` on the dev pool). hy2's equivalent
(`select_ensemble_hy2.py`) is new this phase, validated this phase against the real, unmodified
`hy2ProfileBLinearRankingFunction` called directly via vm sandbox on the same dev pool: exact match,
score 84.4 at `[0,2,6,7,8]` (see `tests/test_select_ensemble_hy2.py`, 4/4 pass).

## Results (distinct faults detected per selected ensemble)

| Pool | hy2-A | hy2-B | hy2-C | hy3-A | hy3-B | hy3-C |
|---|---:|---:|---:|---:|---:|---:|
| v4_pool_0 | 4 | 3 | 4 | 4 | 3 | 4 |
| v4_pool_1 | 3 | 3 | 3 | 3 | 3 | 3 |
| v4_pool_2 | 4 | 5 | 4 | 5 | 5 | 5 |
| v5_pool_0 | 3 | 3 | 3 | 3 | 3 | 3 |
| v5_pool_1 | 3 | 3 | 3 | 3 | 3 | 3 |
| v5_pool_2 | 4 | 4 | 4 | 4 | 4 | 4 |
| v5_pool_3 | 4 | 3 | 4 | 4 | 3 | 4 |
| v5_pool_4 | 2 | 3 | 2 | 2 | 3 | 2 |
| v5_pool_5 | 4 | 3 | 4 | 4 | 3 | 4 |
| v5_pool_6 | 4 | 4 | 4 | 4 | 4 | 4 |
| v5_pool_7 | 6 | 6 | 6 | 6 | 6 | 6 |
| **Mean** | **3.727** | 3.636 | **3.727** | **3.818** | 3.636 | **3.818** |

## Findings

1. **A and C are selection-identical on all 11/11 pools, for both functions.** Not just
   score-identical -- the exact same 5 trace indices get selected whether the new 2 features are
   present alongside the originals or not. **CONFIRMED** on this pool set. Combining the new
   features with the originals therefore has **zero observed effect** here, for either ranking
   formula -- a clean, direct re-confirmation (now under 2 different formulas, not just one) of
   Phase 1's n=8 null result, extended to n=11 and to a formula (hy2/hy3) that wasn't tested there.

2. **B (new-features-only) is consistently weaker, never better on net.** hy2: 2 wins / 6 ties / 3
   losses vs. A (mean diff -0.091). hy3: 1 win / 7 ties / 3 losses vs. A (mean diff -0.182). Driven
   by severe discrimination loss (see `RANKING_FEATURE_INTERACTION_RESULTS.md`-equivalent note
   below): on `v4_pool_0`, Approach B produces **90 exact ties** at the top score (vs. 1 for A/C),
   because only 2 rare features barely distinguish 252 candidate ensembles, so the deterministic
   tie-break effectively degenerates toward an arbitrary low-index default.

3. **hy3 never loses to hy2 under Approach A**: 1 win / 10 ties / 0 losses across the 11 pools.
   Consistent with Phase 2's finding that hy3 was the single strongest tested function.

## Answering RQ1 directly

**RQ1: Does the relative performance of Ranking Functions depend on the selected State Feature
configuration?** On this evidence: **no, not in a way that reverses any qualitative conclusion.**
Both hy2 and hy3 show the *same* pattern (A=C exactly, B strictly weaker on net) despite using
different damping (linear vs. log) and different importance profiles (B vs. A). This is a genuine,
if modest, piece of evidence that the Phase-1/Phase-5 "replacing originals with new-only is risky"
finding **generalizes across ranking formulas**, not just the one formula (mink5) it was originally
observed under. **PRELIMINARY** (n=11 pools, 2 functions, still development data).
