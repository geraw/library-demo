# Exhaustive 128-Subset Analysis (score/selection level only)

**Scope note**: per brief section 4, this is deliberately cheap -- score and selection computation
only (no SUT replay) across all 2^7=128 subsets of the 7 currently-implemented State Features, on
all 11 development pools, using the frozen winner's exact formula (`hy3ProfileALogRankingFunction`,
native 0.5/0.5 state/CTD weight, deterministic tie-break, size=5), with only the state-feature
subset varied. The empty subset is a pure CTD-only control (state term = 0), per brief section 4.
Exhaustive selection (`C(10,5)=252` combinations per subset per pool, 128 subsets x 11 pools =
1408 x 252 = 354,816 scored ensembles total) -- every reported optimum is a true global optimum
under the stated objective. Source: `src/subset_select_7.js`, raw per-pool data in
`data/all128/*.json`, aggregated in `data/subset128_summary.json`.

Regression-tested against the real production formula (see `ALL_SEVEN_FEATURES_INVENTORY.md`):
mask 31 (5 originals) reproduces `hy3ProfileALogRankingFunction`'s own real score exactly on
`v4_pool_0`'s `[0,1,7,8,9]` ensemble (100 = 100).

## The central, non-obvious finding: extends Phase 5's score-vs-selection paradox, now with the 2 new features at the OPPOSITE extreme

| mask | Features | n | mean score | pools selecting differently from A (mask 31) |
|---|---|---|---|---|
| 0 | EMPTY (CTD-only) | 0 | 50.000 | 11/11 |
| 1,2,4 | L, B, or P alone | 1 | 100.000 | 11/11, 11/11, 11/11 |
| 3,5,6,7 | pairs/triple of {L,B,P} | 2-3 | 100.000 | 11/11, 10/11, 11/11, 10/11 |
| **32** | **CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS alone (Config H)** | 1 | **60.551** | **11/11** |
| **64** | **USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK alone** | 1 | **74.753** | **11/11** |
| **96** | both new alone (no originals) | 2 | **67.652** | 11/11 |
| 16 | U alone (Config G) | 1 | 95.363 | 9/11 |
| 8 | M alone (Config F) | 1 | 88.482 | 8/11 |
| **24** | **M+U (Config B)** | **2** | **89.927** | **4/11** |
| 56 | M+U+CROSSED (Config C) | 3 | 84.017 | 4/11 (identical to B on **11/11**, see below) |
| 88 | M+U+RELOANS (Config D) | 3 | 86.641 | 4/11 (identical to B on 9/11) |
| 120 | M+U+both new (Config E) | 4 | 82.293 | 4/11 (identical to B on 9/11) |
| **31** | **L+B+P+M+U (Config A, frozen baseline)** | **5** | **96.013** | -- (baseline) |
| **127** | **ALL SEVEN** | **7** | **91.535** | **0/11 (identical to A on every pool)** |

Full 128-row machine-readable data: `data/subset128_summary.json` (per-pool rows in
`data/all128/*.json`).

### Two findings worth stating plainly

**1. The 2 new candidate features sit at the opposite score extreme from the 3 near-saturated
originals.** Where `{L,B,P}` saturate to a perfect 100.000 mean score (trivially easy to satisfy,
exactly Phase 5's finding), `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` alone averages only 60.551 --
barely above the CTD-only control's 50.000 -- because (per `ALL_SEVEN_FEATURES_INVENTORY.md`) it
is hit by extremely few traces in extremely few pools. `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`
alone (74.753) is less rare but still far from saturated. Both are at the *bottom* of the entire
128-subset score ranking, alongside the empty set -- the mirror image of `{L,B,P}` at the top.

**2. Adding BOTH new features to the full original five changes the SCORE (96.013 -> 91.535,
mask 31 -> mask 127) but changes the ACTUAL ENSEMBLE SELECTED on zero of the 11 development
pools.** This is the single most important number for section 6's question ("do the new features
provide incremental value after removing the redundant originals") at the *full-feature-set*
level: with all 7 features present and every weight as currently assigned (the new features at
the disclosed arbitrary weight=1), the optimizer picks the exact same 5 traces it would have
picked with the new features entirely absent, on every development pool tested. The lower mean
score is explained entirely by the normalization denominator growing (13 total weight instead of
11) while the numerator's *new* terms contribute almost nothing (near-zero `count` for both new
features in most pools) -- it is not evidence the new features are harmful, only that at this
weight and in this configuration they are currently inert for *selection* purposes when added on
top of an already-strong 5-feature baseline.

### Where the new features DO change the selection: configs C, D, E (built on the minimal 2-feature base)

Starting from **Config B** (M+U alone, mask 24 -- already known from Phase 5 to reproduce A's real
fault detection exactly on all 11 pools), adding the new features changes behavior differently:

- **+CROSSED (Config C, mask 56)**: selects the **identical** ensemble to B on **11/11** pools.
  CROSSED's near-zero occurrence rate means it never has enough signal to move the argmax away
  from what M+U alone already picks. By construction, Config C's real fault-detection result
  **must equal** Config B's exactly -- no new replay needed to know this (verified: both select
  byte-identical ensembles on every pool, see `data/mandatory_plus_H_needed_replays.json`).
- **+RELOANS (Config D, mask 88)**: selects differently from B on **2/11** pools. RELOANS occurs
  often enough to occasionally outweigh M or U's marginal contribution at the current weight=1.
  This is the one case among the "mandatory" configs where a new feature's inclusion has any
  measurable effect at all on which ensemble gets chosen.
- **+both new (Config E, mask 120)**: selects differently from B on the same 2/11 pools as D --
  RELOANS, not CROSSED, drives E's divergence from B (consistent with C=B exactly).

### Selection-identity clusters (which subsets are selection-interchangeable with A)

8 of the 128 subsets select the **identical** ensemble to Config A (mask 31) on all 11 development
pools: masks 31 (A itself), 29, 61, 63, 93, 95, 125, **127 (ALL SEVEN)**. All 8 share the property
of including at least 2 of {L,B,P} plus both of {M,U} -- consistent with Phase 5's finding that
L/B/P are individually inert for selection once M+U are present, extended here: adding either or
both of the 2 new features on top of that combination does not break the match either.

## What this determines for the mandatory real-replay comparisons (sections 5-6)

Per the brief's explicit instruction to avoid replaying subsets that always select an identical
ensemble to something already evaluated: **Config C needs zero new replay** (identical to B on
every pool, inherited exactly). Configs A, B, D, E, F, G, H, plus the empty and all-seven controls,
require real replay only on the pools where their selection actually differs from what is already
cached from Phases 2/4/5 -- 13 genuinely new (pool, ensemble) pairs across all mandatory
configs + H (`data/mandatory_plus_H_needed_replays.json`), out of 40 distinct (pool, ensemble)
pairs needed in total (27 already satisfied by the cross-phase cache). Real fault-detection results
for all of these are in `DEVELOPMENT_FAULT_DETECTION_RESULTS.md`.
