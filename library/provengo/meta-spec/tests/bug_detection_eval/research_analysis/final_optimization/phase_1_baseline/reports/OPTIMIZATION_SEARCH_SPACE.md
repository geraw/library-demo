# Optimization Search Space (planning only — nothing in this document is implemented yet)

## Dimension 1: State Feature configuration

- Original 5 (Approach A) — reference.
- Validated New 2 (Approach B) — CONFIRMED null-to-negative vs A on independent data (Phase 5).
- Combined 7 (Approach C) — CONFIRMED null vs A on independent data (Phase 5). **Not currently a
  promising direction to keep pushing on with the existing 2 new features at ensemble size 5.**
- Equal-cardinality 5-vs-5 subset — explicitly judged infeasible without either (a) a third
  validated new feature (doesn't exist) or (b) an outcome-adjacent drop-2-of-5 rule (Phase 5
  declined this for good reason — see `FEATURE_CARDINALITY_ANALYSIS.md` in v5). Still blocked.
- Additional feature discovery beyond the original 10 candidates — never attempted. **UNKNOWN**
  potential; the brief's own candidate categories (loan/hold cross-interactions, multi-book,
  temporal dependencies) have not been systematically explored since the first discovery pass.

## Dimension 2: CTD configuration

Not implemented in any alternative form yet. Current CTD (26-unit, real but with an estimated
effective size closer to 4-5 units per the Phase 2 audit) is held fixed and known-uncorrelated
with the state-feature dimension (CONFIRMED, this phase). Alternatives (reduced sets, alternative
weighting, frequency-sensitive, redundancy-aware scoring) remain HYPOTHESIS only.

## Dimension 3: Ranking function

8 functions exist; only 1 (`mink5`) has been run through the full fault-detection pipeline with a
real independent sample (n=8), and 1 more (`hy3ProfileALog`) only on a 3-pool exploratory subset
that happened to select identically to `mink5` throughout. **6 of 8 functions have zero
fault-detection evidence.** This is the single largest unexplored dimension in the entire search
space, not state features.

## Dimension 4: Parameters (weights, MIN-k thresholds, normalization, tie-breaking)

- Tie-breaking: CONFIRMED to matter for actual detected-fault sets (Phase 3's finding that two
  exact-tied-score ensembles detected different fault sets). A neutral deterministic policy is
  now in place and was held fixed through Phase 4/5 — not yet compared against the seeded-random
  or diversity-secondary alternatives on real fault outcomes.
- State/CTD weight (currently fixed at 0.5/0.5 or profile-specific ratios per function) — never
  varied experimentally.
- MIN-k threshold (2, 3, 5 exist as separate named functions, not a tunable parameter within one
  function) — never compared against each other on real fault detection.

## Dimension 5: Ensemble size

3 (stability only, no fault replay), 5 (the only size with real A/B/C fault-detection data), 10
(flagged degenerate for a 10-trace pool — `C(10,10)=1`, no selection problem exists; needs a
20+-trace pool to be meaningful). **Size 5 is, right now, the only size this research program has
any real fault-detection evidence for.**

## Feasibility notes carried forward from Phase 5's own `ENSEMBLE_SIZE_EXPERIMENT_PLAN.md`

Real SUT replay, not pool generation or selection, is the actual computational bottleneck
(~90-150s per approach-evaluation, confirmed empirically across both Phase 4 and 5). Any
multi-dimension search (e.g. 8 functions × 3 feature-configs × 3 sizes × N pools) must budget
against this, not against pool-generation cost. At ~100s/evaluation, a modest 8×3×2×5 = 240-point
grid would cost ~6.7 hours of real replay alone — infeasible in one sitting; any Phase 2 design
must pick a small, deliberately prioritized subset of this space, not attempt the full grid.

## Multi-objective framing (brief section 8)

A single arbitrary weighted score combining primary (distinct faults detected) and secondary
(discrimination, stability, cost) metrics was considered and rejected for the baseline itself —
the data gathered so far (H4, confirmed twice) already shows discrimination and detection can
diverge, so collapsing them into one number would hide exactly the distinction this program has
spent two phases establishing. **Recommendation**: keep distinct-faults-detected as the sole
primary metric for any ranking decision; report the others as diagnostics, not combine them.
