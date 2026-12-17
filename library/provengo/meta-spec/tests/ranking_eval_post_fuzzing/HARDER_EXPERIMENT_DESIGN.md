# Harder Experiment Design — Critical Review + Follow-Up Design + Feasibility Pilot

Branch `parameter-coverage-redesign` @ `5e637c6` (unchanged throughout this task - verified before
and after). No production code, ranking formula, CTD/State definition, ESS, or mutation-testing
code was touched. Nothing staged, committed, or pushed. `master` unchanged at `44adbe9`; backup
unchanged at `ece67d7`. Raw pilot data lives in a separate sibling directory,
`library/provengo/meta-spec/tests/ranking_eval_harder_pilot/`, so it never mixes with the completed
72-run campaign's own files in `ranking_eval_post_fuzzing/`.

## Task 1 — Critical review of the completed evaluation

1. **72-run results and exhaustive baselines, verified directly from the raw files** (not just
   re-reading the prior summary): `run_results.csv` has exactly 73 lines (1 header + 72 data);
   each `pool*_exhaustive.csv` has exactly 253 lines (1 header + 252 = C(10,5)). All 72
   `scoreMatches` values are `true`.
2. **Coverage saturation, verified directly**: the state/CTD columns of `run_results.csv` contain
   exactly one distinct value across all 72 rows: `100,100`. The saturation claim is correct as
   stated.
3. **Global optima are calculated separately per function - confirmed, after fixing a real bug**
   (see below): each pool's exhaustive summary JSON has a distinct `min`/`max`/`mean` per one of
   the 8 functions (not one column reused for all) - e.g. pool 1's true maxima are 100 (ws1),
   100 (mink2), 96.7 (mink3), 90 (mink5), 100 (iw2), 86.8 (hy2), 93.7 (hy3), 100 (production) -
   genuinely different per function, as they should be.
4. **Correlation and overlap methodology**: `score_correlation.csv` is the Pearson correlation,
   across all 72 real selected ensembles, of every function's score *evaluated on whatever
   ensemble was actually selected* (by any of the 8 functions) - it measures whether two formulas
   tend to react alike to the same ensembles, independent of which one chose it. `"constant"`
   (not `0`/`NaN`) is reported where a function scored identically on every ensemble - Pearson is
   mathematically undefined there, and reporting it as 0 would misleadingly imply "no
   relationship" rather than "no variation to correlate." `ensemble_overlap.csv` is the Jaccard
   overlap of the *specific trace indices* selected by each pair of functions, within the same
   pool and repetition - it measures whether functions pick the same 5 traces, a different
   question from score correlation (two functions can pick different traces and still agree on
   scores, or vice versa).
5. **Whether the `hy2ProfileBLinearRankingFunction` underperformance was optimizer behavior or a
   scoring bug: neither. It was a bug in this evaluation's own post-hoc analysis script
   (`optimizer_vs_exhaustive.js`), not in `ensemble-code.js`, not in the genetic optimizer, and not
   real behavior of any kind.** Full root cause, fix, and corrected numbers:
   `CORRECTION_hy2_optimizer_finding.md`. In short: a CSV field containing the comma-joined,
   quote-wrapped combo indices (`"0,1,2,3,4",90,85,...`) was re-read with a naive
   `line.split(",")` that doesn't understand CSV quoting, silently shifting every score column by
   up to 4 positions. The *never-reparsed* summary JSON (written straight from in-memory arrays)
   was correct all along, which is exactly how this was caught: it disagreed with the corrupted
   CSV-derived numbers. **Corrected finding: all 8 functions, on all 3 pools, every repetition -
   the real optimizer's achieved score exactly equals the true exhaustive global maximum.** There
   is no optimizer-quality problem with any function. `EXPERIMENT_RESULTS.md` and
   `FINAL_RECOMMENDATIONS.md` have been corrected in place with visible correction notices.

**Does the existing evaluation provide meaningful evidence about ranking-function effectiveness,
or primarily validate implementation correctness?** Primarily the latter, and that is a legitimate
and valuable result in its own right, not a shortfall. What it solidly established: all 8
functions are correctly implemented, Rhino-compatible, and CLI-selectable; the production
default and research functions behave sanely; the genetic optimizer reliably finds the true
optimum at this scale. What it did *not* establish: which function is more *useful* - because at
pool=10/ensemble=5, the search space (252 ensembles) and the coverage ceiling (26-unit CTD, 5
state features) are both small enough that most functions trivially saturate, leaving no
real-world selection pressure to observe. Section 2 below is designed specifically to create that
pressure.

## Task 2 — Harder configuration: evaluation of the three candidates

