# Frozen Experimental Protocol (Phase 5)

Machine-readable version: `data/frozen_config.json`, written and frozen before any pool was
generated. This document is its human-readable companion.

## What is held fixed across Approach A/B/C, for both ranking functions

| Held fixed | Value |
|---|---|
| Ensemble size | 5 |
| CTD definitions/weighting | real, unmodified `ensemble-code.js` CTD computation — verified identical across A/B/C, see `PHASE_4_METHODOLOGICAL_VERIFICATION.md` §3.1 |
| Optimizer | exhaustive enumeration, `C(10,5)=252` combinations per pool |
| Tie-breaking policy | deterministic: lowest lexicographic trace-index tuple among exact (1e-12) ties |
| Fault inventory | frozen 10-fault list: B1, F1, F6, F2, F5, F3, F4, C1, C3, B2 — re-verified against source this phase, §3.4 |
| Replay/oracle semantics | Phase 2/3's adapters, unmodified, identical fault-id list every run |

**The only thing that varies between A/B/C is which state features feed the state term.**

## Two ranking functions, chosen for mathematical distinctness (brief section 8)

1. **Primary: `mink5RankingFunction`** (unchanged from Phase 4) — MIN-k hard-capped credit,
   unweighted average over whichever feature list is given.
2. **Secondary (exploratory subset only): `hy3ProfileALogRankingFunction`** — log-damped credit
   (no hard cap), importance-weighted by a fixed per-feature profile. See
   `select_ensemble_hy3.py`'s module docstring for the full justification and the disclosed
   profile-extension judgment call (new features get the mean weight of the original profile,
   2.2, frozen before any outcome).

Both reimplementations are validated against the real `provengo ensemble` CLI on the shared
development pool (`real_fault_detection_sprint/data/fresh_pool.json`, size 5, Approach A only —
the only approach with a real production formula to check against):

| Function | CLI logged score | Reimplementation score | Match |
|---|---|---|---|
| `mink5RankingFunction` | 92.000 | 92.000000 | exact (Phase 4) |
| `hy3ProfileALogRankingFunction` | 96.854 | 96.854002 | exact, same selected indices `[0,2,6,7,8]` (this phase) |

## Pool generation

- 8 fresh, independent 10-trace pools (`pool_0.json` … `pool_7.json`), generated via
  `provengo.bat --batch-mode sample --overwrite --size 10 --max-length 80 -o <path> .`, model
  revision `b1bf56f`, no `--seed` flag exists in this CLI version.
- Scope was revised upward from an initial plan of 5 to 8 pools, decided *before* any selection
  or replay step ran on any pool (i.e., before any outcome was observed) — see
  `INDEPENDENT_POOL_GENERATION.md` for the timing evidence behind that revision.
- Still below the brief's suggested 10-15, disclosed honestly: the bottleneck is real SUT replay
  (3 approaches × ~90-150s each), not pool generation (which turned out to run in ~20s/pool this
  session, much cheaper than Phase 4's ~340s/pool — machine/load variance, not a methodology
  change).
- Second-ranking-function cross-check subset: **pools 0, 1, 2** — predefined before any Phase 5
  pool was generated (brief section 8's explicit fallback: "predefine a smaller matched subset of
  pools before inspecting outcomes and label it exploratory").
- No pool was filtered, regenerated, or selected based on whether it activates a feature or
  detects a fault.

## Statistical plan (frozen before outcomes)

- Unit of analysis: the **pool** (paired across A/B/C within each pool).
- Primary comparison: C vs. A, across all 8 pools.
- Secondary comparisons: B vs. A (8 pools); C vs. B (8 pools); feature-config effect under
  `hy3ProfileALog` (3-pool exploratory subset only).
- Metrics: raw distinct-fault count per ensemble (primary), applicability-adjusted detection rate
  (secondary, reported separately per Phase 4's own warning that these can diverge).
- n=8 (primary) / n=3 (secondary subset) are both disclosed as small; no formal significance test
  is claimed without justification — see `STATISTICAL_ANALYSIS.md`.
