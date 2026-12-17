# Regression test: subset_select.js full_five reproduces the real hy3ProfileALogRankingFunction

**Claim**: `subset_select.js`'s "full_five" configuration (all 5 original STATE_FEATURES, same as the
unmodified production formula) must select the exact same ensemble, score, and exact-tie count as
Phase 2's already-validated `select_all_functions.js` run (which calls `hy3ProfileALogRankingFunction`
directly, unmodified, via vm sandbox).

**Test**: compare `subset_select.js`'s full_five output on `v4_pool_0` against
`phase_2_ranking_comparison/data/selections/v4_pool_0/select_hy3ProfileALogRankingFunction.json`.

**Result**: PASS.

| | selected_indices | score | num_exact_ties |
|---|---|---|---|
| Phase 2 (real function, direct call) | [0,1,7,8,9] | 100 | 1 |
| Phase 5 subset_select.js (full_five) | [0,1,7,8,9] | 100 | 1 |

Exact match on all three fields. This confirms `subset_select.js` has zero reimplementation gap at
the full-5-feature configuration: it reuses `pilotObservationRecord`, `PILOT_PROFILE_A`, and
`pilotLogFreq` from the real unmodified `ensemble-code.js` via vm sandbox, and only adds a
summation loop restricted to an arbitrary feature subset -- the same summation
`pilotHybridFrequencyImportance` performs internally, just parameterized over which features are
included. At `subset=all 5 features` this is mathematically identical to the production formula,
and this test demonstrates that identity holds in the actual implementation, not just on paper.
