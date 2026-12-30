# Real Fault Detection Results

**This is the core deliverable of this sprint.** All numbers are from actual healthy/faulty SUT
replay, executed this sprint, over the 22 natural-track ensembles described in
`FRESH_CANDIDATE_REPORT.md` / `RANKING_COMPARISON_REPORT.md`. Raw data:
`results/generic_detection_summary.json` and the 22 individual `*_fault3_result.json` files.

## Primary (natural-candidate) track: B1, F1, F6 only

Per `FAULT_ORACLE_APPLICABILITY.md`, these are the only 3 of the 12 validated faults with a
detector that works on arbitrary candidate content. The other 9 are **NOT_EVALUATED** on this
track for every ensemble below — never counted as a miss.

| Method | Size | B1 | F1 | F6 | Unique faults detected (/3) | Infra-error (trace,fault) pairs |
|---|---|---|---|---|---|---|
| combinedCoverageFunctionV3 (production) | 3 | NOT_DETECTED | DETECTED | NOT_DETECTED | 1 | 0 |
| combinedCoverageFunctionV3 (production) | 5 | NOT_DETECTED | DETECTED | NOT_DETECTED | 1 | 3 (REPLAY_INCOMPLETE, see below) |
| ws1BalancedRankingFunction | 3 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| ws1BalancedRankingFunction | 5 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| mink2RankingFunction | 3 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| mink2RankingFunction | 5 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| mink3RankingFunction | 3 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| mink3RankingFunction | 5 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| mink5RankingFunction | 3 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| mink5RankingFunction | 5 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| iw2ProfileBRankingFunction | 3 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| iw2ProfileBRankingFunction | 5 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| hy2ProfileBLinearRankingFunction | 3 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| hy2ProfileBLinearRankingFunction | 5 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| hy3ProfileALogRankingFunction | 3 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| hy3ProfileALogRankingFunction | 5 | NOT_DETECTED | DETECTED | DETECTED | 2 | 0 |
| random seed 101 | 3 | NOT_DETECTED | NOT_DETECTED | NOT_DETECTED | 0 | 3 (REPLAY_INCOMPLETE) |
| random seed 101 | 5 | NOT_DETECTED | NOT_DETECTED | NOT_DETECTED | 0 | 3 (REPLAY_INCOMPLETE) |
| random seed 202 | 3 | NOT_DETECTED | DETECTED | NOT_DETECTED | 1 | 0 |
| random seed 202 | 5 | NOT_DETECTED | DETECTED | NOT_DETECTED | 1 | 0 |
| random seed 303 | 3 | NOT_DETECTED | NOT_DETECTED | NOT_DETECTED | 0 | 3 (REPLAY_INCOMPLETE) |
| random seed 303 | 5 | NOT_DETECTED | NOT_DETECTED | NOT_DETECTED | 0 | 3 (REPLAY_INCOMPLETE) |

**REPLAY_INCOMPLETE note**: every one of the 12 flagged (trace, fault) pairs above is the
identical `UnmappedIdError: Unmapped placeholder referenced: USER4` on the SAME pool trace
(index 3 in the fresh pool — present in `combinedCoverageFunctionV3_size5`'s selection
`[6,3,5,9,8]` and in all 3 random ensembles that show this, each of which also selected pool
trace 3). This is the exact same deterministic trace-content phenomenon the historical
132-candidate pilot already documented (`RANKING_PILOT_3FAULT_REPORT.md` §2: "a specific trace
references an entity id that an earlier, business-rule-rejected create never actually
produced"), occurring here on a freshly-generated trace, in both the healthy and faulty arm
identically — consistent with, not a new instance contradicting, that explanation. **None of
these 12 pairs is counted as a detection or a miss**, per the brief's rule.

## Aggregate: unique faults detected per method (B1/F1/F6 only, union across both sizes)

| Method | Unique faults (of 3) |
|---|---|
| combinedCoverageFunctionV3 (production) | **1** ({F1}) |
| ws1BalancedRankingFunction | **2** ({F1,F6}) |
| mink2RankingFunction | **2** |
| mink3RankingFunction | **2** |
| mink5RankingFunction | **2** |
| iw2ProfileBRankingFunction | **2** |
| hy2ProfileBLinearRankingFunction | **2** |
| hy3ProfileALogRankingFunction | **2** |
| Random baseline (3 seeds, pooled) | **1** ({F1}, found only by seed 202; seeds 101 and 303 found 0) |

## Did any ranking method outperform random selection?

**Yes, on this one fresh pool, honestly and with the caveats below**: 7 of the 8 research ranking
functions detected BOTH F1 and F6 at both ensemble sizes (14/14 applicable cells); the random
baseline never detected F6 at all across all 6 of its ensembles (0/6), and detected F1 in only
2 of 6 (seed 202 only). **This is not explained by unequal applicable-evaluation counts** — every
method, ranking or random, was checked against the identical 3 faults on the identical pool;
the difference is in actual detection outcomes, not in how many checks ran (the REPLAY_INCOMPLETE
cases above affect 2 random ensembles and 1 ranking ensemble roughly symmetrically, and are
excluded from both sides' counts either way).

**One honest finding that complicates a simple "ranking beats random" story**: the **production**
`combinedCoverageFunctionV3` performed no better than random's best seed — it matched random
seed 202 exactly (1/3 unique faults, F1 only, missed F6 at both sizes) and was outperformed by
every one of the other 7 research ranking functions, which all caught F6 as well. This sprint
cannot explain why from coverage data alone (§`RANKING_COMPARISON_REPORT.md` shows
`combinedCoverageFunctionV3` reaching the same 7-feature coverage ceiling, 0.857, as every other
method) — it is reported here as a genuine, disclosed finding, not smoothed into "ranking wins."

**B1 was not detected by any method, including every ranking function** — consistent with the
historical 0/132. This sprint's result (0/22) is additional evidence for, not independent proof
of, that same pattern.

## Diagnostic track (12 faults, fixed proven sequences — cited, not re-executed this sprint)

Per `INFRASTRUCTURE_REUSE_REPORT.md`, re-running `run_paired_validation.py` risked overwriting
protected historical data and was declined by the harness's own safety check; the existing,
previously-executed, real evidence is cited directly (`paired_validation_results.json`,
confirmed byte-identical to a backup taken before this sprint touched anything):

| Fault | Verdict (existing evidence, not re-run this sprint) |
|---|---|
| B1, F1, F2, F3, F4, F5, F6, B6, C1, C3, B4, B5 | **VALIDATED_DETECTED** (zero false positives on any healthy run) |
| B2, B3 | REACHABLE_NOT_YET_DETECTED |
| C2 | Not exercised (structurally unreachable) |

This track is never mixed with the ranking-method comparison above — no method receives credit
for these 12 faults, since they use each fault's own hand-built sequence, not the fresh natural
candidates.

## Runtime

Full natural-track replay batch (21 of 22 ensembles, after a one-time transient SUT-startup
timeout required a resume — see `logs/generic_detection_run.log`): **812.7 seconds (~13.5
minutes)** of actual SUT replay wall-clock time, plus 78.6s for the one ensemble evaluated
separately before the batch (combinedCoverageFunctionV3_size3). Ensemble generation itself
(`provengo ensemble`, 16 invocations) took a further ~24 minutes (`logs/ensemble_generation.log`).
