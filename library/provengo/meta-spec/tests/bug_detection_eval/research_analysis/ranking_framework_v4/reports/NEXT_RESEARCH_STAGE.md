# Next Research Stage

## Immediate, cheap next steps (no new infra)

1. **Expand from 3 to ~10 independent pools** using the exact same pipeline built this phase
   (`extract_pool_features.js` → `select_ensemble.py` → `evaluate_selected_ensemble.py` →
   `aggregate_results.py`). This phase's actual bottleneck was real SUT replay time (~90-100s per
   selected ensemble × 3 approaches × N pools), not pool generation (~1-2 min/pool) or
   selection (exhaustive search is sub-second at this pool size) — so widening N is a pure
   compute-time decision, not an engineering one. At the observed ~5 min/pool fully-loaded
   cost, 10 pools is roughly 50 minutes of unattended runtime.
2. **Repeat the comparison with a second, mathematically distinct ranking function**
   (`hy3ProfileALogRankingFunction` — log-damped frequency rather than MIN-k redundancy) on the
   SAME 3 (or expanded) pools, per brief section 6.1's "if computationally feasible." This tests
   whether the A/B/C pattern observed this phase (B discriminates worse, A≈C in 2/3 pools) is a
   property of the feature sets themselves or an artifact of mink5's specific MIN-k shape.
3. **Re-run with Approach A/C's observed B2/B3/B4-B6 gap as a tracked, not forgotten, backlog
   item** — this phase intentionally did not touch it (brief section 13), but every pool run this
   phase shows B2/C1 permanently `NOT_APPLICABLE`, meaning 6 of the 10 oracle-validated faults
   contributed zero information to this entire comparison. Widening the applicable fault set
   (B4-B6 integration, in particular — Phase 3 found these DO activate on their own trigger, just
   aren't wired into the generic pipeline) would meaningfully strengthen any future version of
   this exact experiment, more than adding more pools would.

## A structural question this phase surfaced but did not resolve

Every one of the 8 ranking functions ties on literally every repeat at ensemble size 3
(`PHASE_4_READINESS.md` §3.1, now with full 7-function + production coverage). This phase worked
around that by using exhaustive search with a frozen tie-break instead of the real optimizer — a
valid methodological choice for isolating the feature-set effect, but it means **this phase's
A/B/C comparison has not yet been run through the actual `provengo ensemble` CLI path at all**.
Before any of this phase's findings could inform a change to the *production* ranking function or
its CLI usage, the same comparison should be re-run via the real optimizer with Strategy B
(deterministic tie-break, already implemented in `ranking_framework_v3/src/tie_breaking.py`)
substituted for its default RNG-driven tie-break, to confirm the exhaustive-search results and the
GeneticOptimizer's real-world results agree.

## What NOT to do yet (brief section 13, still binding)

- Do not expand to ensemble size 10 — `ENSEMBLE_SIZE_READINESS.md` (Phase 3) already found the
  10-trace pool degenerates at that size.
- Do not add more new ranking formulas before the above repeated-run / second-function check is
  done — another formula on an unresolved tie-breaking question adds noise, not evidence.
- Do not reopen the other 8 unvalidated state-feature candidates until the validated 2 have been
  tested at a larger N — there is no evidence yet that a bigger feature catalog would move any of
  this phase's conclusions.
