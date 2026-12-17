# Next Ranking Experiment — Formal Protocol (not executed)

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, master `44adbe9`, both unchanged. **This
document specifies an experiment. It does not run one** — no ranking comparison, no fault-detection
campaign, and no ranking-function code was touched in producing it.

## Matrix

| Dimension | Values |
|---|---|
| Tracks | Natural (Track 1), Fault-Relevant (Track 2) — `CANDIDATE_GENERATION_DESIGN.md` |
| Ensemble sizes | 3, 5 |
| Pools per (track, size) | 3, independently generated (`provengo sample --overwrite --size 10 --max-length 80`, fresh call each) |
| Ranking methods scored per pool | 8 (`ws1BalancedRankingFunction`, `mink2RankingFunction`, `mink3RankingFunction`, `mink5RankingFunction`, `iw2ProfileBRankingFunction`, `hy2ProfileBLinearRankingFunction`, `hy3ProfileALogRankingFunction`, `combinedCoverageFunctionV3`) |
| Random baselines per pool | 3 fixed, pre-recorded seeds (not 2, to better estimate the random distribution's own spread — a change from the pilot's 2, made here, not after seeing any result) |
| Fault set | The 12 validated faults: B1, B4, B5, B6, F1, F2, F3, F4, F5, F6, C1, C3 |
| Replay length | Full 80 events per trace (no truncation — `SUT_RELIABILITY_REPORT.md` confirms this is now reliable) |

Total pools: 2 tracks × 2 sizes × 3 pools = **12 pools**. Total candidates: 12 pools × (8 ranking
+ 3 random) = **132 candidates**.

## Prerequisite that must be resolved before this runs (not optional, not deferred silently)

**The pilot's core limitation is not yet resolved and is explicitly not fixed by this document
alone**: only 3 of the 12 validated faults (B1, F1, F6 — the status-level ones) have a *generic*
detector that works on any replayed trace. The other 9 (B4, B5, B6, F2, F3, F4, F5, C1, C3) are
only validated against their own hand-constructed trigger sequence in `fault_oracles.py`.

Before this protocol is executed as a confirmatory experiment, a **generic precondition-matching
layer** must be built: for each of the 9 body/state faults, a function that inspects a replayed
candidate's own captured entity bindings and REST event sequence and determines whether that
specific candidate happens to satisfy the fault's documented precondition (reusing, not
replacing, the existing assertion logic in `fault_oracles.py` for the final check once the
precondition is confirmed present). This is scoped, bounded engineering work, explicitly *not*
performed in this task (Task E forbids running the comparison; building this layer is a
prerequisite to a *meaningful* comparison, recommended here, not executed).

**Until that layer exists, this protocol's fault-detection vector for the 9 body/state faults
will almost certainly read `NOT_EVALUATED` for every candidate** (as it did for all 20 pilot
candidates), exactly as it should — per Task 4/Task C, `NOT_EVALUATED` must never be reported as
0, and a confirmatory run without this layer would produce a matrix that is honest but
uninformative for 9 of 12 faults. Running the matrix below *without* this layer is possible and
would still correctly measure the 3 status faults; running it *as a full 12-fault confirmatory
study* requires the layer first.

## Equal treatment and ties

- **Every ranking method within a (track, size, pool) cell scores the identical pool file** —
  enforced structurally: the pool is written once per cell, before any scoring or ensemble
  selection reads it, and no scoring/selection step writes back to the pool file.
- **Equal candidate counts**: every pool yields exactly 8 ranking-selected + 3 random candidates,
  no method contributes more or fewer.
- **Equal replay budget**: every candidate, regardless of method, gets exactly
  `ensemble_size × 12 faults × 2 arms (healthy, faulty)` full-trace replays — no method's
  candidate is replayed more or less than another's.
- **Tie handling**: if two or more candidates (e.g. two ranking methods selecting literally the
  same subset, a pattern already documented in `ranking_eval_ensemble3/CROSS_EVALUATION.md` for
  several of these functions at small pool sizes) produce byte-identical trace-index sets within
  one pool, they are scored and replayed **independently and separately** (the replay/fault
  outcome is per-candidate, not deduplicated), but flagged in the output (`tied_with: [...]`
  column) so analysis can treat them as one data point for correlation purposes if desired,
  without silently inflating the sample. Rank ties in a *raw score* (not candidate identity) are
  broken deterministically by candidate-generation order (first-generated wins), recorded
  explicitly, never by re-running or by an arbitrary re-sort.
- **Incomplete replays**: any candidate for which `_wait_for_port` raises (process died before
  startup) or a request exceeds its timeout is marked `REPLAY_INCOMPLETE` for that
  (fault, arm) cell specifically — not silently excluded, not counted as "not detected," and not
  retried more than once automatically (one bounded retry, logged either way, per the existing
  `run_all.sh` convention from `ranking_eval_ensemble3`).
- **Infrastructure errors are never counted as missed faults** — a `REPLAY_INCOMPLETE` or
  infra-error cell is excluded from that candidate's detection *denominator* for that fault, not
  scored as "0."

## Per-candidate record (preserved fields)

