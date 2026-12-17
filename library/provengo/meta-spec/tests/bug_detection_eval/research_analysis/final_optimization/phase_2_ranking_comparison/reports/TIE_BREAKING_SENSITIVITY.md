# Tie-Breaking Sensitivity at Ensemble Size 5

## Does the size-3 saturation problem persist at size 5?

**No — not uniformly.** Phase 3/4 established that at ensemble size 3, all 8 functions tie on
every repeated optimizer run (100% saturated). At size 5, exhaustive enumeration over all
C(10,5)=252 combinations on all 11 existing pools shows the problem is now **specific to one
function family**, not universal:

| Family | Functions | Mean exact ties / 252 | Mean % saturated |
|---|---|---:|---:|
| Union (binary presence) | `combinedCoverageFunctionV3`, `ws1BalancedRankingFunction`, `iw2ProfileBRankingFunction` | 204.0 | 81.0% |
| MIN-k (partial, k<ensemble size) | `mink2RankingFunction`, `mink3RankingFunction` | 113.5 / 37.5 | 45.0% / 14.9% |
| MIN-k (unanimous, k=5) / Frequency | `mink5RankingFunction`, `hy2ProfileBLinearRankingFunction`, `hy3ProfileALogRankingFunction` | 1.3–1.9 | 0.5–0.8% |

See `RANKING_FUNCTION_MATHEMATICAL_ANALYSIS.md` for why (binary presence saturates on a
10-trace/5-feature corpus; capped or continuous frequency terms do not). **CONFIRMED**, n=11
pools, full enumeration (not estimated from samples).

## Size of the optimal-score equivalence class — per-pool detail

See `data/selections/<pool>/summary.json` for every pool's exact tie count per function (already
produced this phase, `src/select_all_functions.js`). Range across pools: union family 116–244
ties; mink5/hy2/hy3 1–6 ties. The union family's equivalence class is never smaller than 46% of
the entire search space on any of the 11 pools tested — this is not an occasional artifact of one
unusual pool.

## Does tie-breaking within the union family's huge equivalence class actually change fault detection?

Yes — directly measured, not inferred. On `v4_pool_0`, the union family's 244-way tied-optimal
class includes at least two concretely replayed members with different real detection outcomes:

| Ensemble (trace indices) | Who selects it under our frozen deterministic tie-break | Real replay result | Distinct faults detected |
|---|---|---|---:|
| `[0,1,2,3,4]` | `combinedCoverageFunctionV3`, `ws1Balanced`, `iw2ProfileB` (lexicographically-first tied combo) | {C3, F1, F5} | 3 |
| `[0,1,7,8,9]` | `mink5`, `hy2ProfileBLinear`, `hy3ProfileALog` (their own, far smaller equivalence class) | {C3, F1, F5, **F6**} | 4 |

Both ensembles score the identical `100.000000` under `combinedCoverageFunctionV3`'s own formula
(verified: `[0,1,7,8,9]` is one of the 244 members of that function's own tied-optimal class on
this pool, not merely close to it) — meaning **a different, equally-"optimal" tie-break choice for
the exact same formula would have detected F6 as well**. This is concrete evidence, not a
hypothetical, that the union family's massive equivalence class is scientifically consequential:
which one of 244 mathematically-equal-scoring ensembles gets chosen is not a free parameter the
formula is indifferent to in terms of real fault detection outcomes.

mink3's ensemble on the same pool (`[0,1,2,3,7]`) also detected {C3, F1, F5} — 3 faults, matching
the union family's choice here rather than the frequency cluster's 4, illustrating that saturation
level alone does not simply rank-order fault detection (mink3's own equivalence class is much
smaller than the union family's, yet produced the same count on this one pool). See
`PRIMARY_RANKING_COMPARISON.md` for the complete cross-pool table.

## Frozen tie-breaking policy used throughout this phase

Deterministic, neutral: among exact float-equal (not rounded) ties, select the lexicographically
lowest trace-index combination. This never uses fault/oracle information (selection happens before
any replay). Documented in `src/select_all_functions.js`. No seeded-random secondary analysis was
run this phase (out of the pre-registered replay budget) — flagged as remaining work in
`PHASE_3_STATE_OPTIMIZATION_PROTOCOL.md`... *(see note: this phase's own next-phase protocol
report, filename kept consistent with the brief's deliverable #10 `PHASE_3_STATE_OPTIMIZATION_PROTOCOL.md`)*.

## Distinguishing four separate things (per the brief's section 11 instruction)

1. **Mathematical objective quality**: the union family's formula is not "wrong" — it correctly
   computes a well-defined coverage fraction. Its weakness is that this fraction saturates for
   most of the search space on this corpus, not that the formula itself is flawed.
2. **Optimizer search quality**: not applicable here — this phase used exhaustive enumeration, not
   Provengo's own optimizer, specifically to remove search-quality as a variable (Phase 3's own
   prior finding that the real optimizer's own RNG tie-breaking is itself a confound).
3. **Tie-breaking effects**: demonstrated directly above — concretely changes which faults are
   detected, for the exact same formula, among exactly-tied scores.
4. **Actual fault-detection effectiveness**: see `PRIMARY_RANKING_COMPARISON.md` — a separate
   question from saturation level, since mink3's small equivalence class did not outperform the
   union family's enormous one on this particular pool.
