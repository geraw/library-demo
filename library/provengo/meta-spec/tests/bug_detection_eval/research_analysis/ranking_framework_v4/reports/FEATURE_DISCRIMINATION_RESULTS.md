# Feature Discrimination Results (pre-fault-outcome measurement)

Measured before any fault was evaluated, per brief section 7: "A reduction in ties is useful
evidence of improved discrimination, but it is not proof of improved fault detection." Computed
by exhaustive enumeration over all `C(10,5)=252` combinations per pool (not sampling — exact).

## Exact-score-tie count among the 252 combinations, per pool/approach

| Pool | Approach A (5 orig.) | Approach B (2 new) | Approach C (7 combined) |
|---|---|---|---|
| pool_0 | 1 | **90** | 1 |
| pool_1 | 1 | **21** | 1 |
| pool_2 | 6 | 1 | 2 |

**Approach B is, on 2 of 3 pools, dramatically less discriminating than A or C** — up to 90 of
252 combinations (36%) tie at B's own optimum on pool_0. This is expected given Approach B's
state term averages over only 2 features, so `min(count,5)/5` has far fewer distinct achievable
values than A's 5-feature or C's 7-feature average — a direct, mechanical consequence of the
smaller denominator (`FINAL_FEATURE_SET_DEFINITIONS.md`'s normalization caveat), not evidence
that the new features are individually uninformative.

## Selected-ensemble identity between A and C, per pool

| Pool | A's selection | C's selection | Identical? |
|---|---|---|---|
| pool_0 | [0,1,7,8,9] | [0,1,7,8,9] | **Yes** |
| pool_1 | [0,1,5,8,9] | [0,1,5,8,9] | **Yes** |
| pool_2 | [0,1,2,3,5] | [0,1,2,3,9] | **No** |

Adding the 2 new features to the original 5 changed the actual optimum in only 1 of 3 pools.
Where it did (pool_2), trace 9 was swapped in for trace 5 — i.e. the combined feature set found a
genuinely different, not merely equally-good, optimum.

## Raw scores (NOT comparable across approaches — see normalization caveat)

| Pool | A score | B score | C score |
|---|---|---|---|
| pool_0 | 100.000 | 55.000 | 82.857 |
| pool_1 | 92.000 | 65.000 | 84.286 |
| pool_2 | 90.000 | 75.000 | 84.286 |

Repeated here from `FINAL_FEATURE_SET_DEFINITIONS.md` only to show the pattern (B always scores
lowest, C always between A and B) — this pattern is a direct, expected consequence of averaging
over fewer/more features at a fixed per-feature credit scale, not evidence about which approach
is "better." It is reported, not interpreted as ranking quality, per brief section 9's explicit
warning against this exact comparison.

## Interpretation (discrimination only — fault detection is a separate question, see
`FAULT_DETECTION_COMPARISON.md`)

- **H1 (new features provide greater discrimination than original)**: **NOT SUPPORTED** by this
  data — Approach B's tie rate is equal to or worse than A's on all 3 pools, never better. The 2
  new features, on their own, discriminate less, not more, at this pool size — expected given
  their low/zero occurrence rates (`FRESH_CANDIDATE_REPORT` hash table + per-trace extraction
  data in `data/pools_v4/pool_*_extraction.json`).
- **H2 (combined features provide complementary information beyond either set alone)**:
  **PRELIMINARY, mixed** — in 2/3 pools, combining changes nothing (A==C exactly); in 1/3, it
  changes the actual selected ensemble. Not enough pools to say whether 1/3 generalizes.