```
trace_ids, generation_seed (if applicable), track, ensemble_size, pool_id,
action_count, state_coverage_pct, ctd_coverage_pct,
scores: {ws1Balanced, mink2, mink3, mink5, iw2ProfileB, hy2ProfileBLinear, hy3ProfileALog, combinedCoverageFunctionV3},
fault_detection_vector: {B1, B4, B5, B6, F1, F2, F3, F4, F5, F6, C1, C3} each one of
    DETECTED | NOT_DETECTED | NOT_EVALUATED | REPLAY_INCOMPLETE,
total_detected (count of DETECTED only, out of the faults that were NOT NOT_EVALUATED for this
    candidate -- the denominator is reported alongside the count, never assumed to be 12),
replay_failures (count of REPLAY_INCOMPLETE cells),
execution_duration_s
```

## Statistical analysis plan

- **Primary**: Spearman rank correlation between each method's raw score and `total_detected`,
  per (track, size) cell, pooled across the 3 independent pools (18 pools' worth of candidates
  per method once track×size is fixed... concretely: 3 pools × 11 candidates = 33 data points per
  method per (track, size) cell). Reported as `undefined` with an explicit reason whenever either
  vector is constant — never coerced to 0 (the exact `aggregate.py` logic from the pilot, reused).
- **Secondary**: mean `total_detected` among each method's top-ranked candidate across the 3
  pools; Precision@K for "detected ≥1 fault," K fixed at **the candidate's own rank position
  among that pool's 11**, chosen and written down here, before any data exists, not after.
- **Pool-robustness check**: the three per-(track,size) pools are never pooled into a single
  Spearman computation that hides pool-to-pool variance — report per-pool correlations alongside
  the combined one, and flag explicitly if they disagree in sign or magnitude.
- **No significance claims** (p-values, confidence intervals) are proposed for this sample size —
  consistent with the pilot's own explicit avoidance of this, and consistent with Task 9's
  "exploratory, not confirmatory" framing even for this larger run; this remains a *larger pilot*,
  not a statistically powered confirmatory study, until a formal power analysis is done separately.

## Resource estimate (measured, not assumed, extrapolated from this task's own runs)

- Pool generation: 12 pools × ~20-70s each (observed range: 19.2s for size-10/length-80 in the
  prior pilot, 68s for size-12/length-80 in this task — scales with sample size) ≈ **10-15
  minutes**.
- Candidate selection (`provengo ensemble` CLI): 132 candidates × ~84s (measured: 1m23.8s for the
  first real call in the pilot, dominated by reading the ~370MB pool file) ≈ **~3.1 hours**.
  (Random-baseline candidates are near-instant Python draws, not counted here.)
- Fault replay, **at full 80-event length** (reliable per `SUT_RELIABILITY_REPORT.md`): measured
  per-trace cost for one (fault, arm) pair is ~1.0-1.3s execution + ~1.6-1.8s subprocess startup
  ≈ **~3s per (trace, fault, arm) triple**. Per candidate: `ensemble_size × 12 × 2` triples — at
  size 5, that's 120 triples ≈ **6 minutes per candidate**; at size 3, 72 triples ≈ **3.6 minutes
  per candidate**. Across 66 size-3 and 66 size-5 candidates: `66×3.6 + 66×6 ≈ 237+396 = 633
  minutes ≈ 10.6 hours`.
- **Total estimated wall-clock for the full 132-candidate, 12-fault matrix as specified: on the
  order of 14 hours**, dominated by fault replay, even with the reliability fix (which removed
  hangs, not the inherent per-subprocess startup/request cost).

**This is a real, measured-basis estimate, not a guess, and it is large enough that it should not
be run as a single unattended block without explicit sign-off on that specific cost** — a
recommendation, not a decision made here. Two concrete ways to reduce it, neither implemented or
decided here: (a) restrict the fault set per run to the 3 generically-detectable faults until the
precondition-matching layer (above) exists, cutting replay cost to 1/4; (b) parallelize fault
replay across multiple free ports (the fix already gives every subprocess its own isolated port
and process, so concurrent replay is not blocked by anything found in this task — just not
attempted here, since Task E forbids running the comparison itself).

## Reproducibility requirements

- Every pool file, every CLI-selected ensemble file, and every random-baseline seed is retained
  on disk under a dedicated `next_experiment/` directory (not created by this document — to be
  created when the experiment actually runs), mirroring `ranking_pilot/`'s own layout
  (`pools/`, `raw_ensembles/`, `raw_results/`, `logs/`).
- `provengo` CLI `0.7.5-SNAPSHOT`, Node `v22.17.0`, Python `3.14.0` (same runtime versions
  recorded in `RANKING_PILOT_REPORT.md`; re-record at execution time in case any have changed).
- `ensemble-code.js` git revision `5e637c6` (unchanged); this document's own context HEAD
  `b1bf56f` on `parameter-coverage-redesign`.
- The precondition-matching layer (if built before this runs) must itself be documented with its
  own commit/file references at execution time, and must be validated against the already-proven
  hand-built sequences in `fault_oracles.py` (i.e., confirm the generic matcher agrees with the
  specific one on the sequences we already know trigger each fault) before being trusted on
  novel, generically-generated candidates.

## Readiness statement

**Not ready to execute as a full 12-fault confirmatory experiment** — the precondition-matching
layer above is a real, scoped prerequisite, not a formality. **Ready to execute today as a
3-fault (B1, F1, F6) exploratory run** at the matrix and cost described, if that narrower scope is
explicitly approved — the SUT reliability fix and both candidate tracks are confirmed working by
real smoke tests in this task.
