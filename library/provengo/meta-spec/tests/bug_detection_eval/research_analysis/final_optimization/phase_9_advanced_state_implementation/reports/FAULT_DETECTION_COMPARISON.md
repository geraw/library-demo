# Fault Detection Comparison — Phase 9 (Section 7, the real experiment)

Real SUT replay, frozen pipeline (Phase 4's `evaluate_ensemble_full`, unmodified, imported not
reimplemented), frozen scoring structure (`hy3ProfileALogRankingFunction`'s own math, full 26-unit
CTD, 50/50 state/CTD weight, deterministic tie-break, size-5 ensembles — exactly as Phase 4 froze
and Phase 6 reused), on the same 11 development pools used throughout this campaign
(`v4_pool_0,1,2` + `v5_pool_0..7`). Primary metric: the frozen 9-fault set (`B1,F1,F6,F2,F5,F3,F4,
C3,B2` — excludes `C1`, re-verified fresh this phase: `C1` was `NOT_APPLICABLE` on literally every
one of the 70 (pool × config) ensembles examined this phase, see `data/comparison_result.json`'s
`c1_all_not_applicable: true`).

Script: `src/subset_select_9.js` (selection) + `src/run_replays_p9.py` (replay) +
`scripts/compute_comparison.py` (assembly). Of 21 distinct (pool, ensemble) pairs needed across all
8 configurations (A + 5×B + C + D), 14 were already in Phase 2/4/5/6's master replay cache
(identity-deduplicated, not re-replayed); 7 were genuinely new and replayed for real this phase.

## Configurations tested

- **A**: the 2 retained baseline features only.
- **B_\<feature\>** ×5: baseline + each new feature individually.
- **C**: baseline + all 5 new features together.
- **D**: baseline + the 2 new features with the most real selection changes vs. A
  (`HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED`, `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`) —
  chosen from `RANKING_DISCRIMINATION_ANALYSIS.md`'s selection-change evidence, decided before any
  replay outcome was observed.

## Result: exact tie, every configuration, every pool

| Config | W/T/L vs A (n=11 pools) | Mean distinct primary faults |
|---|---|---|
| `B_DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 0W/11T/0L | 3.818 |
| `B_USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 0W/11T/0L | 3.818 |
| `B_HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 0W/11T/0L | 3.818 |
| `B_HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 0W/11T/0L | 3.818 |
| `B_ENTITY_DELETE_..._STRICT` | 0W/11T/0L | 3.818 |
| `C` (all 5 together) | 0W/11T/0L | 3.818 |
| `D` (2 strongest by selection-change) | 0W/11T/0L | 3.818 |
| **A** (baseline) | — | 3.818 |

**Every single configuration ties the baseline exactly, on every one of the 11 pools, with zero
exceptions.** This is a real, directly-measured replay result, not a mathematical inference.

## The more important finding: selection changed, but detection did not

Several configs (notably `B_HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` and `C`/`D`, each
6-7/11 pools) **did** select a genuinely different ensemble than baseline `A` on multiple pools
(verified directly, e.g. `v5_pool_2`: `A` selects traces `[0,1,4,8,9]`, `B_HOLD_CREATED_WHILE_BOOK_
AVAILABLE_THEN_LATER_LOANED`/`C`/`D` select `[0,4,5,8,9]` — trace 1 swapped for trace 5). Despite
this real, confirmed change in which ensemble gets run, **the set of detected faults was checked
and found identical in every single one of these cases** — confirmed programmatically across all
11 pools × 7 non-baseline configs (0 discrepancies in detected-fault identity, not just count; see
`data/comparison_result.json`). This is exactly the "changed score without changed fault detection"
pattern Phase 5/6 warned could occur and explicitly instructed not to be confused with a null
result from a computation error — it was checked, and it is real: traces 1 and 5 happen to detect
the same faults in this pool, so swapping which one is in the ensemble changes the ranking score
and the state-feature coverage term without changing the outcome that matters.

## What this does NOT mean

- It does not mean these 5 features are useless in general — only that, under the exact frozen
  configuration and on these 11 specific development pools, adding any of them (individually,
  jointly, or in the best-discriminating pair) never changed which faults got caught.
- It is not yet independently confirmed (this phase ran no fresh independent pools — the brief's
  section 8 "mandatory independent validation" belongs to a subsequent phase if one is run on these
  5 candidates, analogous to Phase 6's own independent-validation step for its 2 candidates).
- `D`'s selection-change evidence (`RANKING_DISCRIMINATION_ANALYSIS.md`) was a reasonable basis to
  prioritize replay budget, but turned out NOT to predict a fault-detection difference here — a
  useful, disclosed lesson for future phases about the limits of that proxy.
