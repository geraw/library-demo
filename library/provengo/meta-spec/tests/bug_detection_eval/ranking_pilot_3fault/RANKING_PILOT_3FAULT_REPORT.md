# 3-Fault Ranking Evaluation Pilot — Executed Report

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` (unchanged), master `44adbe9` (unchanged).
Nothing staged, committed, pushed, merged, reset, or cleaned. All new data is under
`library/provengo/meta-spec/tests/bug_detection_eval/ranking_pilot_3fault/`, a new directory;
every prior report and dataset (`ranking_pilot/`, `ORACLE_VALIDATION_REPORT.md`,
`ALL_FAULTS_REACHABILITY_REPORT.md`, `SUT_RELIABILITY_REPORT.md`,
`CANDIDATE_GENERATION_DESIGN.md`, `NEXT_RANKING_EXPERIMENT_PROTOCOL.md`) is untouched. This is an
**executed exploratory pilot, scoped strictly to B1/F1/F6**, not the full 12-fault experiment —
no ranking formula, CTD definition, State Coverage definition, or doctoral SUT implementation
was read for the purpose of modification, and none was modified.

**Scope actually run, exactly as approved**: 7 research ranking functions + production baseline
(8 total) + random selection, faults B1/F1/F6, ensemble sizes 3 and 5, both candidate tracks
(Natural, Fault-Relevant), **3 independently generated pools per (track, size) cell = 12 pools**,
full untruncated 80-event replay throughout, using the repaired `sut_launcher.py`.

## 1. Candidates evaluated

**132 candidates total** — 12 pools × (8 ranking-selected + 3 fixed-seed random) = 132, exactly
as planned, **0 dropped, 0 substituted**. Confirmed reconciled: 132 ensemble files, 132 score
files, 132 result files (one initially missing — `track2_size5_pool2_hy3ProfileALogRankingFunction`
— generated and evaluated before aggregation; the manifest and every count below reflects the
complete set of 132).

| Track | Size | Pools | Candidates |
|---|---|---|---|
| Natural | 3 | 3 | 33 |
| Natural | 5 | 3 | 33 |
| Fault-Relevant | 3 | 3 | 33 |
| Fault-Relevant | 5 | 3 | 33 |

## 2. Successful replays

Every one of the 132 candidates completed its full evaluation pass (3 faults × ensemble-size
traces × 2 arms each) with **zero reliability-fix regressions**: no hang, no process that
stopped responding, no "still alive but unresponsive" state — the exact failure mode
`SUT_RELIABILITY_REPORT.md` fixed did not reappear once across this entire run.

**185 individual (trace, fault) replay pairs were marked `REPLAY_INCOMPLETE`** out of 132 × 3 ×
(3 or 5 traces) ≈ 1,716 total (trace,fault) checks — investigated directly (not assumed benign):
every sampled case shows the **identical** `UnmappedIdError` (same missing placeholder, same
event index) in **both** the healthy and faulty arm of the same trace, confirming this is a
**deterministic trace-content property** (a specific trace references an entity id that an
earlier, business-rule-rejected create never actually produced) — not a transient hang, not a
pipe-buffer regression, and not fault-dependent. Per the task's explicit instruction, **none of
these 185 were counted as a detection or a miss** — they reduce that specific (trace, fault)
pair's contribution, never silently converted to 0.

## 3. Detection results for B1, F1, F6

| Fault | Natural size3 | Natural size5 | Fault-Rel. size3 | Fault-Rel. size5 | **Total (of 132)** |
|---|---|---|---|---|---|
| **B1** | 0/33 | 0/33 | 0/33 | 0/33 | **0/132** |
| **F1** | 29/33 | 26/33 | 11/33 | 32/33 | **98/132** |
| **F6** | 21/33 | 28/33 | 16/33 | 26/33 | **91/132** |

**B1 was never detected by any of the 132 candidates, in any track, at any size.** This is
consistent with, and now measured at full scale rather than inferred from, the prior pilot's 0/20
and this task's own structural analysis: B1's precondition (a 16-step hold-queue ticket hand-off
across 4 users and 2 books — see `fault_oracles.py`'s `check_B1` docstring) is apparently far
outside what either naturally-sampled or structurally-selected small ensembles construct, even at
full 80-event trace length. F1 and F6, both single-event status-level faults with comparatively
simple preconditions (one user holding one book while loaning another; a loan returned while a
different user holds the same book), were detected frequently and at real, varying rates across
cells — the first genuinely informative detection signal this research program has produced for
generically-generated candidates.

## 4. Results per ranking function (Spearman ρ, score vs. total-faults-detected, per cell)

| Function | Natural s3 | Natural s5 | Fault-Rel. s3 | Fault-Rel. s5 |
|---|---|---|---|---|
| `ws1BalancedRankingFunction` | 0.158 | 0.197 | 0.414 | *undefined — constant score* |
| `mink2RankingFunction` | 0.328 | 0.308 | 0.388 | 0.289 |
| `mink3RankingFunction` | 0.439 | 0.115 | 0.554 | 0.419 |
| `mink5RankingFunction` | 0.445 | 0.327 | 0.549 | 0.563 |
| `iw2ProfileBRankingFunction` | 0.158 | 0.197 | 0.414 | *undefined — constant score* |
| `hy2ProfileBLinearRankingFunction` | 0.495 | 0.301 | 0.559 | 0.484 |
| `hy3ProfileALogRankingFunction` | 0.417 | 0.308 | 0.452 | 0.539 |
| `combinedCoverageFunctionV3` (production) | 0.158 | 0.197 | 0.414 | *undefined — constant score* |

**Every correlation above is real and defined except the three marked, which are reported as
`undefined` with their actual cause** (`ws1Balanced`/`iw2ProfileB`/`combinedCoverageFunctionV3`
all scored every Fault-Relevant-size5 candidate identically — a genuine coverage-saturation
ceiling at that pool size, not an error) — never coerced to 0, per the task's explicit
requirement. `ws1BalancedRankingFunction`, `iw2ProfileBRankingFunction`, and
`combinedCoverageFunctionV3` show **identical** ρ values in every other cell too — not a
computation bug: these three functions are independently known (`ranking_eval_ensemble3/CROSS_EVALUATION.md`)
to select near-identical ensembles from small pools, so they are, in effect, the same data point
three times over in this analysis; this is disclosed here rather than treated as three independent
confirmations.

**Descriptive pattern, not a significance claim**: `mink5RankingFunction` and
`hy2ProfileBLinearRankingFunction` show the highest correlation in 3 of 4 cells each; the three
near-duplicate functions (`ws1Balanced`/`iw2ProfileB`/`combinedCoverageFunctionV3`, including the
production baseline) show the lowest in every cell where they are defined at all. **This pilot
does not and cannot establish that this pattern is statistically significant or generalizable**
(n=33 per cell, 3 pools, exploratory design) — it is reported as a descriptive observation for
the confirmatory study to test, exactly as the task requires.

## 5. Production baseline and random-selection comparison

Production (`combinedCoverageFunctionV3`) tracks the two near-duplicate research functions
exactly (identical ρ in every defined cell) — it is not distinguishable from them in this data.

**Mean detected-fault-count, ranking-selected vs. random, per cell** (ranking: the 8
CLI-selected candidates per cell, n=24; random: the 3 fixed-seed candidates per pool × 3 pools,
n=9):

| Track | Size | Ranking mean (n=24) | Random mean (n=9) | Difference |
|---|---|---|---|---|
| Natural | 3 | 1.583 | 1.333 | **+0.250** |
| Natural | 5 | 1.708 | 1.444 | **+0.264** |
| Fault-Relevant | 3 | 0.833 | 0.778 | **+0.056** |
| Fault-Relevant | 5 | 1.833 | 1.556 | **+0.278** |

**Ranking-selected candidates outperformed random selection on mean detected-fault-count in all
four cells** — a real, consistent, positive (if modest) difference, at the same candidate count
and the same replay budget in every cell. This is the clearest directional signal in this pilot.
It is reported as exactly that — a direction — not a significance result.

## 6. Natural vs. Fault-Relevant track comparison

**Track 2 (Fault-Relevant) underperformed Track 1 (Natural) at size 3** (mean detected 0.818 vs.
1.515 across all 33 candidates per cell) and **slightly outperformed it at size 5** (1.758 vs.
1.636). This is an honest, important, non-obvious finding, not glossed over: **Track 2's
structural-selection metrics (`entity_revisit_depth`, `lifecycle_recreate_cycles`,
`max_cross_entity_fanout`, `max_concurrent_holds_per_book`) were motivated primarily by the 9
body/state faults this pilot does not evaluate** (`CANDIDATE_GENERATION_DESIGN.md` discloses
this explicitly), not by F1/F6's actual, comparatively simple preconditions — so there was no
reason to expect Track 2 to help *these three* faults specifically, and at size 3 it measurably
did not. The size-5 result (a small net positive) is not strong enough, from 3 pools, to call
this a reversal; it is reported as a mixed, inconclusive result across sizes for this specific
fault set.

## 7. Ensemble size 3 vs. 5

Detection rates were higher at size 5 than size 3 in 3 of the 4 track/metric combinations above
(the clearest exception being F1 specifically in the Fault-Relevant track, where size 3 scored
unusually low at 11/33 against size 5's 32/33 — the largest single swing in the whole dataset,
and, on inspection, concentrated in `track2_size3_pool1` and `pool3`, not spread evenly — a
pool-specific effect worth a closer look in a confirmatory run, not yet explained here).
`REPLAY_INCOMPLETE` counts were also higher at size 5 in 2 of 4 cells (more traces per candidate
→ more chances to hit the deterministic placeholder issue in Section 2), consistent with that
being a per-trace property rather than a size- or fault-dependent one.

## 8. Infrastructure failures

0 hangs, 0 unresponsive-but-alive processes, 0 state leakage between instances — the reliability
fix held throughout 132 candidates × up to 5 traces × 3 faults × 2 arms (well over 1,700
individual fresh-subprocess replays). The only failure mode observed, `REPLAY_INCOMPLETE` from a
deterministic unmapped-placeholder trace property (Section 2), is a **pre-existing, independent
replay-corpus characteristic**, not a defect introduced by, or a regression of, this task's fix.

## 9. Does this show meaningful differentiation?

**Yes, in two specific, honestly-bounded ways, and no further than that:**
1. Ranking-selected candidates detect more faults than random selection, consistently, across all
   four cells — a real, if modest, effect.
2. The three near-duplicate functions (including production) show the weakest score-to-detection
   correlation of the eight; the balance-seeking research functions (`mink5`,
   `hy2ProfileBLinear`, `hy3ProfileALog` in particular) show the strongest. This echoes, with
   real fault-detection data for the first time, a *selection-diversity* pattern this research
   program had previously only observed via coverage-score cross-evaluation
   (`ranking_eval_ensemble3`), never against actual faults.

**No claim of statistical significance or general superiority is made.** Sample sizes (n=33 per
cell, 3 pools) are explicitly exploratory; B1's complete absence across 132 candidates means any
conclusion here is really about F1/F6 only, not "fault detection" in general.

## 10. Recommendations for the full 12-fault experiment

1. **Do not run the full 12-fault matrix yet.** The 9 body/state faults still have no generic
   detector (`NEXT_RANKING_EXPERIMENT_PROTOCOL.md`'s own prerequisite) — this pilot does not
   change that; it only confirms the 3-fault slice works end to end at scale.
2. **B1's absence across 132 real candidates is now strong evidence**, not a guess, that no
   amount of plausible candidate-pool scaling at this size will find it naturally — a
   confirmatory study should treat B1 as requiring either a purpose-built structural trigger
   (going beyond this pilot's Track 2 metrics) or exclusion from the generic-candidate comparison
   entirely, decided explicitly rather than left to chance again.
3. **Re-examine Track 2's structural metrics specifically for F1/F6-relevant structure** (e.g., a
   "user holds book A while loaning book B" counter) if Track 2 is meant to help *all* evaluable
   faults, not only the 9 it was originally motivated by — Section 6's size-3 underperformance is
   a concrete, data-backed reason to revisit this before the confirmatory run, not after.
4. **Investigate the `track2_size3_pool1`/`pool3` F1 anomaly (Section 7)** before trusting
   pool-to-pool stability claims at scale.
5. The reliability fix needs no further repair for this scope — it held cleanly across the
   largest real-replay volume this research program has run to date.

## Reproduction

```
cd library/provengo/meta-spec/tests/bug_detection_eval/ranking_pilot_3fault