| Candidate | C(n,k) | Exhaustive feasible? | Pool file size (est.) | Coverage-saturation risk | Distinguishes 8 functions? |
|---|---|---|---|---|---|
| Pool 15, ensemble 5 | 3,003 | **Not safely** - est. ~555MB pool file, right at/over Node's ~512MB (`0x1fffffe8` chars) string-read ceiling | ~555MB | **Likely still high** - more pool diversity at fixed ensemble size tends to make full coverage *easier* to reach, not harder (see pool-20 evidence below) | Unproven, and the verification tooling itself is at risk of breaking |
| Pool 20, ensemble 5 | 15,504 | **No - confirmed infeasible**, see pilot | 731MB (measured) | **Confirmed not harder** by itself (see pilot) | Could not even be checked - Node couldn't read the file |
| Pool 20, ensemble 3 | 1,140 | **No - confirmed infeasible** (same file, same read failure) | 731MB (measured) | Unknown - blocked by the same read failure | Unknown - blocked |

**Do not assume pool size alone makes coverage harder - confirmed, concretely, not just
theoretically.** A bigger pool gives the optimizer *more* candidate traces to choose only 5 (or 3)
from; if anything this makes it *easier*, not harder, to assemble a fully-covering ensemble,
because the chance that *some* 5-trace subset of a bigger, more diverse pool covers everything
only goes up. The real lever is the **ratio of ensemble size to the number of things that need
covering** (26 CTD units + 5 state features = 31), not pool size in isolation.

### The feasibility pilot found a hard technical ceiling, not just a soft one

Generating the pool=20 candidate pool (730,853,085 bytes - measured, not estimated) and attempting
to exhaustively analyze it in Node failed immediately and deterministically:

```
Error: Cannot create a string longer than 0x1fffffe8 characters
    at Object.readFileSync (node:fs:441:20)
code: 'ERR_STRING_TOO_LONG'
```

This is V8's hard UTF-8 string length ceiling (~512 MiB), hit while trying to `readFileSync` the
pool file as a string - **before** any combinatorics or scoring even runs, so it affects *both*
candidate ensemble sizes (5 and 3) identically; there is no way to exhaustively analyze a pool
this large with the current Node-based tooling, full stop. At this model's current per-event
payload size (traces at `--max-length 80` run ~470-490KB/event due to each event's serialized
Rhino callback closure - confirmed in `EXPERIMENT_PROTOCOL.md` §4 - giving ~37MB/trace), the
ceiling is crossed somewhere around **13-14 traces**, meaning pool=15 is already right at the
edge and pool=20 is clearly over it. This is not a slow-but-possible situation; it is a hard
failure of the exact Node-based independent-verification methodology this whole research program
has relied on throughout (CLI-vs-Node score checking, exhaustive baselines). The real Java-based
CLI itself would likely still *run* at pool=20 (it is not Node, no V8 string ceiling) - but this
evaluation's ability to *independently verify* anything about it would be gone, which is not an
acceptable trade per this program's own established integrity standard.

Fixing this properly (e.g. a streaming JSON parser, or reducing the model's own per-event payload
size) is out of scope here - the second option is production/model territory, explicitly
off-limits, and the first is nontrivial engineering, not a quick pilot fix.

### Recommended configuration: keep pool size 10, reduce ensemble size to 3

This avoids the technical ceiling entirely (reuses the *already-generated, already-verified*
pool=10 files from the completed campaign, read-only - zero new pool-generation cost) and
*does* measurably increase difficulty, confirmed by real, free (offline) exhaustive re-analysis
of the existing pools at k=3 instead of k=5:

| Pool | % of all possible ensembles reaching full (state+CTD) coverage, k=5 | same, k=3 |
|---|---|---|
| pool1 | 77.8% | **47.5%** |
| pool2 | 97.6% | **75.8%** |
| pool3 | 83.3% | **43.3%** |

Full coverage is still reachable by many ensembles at k=3 (so this is not yet a "hard" regime),
but the saturation drops by roughly half, and individual-function score ranges widen measurably
(e.g. on pool 1: `mink5` mean/max goes from 74.0/90.0 at k=5 to 64.2/78.0 at k=3; `hy2ProfileBLinear`
from 67.6/86.8 to 67.4/98.0 - note the *max* for hy2 actually rose on pool1's smaller-ensemble
search, a reminder that "harder" does not mean "uniformly lower," it means "more spread/less
saturated"). Full per-function distributions: `ranking_eval_harder_pilot/pools/existing_pool*_k3_summary.json`.

## Task 3 — Feasibility pilot (small, separate from the completed campaign)

All pilot artifacts are in the sibling directory `ranking_eval_harder_pilot/` - raw pools,
ensembles, and results never touch `ranking_eval_post_fuzzing/`'s own files (only read from them,
read-only, where noted). Disk headroom checked before and after (90-115GB free throughout,
comfortably clear of any safety floor).

**Offline (zero real executions, reuses existing pool1/2/3.json read-only):**
- Exhaustive re-analysis of all 3 existing pools at k=3 (C(10,3)=120 each) - table above.
- Exhaustive re-analysis of the same pools at k=5 with the new full-coverage-percentage metric
  added, for a clean apples-to-apples comparison (also used above).

