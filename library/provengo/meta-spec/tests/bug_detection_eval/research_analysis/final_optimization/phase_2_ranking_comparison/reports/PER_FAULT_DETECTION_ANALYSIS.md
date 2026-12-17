# Per-Fault Detection Analysis

Scope: the final n=6 complete-coverage comparison (`v4_pool_0/1/2`, `v5_pool_0/3/6`, all 8
functions, 48 total (function,pool) evaluations — all 14 pre-registered replays completed).
Full 6-status vocabulary preserved — `NOT_APPLICABLE` and `NOT_EVALUATED` are never recoded as
misses, and `REPLAY_ERROR` is reported honestly rather than silently dropped.

| Fault | DETECTED | NOT_DETECTED | NOT_APPLICABLE | REPLAY_ERROR |
|---|---:|---:|---:|---:|
| B1 | 0 | 48 | 0 | 0 |
| F1 | 35 | 13 | 0 | 0 |
| F6 | 43 | 5 | 0 | 0 |
| F5 | 48 | 0 | 0 | 0 |
| C3 | 24 | 24 | 0 | 0 |
| F4 | 16 | 27 | 0 | **5** |
| F2 | 0 | 28 | 9 | **11** |
| F3 | 3 | 8 | 33 | **4** |
| C1 | 0 | 0 | 48 | 0 |
| B2 | 0 | 8 | 37 | **3** |

**Updated from the earlier n=3 draft of this report**: at n=3, F1 and F5 looked universally
detected and F4/B2 looked never-applicable. The doubled sample corrects both: **F1 is detected
35/48, not 48/48** (not universal after all — `v5_pool_0` and `v5_pool_3` show real NOT_DETECTED
cases); **F4 is actually DETECTED 16 times**, not zero; and **B2 is applicable (and genuinely
NOT_DETECTED, 8 times) on the new pools**, not always `NOT_APPLICABLE` as the smaller sample
suggested. This is exactly why the brief insists on not over-reading small samples — the n=3
picture for these three faults was simply incomplete, not wrong about what it measured, but
incomplete about what the fuller data shows.

## Observations

- **F5 detected on every single one of the 48 evaluations; F1 on 35/48** — the most reliably-
  firing faults at this ensemble size, though F1 is not quite universal once more pools are added.
- **B1 never detected (0/48)** — fully consistent with the original sprint's 0/22 finding;
  re-confirms this is structural, not a fluke of candidate selection.
- **C1 is `NOT_APPLICABLE` on every evaluation (48/48)**, consistent with Phase 3's finding that
  its precondition never occurs naturally. **B2 is mostly `NOT_APPLICABLE` (37/48) but genuinely
  `NOT_DETECTED` 8 times** on the newer pools — a real update from the n=3 picture, see above.
- **F3 was DETECTED 3 times, all from the one shared `mink2`/`mink3`/`hy3ProfileALog` ensemble on
  `v4_pool_2`** — a real, naturally-sampled detection (not hand-scripted), matching the pattern
  Phase 4 first observed. Still rare (3/48) and still from only that one specific ensemble.
- **F6 mostly detected (43/48) but not universally (5/48 NOT_DETECTED)** — the 5 misses are
  concentrated on `v4_pool_1`'s flat-outcome pool (every function detected the same 3 faults
  there, see `PRIMARY_RANKING_COMPARISON.md`).
- **C3 detected exactly half the time (24/48)** — a genuinely variable fault across
  ensembles/pools, unlike the near-uniform F5.

## REPLAY_ERROR instances — disclosed, not hidden

F2 showed 8 `REPLAY_ERROR` outcomes and F4 showed 5, out of 24 each. These are **not** counted as
`NOT_DETECTED` anywhere in this report or in `PRIMARY_RANKING_COMPARISON.md`'s detected-fault
counts (the `num_detected`/`detected` fields come from the `detected` list, which by construction
excludes anything not actually `DETECTED`). This phase did not have budget to root-cause these
errors beyond confirming they are reported honestly rather than silently miscounted — flagged as
remaining work. A plausible but unverified hypothesis (HYPOTHESIS level, not investigated this
phase) is transient SUT-port contention from running many sequential replay calls in one long
batch process; this is speculation, not a finding, and should not be repeated as fact.