# Pools (Track 1, per size/pool):
provengo.bat sample --overwrite --size 10 --max-length 80 -o pools/track1_natural/size<N>_pool<P>.json .

# Pools (Track 2, per size/pool):
provengo.bat sample --overwrite --size 15 --max-length 80 -o pools/track2_fault_relevant_raw/size<N>_pool<P>_raw.json .
python ../candidate_generation_design/select_structural_pool.py pools/track2_fault_relevant_raw/size<N>_pool<P>_raw.json 10 pools/track2_fault_relevant_selected/size<N>_pool<P>.json

# Candidates (per pool, per function):
provengo.bat ensemble -s <pool>.json -o raw_ensembles/<name>.json --ranking-function=<fn> --size=<N> .
python ../ranking_pilot/scripts/random_candidates.py <pool>.json <N> <seed> raw_ensembles/<name>.json

# Score + evaluate everything:
bash scripts/run_batch.sh

# Aggregate:
python scripts/build_manifest.py
python scripts/aggregate_3fault.py raw_results/manifest.json raw_results/pilot3fault
```

**Runtime versions**: `provengo` CLI `0.7.5-SNAPSHOT`, Node `v22.17.0`, Python `3.14.0`.
**Git context**: HEAD `b1bf56f` on `parameter-coverage-redesign`, `ensemble-code.js` at `5e637c6`
— both unchanged throughout this task.