**One small new real pool, to test the pool-size lever directly:**
- `pilot_pool20.json`, 20 fresh traces, `--max-length 80`, against a freshly reset SUT - the
  technical-ceiling finding above.

**3 small real CLI executions (not a new campaign), at ensemble=3 against the existing,
already-validated `pool1.json` (read-only reuse):**

| Function | CLI rank | Matches exhaustive k=3 max for pool1? |
|---|---|---|
| combinedCoverageFunctionV3 | 100.000 | yes (100.0) |
| mink5RankingFunction | 78.000 | yes (78.0) |
| hy2ProfileBLinearRankingFunction | 98.000 | yes (98.0) |

All three outputs parsed as valid JSON on the first attempt (the same validate-before-trust
safeguard from the completed campaign was applied; files here are smaller - ~109-111MB at
ensemble=3, vs. ~170-190MB at ensemble=5 - and none needed a retry this time). **The optimizer
still finds the literal global optimum even at ensemble=3** - reducing ensemble size increases
*coverage-saturation* difficulty and *score-range* difficulty, but does not, by itself, create any
gap between the optimizer and an exhaustive/random baseline (the search space, C(10,3)=120, is
still trivially small for a genetic algorithm). **Distinguishing ranking-function
*effectiveness*** and **stress-testing the *optimizer's search quality*** are different goals that
likely need different configurations - this pilot's data supports the former (ensemble-size
reduction) but not the latter (which would need a search space too large for the current
Node-based verification tooling to check, per the technical ceiling above).

## Task 4 — HY2 investigation

Fully resolved under Task 1 item 5 and `CORRECTION_hy2_optimizer_finding.md`: there is nothing to
explain in terms of objective-function characteristics, optimizer convergence, or search-budget,
because **there was no real underperformance** - the original finding was an artifact of a
CSV-parsing bug in this evaluation's own `optimizer_vs_exhaustive.js`. The one category that *does*
apply is **"implementation problem"** - but in this evaluation's analysis tooling, not in
`hy2ProfileBLinearRankingFunction` itself, not in the optimizer, and not in `ensemble-code.js`. No
change was made to the formula, per the task's instruction.

## Computational cost estimate for the recommended next step

Pool size 10 / ensemble size 3, same 3 pools (reused, zero regeneration cost), same 8 functions,
same 3 repetitions = still 72 real CLI executions, matching the completed campaign's scale, but:
- No new pool generation needed (saves ~25-115s x 3 pools from the original campaign).
- Smaller ensemble output files (~109-111MB vs ~170-190MB observed here), so proportionally less
  disk and less exposure to the large-file I/O truncation issue from
  `INCIDENT_large_file_io_corruption.md` - the same validate-and-retry safeguard should still be
  applied as a precaution, not because this pilot saw it recur.
- Comparable or slightly faster per-run CLI time (~80s "Ensemble created" observed here vs. a
  broadly similar range in the completed campaign).
- Estimated total disk for 72 runs: ~72 x 110MB ~= 7.9GB (vs. 8.2GB observed for the completed
  ensemble=5 campaign) - essentially the same order of magnitude; 90GB+ free is more than enough.
- Estimated total wall-clock: similar to the completed campaign's run (several hours), since the
  dominant cost is CLI process startup + genetic search time per invocation, not file size.

## Experimental limitations (carried forward, plus new ones found here)

- Still no verified seed control (unchanged from `EXPERIMENT_PROTOCOL.md`).
- Node-based exhaustive/independent-verification tooling has a hard, now-measured ceiling around
  13-14 traces at the model's current `--max-length 80` per-event payload size; any future attempt
  to scale pool size past that needs either a streaming JSON reader or a change to trace length/
  payload size (model territory, out of scope here).
- The ensemble=3 pilot is 3 real executions on 1 pool - a feasibility check, not a powered
  comparison; the proposed full protocol below is what would actually answer the research
  questions.

## Proposed full evaluation protocol (for approval - not run yet)

Mirror the completed campaign exactly, with one change: **ensemble size 3 instead of 5**, reusing
the same 3 existing pools (`pool1.json`/`pool2.json`/`pool3.json`, read-only) instead of generating
new ones. Same 8 functions, same 3 repetitions, same metrics, same integrity checks (CLI-vs-Node
verification, exhaustive-baseline comparison, overlap/correlation analysis), same output structure
(a new sibling directory, e.g. `ranking_eval_post_fuzzing_k3/`, so the completed ensemble=5
results are never touched or mixed in). 72 real executions, same order of disk/time cost as the
completed campaign, now with a meaningfully lower coverage ceiling (43-76% exhaustive full-coverage
rate instead of 78-98%) to actually create room for the 8 functions to be told apart on coverage,
not just on their own internal formulas.

**Waiting for approval before running this or any other full campaign**, per the task's explicit
instruction.
