# Phase 2 Experimental Protocol (final-optimization campaign)

## Research question

Which of the 7 mathematically-distinct research ranking functions (production
`combinedCoverageFunctionV3` treated as redundant with `ws1BalancedRankingFunction`, not an 8th
independent candidate) select ensembles that detect more real faults, under the exact original
five State Features and current CTD, at ensemble size 5 — and how much of any observed difference
is attributable to the formula itself versus tie-breaking among equally-scored candidates?

## Design

1. **Function inventory**: all 8 functions read directly from `ensemble-code.js` (unmodified) via
   a vm sandbox — see `src/select_all_functions.js`. No formula is reimplemented by hand; the real
   production code is called directly on real candidate sub-ensembles, so there is no
   "does-the-reimplementation-match" validation gap for these 7 (only Phase 4/5's separate Python
   reimplementation of `mink5` for the A/B/C feature-swap experiment carries that gap, and it was
   already validated in those phases).
2. **Candidate pools**: the existing 11 pools from Phase 4 (3) and Phase 5 (8) — explicitly
   **development/model-selection data**, per the brief's section 6 instruction, not fresh
   independent validation. No new pools were generated this phase.
3. **Selection**: exhaustive enumeration over all C(10,5)=252 combinations per pool per function
   (not Provengo's own optimizer — this removes optimizer-RNG tie-breaking as a confound, same
   rationale Phase 3/4 already established). Frozen deterministic tie-break: lowest lexicographic
   index-combination among exact (float-equal, not rounded) ties.
4. **Replay deduplication**: computed real selection-identity across all 8 functions × 11 pools
   (88 pairs) before any replay. This collapsed to 38 distinct (pool, ensemble) pairs needing
   replay at all, of which 11 were already covered by Phase 4/5's own prior `eval_A.json`/
   `eval_hy3_A.json` results (reused verbatim — identical ensemble ⇒ identical real replay
   outcome, not an approximation). See `data/reuse_index.json`.
5. **Replay budget**: of the 27 never-before-replayed (pool,ensemble) pairs, a subset of 14 was
   pre-registered for actual replay (all 3 Phase-4 pools' distinct ensembles + 3 of 8 Phase-5
   pools chosen for spread, before seeing any outcome) — see `data/replay_plan.json`. The other 13
   (Phase-5 pools 1, 2, 4, 5, 7's non-reused ensembles) are explicitly `NOT_EVALUATED` this phase.
   This is a disclosed, cost-driven subset, not an outcome-driven one, per the brief's explicit
   allowance when the full matrix exceeds budget.
6. **Replay mechanism**: Phase 4's `evaluate_ensemble_full` (ranking_framework_v4/src), imported
   unmodified — same frozen 10-fault inventory (B1,F1,F6,F2,F5,F3,F4,C1,C3,B2), same 6-status
   vocabulary (DETECTED/NOT_DETECTED/NOT_APPLICABLE/NOT_EVALUATED/REPLAY_ERROR/ORACLE_ERROR), same
   adapters, no new oracle infrastructure built this phase.
7. **Feature interaction (section 10)**: deferred this phase, disclosed as scope-limited rather
   than attempted and truncated — see `PHASE_3_STATE_OPTIMIZATION_PROTOCOL.md` for why and what is
   recommended next. The primary 7-function comparison (sections 8-9, the brief's core ask) and
   the tie-breaking analysis it depends on consumed the available replay budget; Phase 4/5's
   existing A/B/C null result for `mink5` remains the only feature-interaction evidence available,
   correctly attributed to those phases, not re-claimed as this phase's own finding.

## Controlled variables

Ensemble size (5), CTD definition/weighting (unchanged, confirmed independent in Phase 1), state
feature set (original 5 only — config "A"), fault inventory (frozen 10), replay/oracle semantics
(unchanged), tie-breaking policy (frozen deterministic rule, same for every function).

## Statistical unit

The pool. 11 pools total; 6 pools (v4_pool_0/1/2, v5_pool_0/3/6) have complete real
fault-detection data for every function group that occurs on them this phase; 5 pools
(v5_pool_1/2/4/5/7) have complete data only for whichever function-group's ensemble happened to
already be covered by Phase 4/5's prior replay (always the mink5/hy2/hy3 cluster — see
`PRIMARY_RANKING_COMPARISON.md`), with the union-family and mink2/mink3 groups left
`NOT_EVALUATED` on those 5 pools. This asymmetry is reported explicitly in the statistical
analysis rather than silently averaged over.
