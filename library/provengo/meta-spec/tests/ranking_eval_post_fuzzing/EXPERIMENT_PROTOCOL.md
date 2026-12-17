# Ranking Function Evaluation on the New Single-Event Architecture — Experiment Protocol

Written before the main experiment's results were analyzed (validation results were already known
to be clean at the time of writing - see `VALIDATION_REPORT.md` - but no ranking-behavior
conclusions existed yet). Branch `parameter-coverage-redesign` @ `5e637c6` (content identical to
`f90b081`, the validated Rhino-fix commit - `5e637c6` is that same commit after a message-only
amend stripping an attribution trailer). Master `44adbe9`, research backup
`parameter-coverage-redesign-backup-ece67d7`, both unchanged throughout.

## 1. Research questions

1. Do the seven candidate ranking functions (`ws1BalancedRankingFunction`, `mink2`, `mink3`,
   `mink5`, `iw2ProfileB`, `hy2ProfileBLinear`, `hy3ProfileALog`) and the production default
   (`combinedCoverageFunctionV3`) select **meaningfully different ensembles** under the new
   single-event-actions architecture, or do they converge to similar/identical selections?
2. Do State Coverage and CTD Coverage trade off differently depending on which function is used,
   or does one dimension dominate regardless of formula?
3. Are any observed differences **robust** across independent trace pools and repetitions, or do
   they look like optimizer noise?
4. Does the real genetic optimizer meaningfully outperform a random/exhaustive baseline on the
   *same* pool and *same* objective, for each function?

This is explicitly **not** a bug-detection study (no mutation testing, no bug injection - that is a
separate, later step owned by a different part of this research program) and explicitly **not**
an attempt to declare one function "better" purely from a higher raw score (Integrity Check #4).

## 2. Variables

- **Independent variables**: ranking function (8 levels), trace pool (3 independent pools),
  repetition (up to 3 per function per pool).
- **Dependent variables**: State Coverage %, CTD Coverage %, combined score, per-feature and
  per-unit hit detail, selected trace identity/overlap, cross-function score on the same selected
  ensemble.
- **Held fixed**: `--size 5` (ensemble size), `--size 10 --max-length 80` (pool generation),
  genetic optimizer defaults (no `--algorithm`/`--num-of-generations`/etc. override), the live
  reference `sut.py` on `localhost:23242`, reset before each pool's sampling.

## 3. Design

- **3 independent fresh trace pools**, 10 traces each, generated via
  `provengo sample --overwrite --size 10 --max-length 80 -o pools/poolN.json .` against a freshly
  reset SUT.
- **8 ranking functions** x **up to 3 repetitions** per pool = up to 24 ensemble runs per pool,
  72 total, via
  `provengo ensemble -s pools/poolN.json -o raw_ensembles/poolN_fn_repK.json --ranking-function=fn --size=5 .`.
- **Random/exhaustive baseline per pool**: since each pool has exactly 10 traces and the ensemble
  size is 5, `C(10,5) = 252` - small enough to **exhaustively enumerate**, not just randomly
  sample. For each pool, every one of the 252 possible 5-trace ensembles is scored with every one
  of the 8 functions, entirely offline in Node against the same real `ensemble-code.js`. This is a
  *stronger* baseline than random sampling (exact distribution, not an estimate) and uses the
  *same* pool and *same* objective function per the task's requirement - optimizer quality
  (does the genetic search find a high-percentile ensemble) is reported separately from
  ranking-function quality (what the exhaustive distribution itself looks like per function).

## 4. Controls and limitations (declared up front)

- **No verified seed control.** `provengo sample --help` and `provengo ensemble --help` expose no
  seed/determinism flag for either the sampler or the genetic optimizer. Repeated runs on the
  *same* pool are therefore not guaranteed to be identical, and cross-pool comparisons are
  independent samples, not controlled replicates. This is stated explicitly wherever repetitions
  or pools are compared - no claim of statistical independence beyond "different pools are
  different random draws from the same model" is made.
- **New architecture, not comparable to pre-Fuzzing numbers.** The CTD universe is 26 units (was
  72 pre-redesign); State Coverage is still 5 features. Any number from
  `advisor_ranking_comparison`/`advisor_ranking_comparison_postfix` (pre-single-event-actions) is
  used only as a *methodological* reference (what to measure, how to structure the CSVs), never as
  a numeric baseline to compare against (Integrity Check #1/#2).
  `tests/CTD_REDESIGN_ANALYSIS.md`/`CTD_IMPLEMENTATION_REPORT.md` document the 26-unit design this
  evaluation measures against.
- **Genetic optimizer is stochastic and single-shot per invocation.** Each CLI invocation runs one
  full genetic search; "repetitions" are independent CLI invocations, not internal restarts. 3
  repetitions is enough to see gross variance, not enough for a tight confidence interval - this
  evaluation reports descriptive statistics only (mean/std across up to 9 samples per function: 3
  pools x 3 reps), no significance testing, matching this research program's established practice
  in `PROTOCOL_PHASE11B.md` (n too small for p-values).
- **Trace/event sizes are large under the current model** (each event carries a serialized Rhino
  callback closure, observed at a near-constant ~470-490KB/event at `--max-length 80`, i.e.
  roughly 35-40MB per 80-event trace). This is a real, confirmed characteristic of the current
  model/sampler (verified by direct inspection, not a bug introduced by this evaluation) and
  governs the disk-safety budgeting in §8 below - it does not affect correctness of any score.

## 5. Metrics collected (see `scripts/record_run.js` for the exact computation - all of it calls
unmodified functions from the real `ensemble-code.js`, never reimplements scoring logic)

Per real CLI execution: CLI-printed rank, independently Node-recomputed score for the function
actually used, the cross-scored value of **all 8 functions** on that same selected ensemble (for
correlation analysis), State Coverage %, CTD Coverage %, per-feature hit booleans (5), CTD units
hit count and outside-universe count, the selected ensemble's trace identity (sha256 hash per
trace) and its indices back into the source pool, pool/ensemble sizes.

