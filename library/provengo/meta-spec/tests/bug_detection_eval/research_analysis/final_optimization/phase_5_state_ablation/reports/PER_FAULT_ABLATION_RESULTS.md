# Experiment C: Actual Fault Detection — Full Results

Per the brief's section 7: real SUT replay for the full-five baseline, all 5 LOO configurations, and
the two "strongest mathematically distinct subsets" identified by Experiment B's score-level
screening (`ALL_32_SUBSETS_ANALYSIS.md`) — **mask 24** (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` +
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` alone, the two "live" features) and **mask 7**
(`LOAN_BLOCKED` + `BOOK_LOANED_WITH_ACTIVE_HOLD` + `LOAN_AND_HOLD_SAME_PAIR` alone, the three
near-saturated features, which paradoxically scores a perfect 100 mean while diverging from the
full-five selection on 10/11 pools). All real replay, same frozen 9-fault primary denominator
(B1,F1,F6,F2,F5,F3,F4,C3,B2) as every other report in this phase.

**Replay accounting**: 21 genuinely new real SUT replays were required this phase (14 for the LOO
batch, 7 more — 6 of the 13 planned mask7/mask24 replays were skipped because their selected
ensemble was byte-identical to one already replayed in the LOO batch, exactly the dedup the brief's
section 7 asks for). Total new replay time: 2162.8s (~36 minutes). Everything else reused Phase 2's
consolidated cache or this phase's own `full_five`/LOO results via selection-identity matching, not
re-run.

## The central result: two configurations tie the full five-feature baseline on every pool; two do not

| Configuration | Features | Mean distinct faults | W/T/L vs. full_five |
|---|---|---|---|
| full_five | all 5 | 3.818 | — (baseline) |
| **mask24 (M+U only)** | `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` + `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | **3.818** | **0W/11T/0L** |
| −LOAN_BLOCKED | 4 (all but L) | 3.818 | 0W/11T/0L |
| −BOOK_LOANED_WITH_ACTIVE_HOLD | 4 (all but B) | 3.818 | 0W/11T/0L |
| −LOAN_AND_HOLD_SAME_PAIR | 4 (all but P) | 3.818 | 0W/11T/0L |
| −USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS | 4 (all but U) | 3.727 | 0W/10T/1L |
| −BOOK_WITH_MULTIPLE_ACTIVE_HOLDS | 4 (all but M) | 3.545 | 0W/8T/3L |
| **mask7 (L+B+P only)** | `LOAN_BLOCKED` + `BOOK_LOANED_WITH_ACTIVE_HOLD` + `LOAN_AND_HOLD_SAME_PAIR` | **3.545** | **0W/8T/3L** |

Full per-pool, per-fault raw data: `data/loo_fault_table.json`, `data/mask7_mask24_fault_table.json`.

## The decisive comparison: mask7 vs. mask24

This is the cleanest evidence this ablation produces, because it pits the two halves of the
original five against each other directly, with real replay on both sides:

- **mask24** — the two features that carry all of the real pool-to-pool *variance* in this project's
  state coverage (per `ORIGINAL_STATE_FEATURE_INVENTORY.md`) — **reproduces the full five-feature
  configuration's actual fault-detection performance exactly, on every one of the 11 pools tested.**
  Not approximately — identically, trace-for-trace in detected-fault count, with zero wins and zero
  losses.
- **mask7** — the three features that are reached by 4-5 of 5 selected traces in essentially every
  pool (near-saturated) and which, per `ALL_32_SUBSETS_ANALYSIS.md`, achieve a perfect mean
  **score** of 100.000 — **loses real, replay-confirmed fault detection on 3 of the same 11 pools**
  relative to the full five.

This directly demonstrates, with actual fault-detection evidence rather than a score-level proxy,
the central finding `ALL_32_SUBSETS_ANALYSIS.md` previewed: **a perfect coverage score is not
evidence of equivalent real-world effectiveness.** The 3-feature subset that scores best
mathematically is the one that measurably under-performs on real faults; the 2-feature subset with
a lower mean score (89.93 vs. 100.0) is the one that fully matches the real five-feature baseline.

## Which faults actually moved (not just the aggregate count)

Removing `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (M) costs **F6** twice (`v4_pool_0`, `v5_pool_4`) and
**F4** once (`v5_pool_5`, where it becomes NOT_APPLICABLE rather than a detection loss per se).
Removing `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (U) costs **F1** once (`v5_pool_3`). mask7's combined
loss on 3 pools is explained entirely by these same underlying single-feature effects (losing M, U,
or both at once) — not by any new fault becoming undetectable only when both are absent together.
No single fault accounts for the entire effect; the loss is distributed across F1, F6, and the F4
applicability boundary. Every status change involving REPLAY_ERROR or NOT_APPLICABLE on F2/F3/B2
across all configurations is status-vocabulary movement between two non-DETECTED states — never
counted toward, and never changing, the primary distinct-fault-count metric.

## What this experiment cannot tell us

mask24's 0W/11T/0L result demonstrates that M+U are **sufficient** to reproduce the full five's
performance on these 11 pools. It does not, by itself, demonstrate that M alone or U alone would be
sufficient — only the LOO single-removal rows speak to that, and they show both M and U individually
matter (3/11 and 1/11 losses respectively when each is removed alone while the other 3 features
remain). No replay was spent on mask 8 (M alone, no U, no L/B/P) or mask 16 (U alone) specifically;
`ALL_32_SUBSETS_ANALYSIS.md`'s score-level data for those masks exists but was not promoted to real
replay, consistent with the brief's section 7 instruction to spend replay budget only on the
baseline, the 5 LOO configs, and the "strongest mathematically distinct subsets" — not an exhaustive
32-way replay sweep (which would have required 352 real replays, explicitly out of this ablation's
budget per `FEATURE_INTERACTION_ANALYSIS.md`).