Per pool, offline: the exhaustive 252-ensemble x 8-function score distribution, for optimizer-vs-
baseline comparison and for computing each real run's percentile within that true distribution.

## 6. Scientific integrity checks applied (see task spec items 1-10) - how each is satisfied here

1. No 72-unit/26-unit comparison is made; this evaluation only ever reports 26-unit-based numbers.
2. No pre-Fuzzing data is loaded or merged into any statistic in this directory.
3. No bug-detection claim is made from any coverage number.
4. "Different" and "higher-scoring" are reported as separate findings; `FINAL_RECOMMENDATIONS.md`
   is explicit about which claim each conclusion is making.
5. Ranking *diversity* (ensemble overlap, score correlation) is reported separately from any
   notion of "quality" (which this evaluation does not define, by design - that is the future
   bug-detection study's job).
6. Every failed/skipped run is appended to `FAILED_RUNS.txt` (created only if it happens) and
   called out by count in `EXPERIMENT_RESULTS.md`, never silently dropped.
7. Raw pool files, raw per-run ensemble files, and per-trace sha256 hashes are all preserved
   on disk under this same directory.
8. No missing repetition is filled with an estimate; a missing cell is reported as missing.
9. All 8 functions are run against the *same 3 pools* (not function-specific pools).
10. Every real run's CLI-printed rank is checked against independent Node recomputation
    (`record_run.js` aborts that specific run as a mismatch, rather than silently accepting it, if
    the two differ by more than 0.01 - comfortably above CLI print rounding noise and comfortably
    below any value a real scoring bug would produce).

## 7. Disk/execution safety

Pre-flight and before-each-pool checks against `df --output=avail /c`), with a 20GB hard floor
(raised from an initial 10GB once real trace sizes were measured at ~35-40MB/trace - see §4) -
the run halts itself and writes `STOPPED_EARLY.txt` rather than continuing if available space ever
drops below the floor. 129GB was free at the start of this evaluation on a 476GB volume; estimated
worst-case consumption for the full 72-run design plus 3 pools is on the order of 14-15GB (pools:
3 x ~37MB/trace x 10 traces ~= 1.1GB; ensembles: 72 x ~37MB/trace x 5 traces ~= 13.3GB) - comfortably
inside the floor. The project's own prior disk-space incident (free space dropping to ~87MB on this
same volume, from an unrelated external cause) is the reason this check exists at every pool
boundary, not just once at the start.

## 8. Reproducibility

- Git commit: `5e637c6dab9417b01cc5810e8d5ee44b134187c8` (branch `parameter-coverage-redesign`).
- Provengo CLI: `Provengo.uber.jar` at `C:\Program Files\Provengo\Provengo Cli\`, dated
  2026-01-10 (per the jar's own file timestamp), Provengo CLI 0.9.5 (per
  `provengo.yml`'s own config-reference comment) - same jar used throughout this whole research
  program. Runtime: Node.js v22.17.0; OpenJDK 17.0.18 (`java -version`).
- SUT: `library/sut/sut.py` (the real reference implementation, not a mutant), reset via
  `POST http://127.0.0.1:23242/reset` before each pool's sampling.
- Exact commands are the ones in `scripts/run_all.sh`, run unmodified.
- Every pool's per-trace sha256 hash is written to `pools/poolN_trace_hashes.json`; every run's
  selected-ensemble trace hashes and their indices back into the pool are in
  `raw_results/poolN_fn_repK.json`.
