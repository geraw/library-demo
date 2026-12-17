# Task 0 — Replay-Only Mutation Saturation Check

Branch `parameter-coverage-redesign` @ `5e637c6` (verified unchanged throughout). Replay-only:
no new mutant generated, no new `provengo sample`/`ensemble` call, no production code/ranking
formula/ESS file touched, nothing staged/committed/pushed. All historical mutation evidence
(`mutation_pilot/`, `phase15_evaluation/`, `phase19_oracle_completion/`, etc.) was read and
executed (each mutant's own existing SUT file, started as a fresh server process) but never
modified. New output is entirely under this directory,
`library/provengo/meta-spec/tests/bug_detection_eval/task0_saturation/`.

## Step 1 — M4 verification

**M4 (hold-cap) is confirmed reachable**, two independent ways:
1. **Static scan** (`verify_m4_reachability.js`, read-only over the 3 existing pools): found 17
   trace-level occurrences of a book receiving 2-4 *successful* (`expectedResponseCodes: [201]`)
   hold-creations, across all 3 pools - the exact precondition M4's mutant incorrectly rejects.
2. **Live replay confirmation**: M4 actually diverges from the reference on 9 of 29 usable
   traces (31.0% trace-level detection rate, see Step 3) - not merely theoretically reachable,
   actually triggered and detected in this concrete replay.

**Included set for Steps 2-4, per the approval's own instruction: M1, M2, M3, M4, M5, N2, N3,
C1** (N1, C2, C3 excluded as confirmed obsolete in the design phase).

## Step 2 — Replay-only evaluation

Reused the 3 existing, already-verified pools (`ranking_eval_post_fuzzing/pools/pool{1,2,3}.json`,
read-only) and the already-selected ensembles from both completed campaigns
(`ranking_eval_post_fuzzing/run_results.csv` for size 5, `ranking_eval_ensemble3/run_results.csv`
for size 3) - **no new genetic optimization was run.** All 9 SUT instances (reference, port
23242; M1-M5 on their own historical default ports 23251-23255; N2/N3 on 23257/23258; C1 on
23261) were started fresh from their existing, unmodified files and replayed against every
distinct trace in the 3 pools.

**An anomaly was found and resolved, not left unexplained**: pool 1, trace #1 produced an
`UnmappedIdError` ("Unmapped placeholder: BOOK4") on **every** target, including the unmodified
reference SUT. Investigated directly (not assumed transient): the trace itself references
`bookId: "@{BOOK4}"` at event #55 to verify a loan listing, but `createBook` for model-local id 4
does not occur until event #74 - **later** in the same trace's own event array. Re-replaying this
one trace in isolation reproduced the identical failure deterministically (not a one-off network
blip), confirming a genuine ordering property of this specific recorded trace, unrelated to any
mutation (it fails identically on the unmodified reference). **This one trace (of 30) is excluded
from all analysis below**, consistent with this research program's established practice of
disclosing rather than hiding or silently working around an anomalous trace
(`phase22_final_experiment/phase22_report.md`'s own `INVALID_BASELINE` handling is the direct
precedent). 29/30 traces were usable.

**A second finding needed resolution before trusting the matrix: C1 never showed a single
divergence on any trace, against any target - including its own mutant.** This is not a
reachability or saturation finding; it is a confirmed **oracle limitation**. C1's real divergence
(`phase17_sensitivity/defect_family_catalog.md`'s own documentation, independently re-confirmed
here) is in **response body content** - the combined `GET /loans?userId=&bookId=` filter returns
a different *list* under AND vs. OR semantics, never a different *status code*. This replay's
oracle (reused from the historical `HISTORICAL_STATUS_ONLY` approach, deliberately, for
consistency with every other mutant here) only compares actual status codes against each event's
own recorded `expectedResponseCodes` - by construction, it cannot see a content-only divergence.
**C1 is marked `NOT_MEASURABLE` throughout this report, not "0% detected"** - those are different
claims, and conflating them would misreport a real capability gap as a saturation finding.

## Step 3 — Saturation analysis

### Per-mutant, per-trace (pool-blind, 29 usable traces)

| Mutant | Reachable | Detection rate | Always detected? | Never detected? |
|---|---|---|---|---|
| M1 | Yes | 37.9% (11/29) | No | No |
| M2 | Yes | 55.2% (16/29) | No | No |
| M3 | Yes | 44.8% (13/29) | No | No |
| M4 | Yes (confirmed Step 1) | 31.0% (9/29) | No | No |
| M5 | Yes | 82.8% (24/29) | No | No |
| N2 | Yes | 79.3% (23/29) | No | No |
| N3 | Yes | 51.7% (15/29) | No | No |
| C1 | Yes (design phase) | **NOT_MEASURABLE** (oracle limitation) | - | - |

None of the 7 measurable mutants is trivially always-detected or never-detected at the raw,
individual-trace level - a materially healthier picture than the historical N1-N3/C1-C2 track's
own ALMOST_GUARANTEED/ALMOST_IMPOSSIBLE findings (§2.4 of the design report), which makes sense:
M1-M5 were never put through that rigorous saturation methodology before, and N2/N3 are now being
measured against a different model/architecture than when they were written.

### Per-mutant, per-ensemble-size (the question that actually matters: does ensemble-level OR-aggregation erase this signal?)

54 cells each (3 pools x 6 candidate functions x 3 repetitions), using each function's own
already-selected ensemble from the relevant completed campaign - **0 indeterminate cells** for
any mutant except C1 (no real ensemble's outcome depended solely on the excluded trace).

**Ensemble size 5:**

| Mutant | Detection rate | Always detected | Discriminates between functions? | Which function ever misses it |
|---|---|---|---|---|
| M1 | 100% | Yes | No | - |
| M2 | 100% | Yes | No | - |
| M3 | 100% | Yes | No | - |
| M4 | 100% | Yes | No | - |
| M5 | 100% | Yes | No | - |
| **N2** | **98.1%** | **No** | **Yes** | `mink2RankingFunction` (88.9%, everyone else 100%) |
| N3 | 100% | Yes | No | - |
| C1 | NOT_MEASURABLE | - | - | - |

**Ensemble size 3:**

| Mutant | Detection rate | Always detected | Discriminates between functions? | Which function ever misses it |
|---|---|---|---|---|
| M1 | 100% | Yes | No | - |
| M2 | 100% | Yes | No | - |
| **M3** | **96.3%** | **No** | **Yes** | `combinedCoverageFunctionV3` (77.8%, everyone else 100%) |
| M4 | 100% | Yes | No | - |
| M5 | 100% | Yes | No | - |
| N2 | 100% | Yes | No | - |
| **N3** | **98.1%** | **No** | **Yes** | `combinedCoverageFunctionV3` (88.9%, everyone else 100%) |
| C1 | NOT_MEASURABLE | - | - | - |

**The central finding of Task 0: even after dropping to ensemble size 3, 5 of the 7 measurable
mutants (M1, M2, M4, M5, and N2-at-size-3 or N3-at-size-5 depending on which size) are still
*fully* saturated at the ensemble level** - OR-aggregating over even just 3 member traces is
already enough to erase the real, non-trivial trace-level variation (31-83%) these same mutants
show individually. Only **M3 (at size 3)**, **N3 (at size 3)**, and **N2 (at size 5)** show any
discrimination at all between the 6 candidate functions - and in every one of those three cases,
the discrimination is a single function (`combinedCoverageFunctionV3` or `mink2`) occasionally
*missing* a detection that the other five functions always catch, not a rich multi-way spread.

## Step 4 — Candidate mutant selection for the full evaluation

**Selection criterion, decided before looking at which function detects what (per the design's
own bias-avoidance rule): a mutant is included only if it shows non-saturated, discriminating
behavior at the ensemble level, for at least one of the two sizes already run.**

- **Include: M3, N3, N2.** Each shows real ensemble-level discrimination (M3 and N3 at size 3,
  N2 at size 5) - the only three mutants of the eight investigated that are not already fully
  saturated at some already-tested configuration.
- **Exclude for now: M1, M2, M4, M5.** Confirmed reachable, confirmed genuinely triggered at the
  trace level (31-83%), but **fully saturated (100%, zero discrimination) at both ensemble sizes
  already tested.** This is not a claim they are bad mutants - only that neither ensemble size
  tried so far is hard enough to make them useful for comparing these 6 functions. If a still
  harder configuration is explored later (smaller ensemble, or some other lever), these 4 should
  be re-checked before being permanently dropped - this exclusion is scoped to the two
  configurations actually measured here, not a general verdict.
- **Defer: C1.** Confirmed reachable, but not measurable with the status-only oracle this Task 0
  implements. Building the content-aware "subset of each single-filter result" check the design
  report (and the historical catalog, independently) already identified as the missing piece is
  a prerequisite before C1 can be included in any comparison - not attempted here, per "do not
  generate or modify mutations" and the task's own replay-only scope.

**This selection is based purely on the reachability and saturation evidence above - not on
which of the 6 ranking functions happened to detect more mutants.** Where a mutant does
discriminate, it is always the *same type* of asymmetry already found in
`ranking_eval_ensemble3/CROSS_EVALUATION.md` (the coverage-only functions,
`combinedCoverageFunctionV3`/`mink2`, occasionally underperforming relative to the balance-seeking
cluster) - noted here as a cross-check that the two independent lines of evidence (ranking-score
cross-evaluation and mutation detection) are not contradicting each other, not as a reason either
signal was favored in the mutant-selection decision itself.

## Limitations and remaining uncertainties

- **Only 3 mutants survive with any discriminating signal, and each shows only a single
  function ever missing** - this is a narrow basis for the planned full six-function comparison;
  the resulting study's statistical power will be limited by this, not by sample size alone.
- **C1 remains entirely unmeasured** - a real, not-yet-closed gap, not a confirmed-zero result.
- **The excluded trace (pool 1, trace #1)** reduces the usable trace corpus to 29/30; its effect
  on any specific already-selected ensemble was checked directly (0 indeterminate cells) and
  found negligible for this analysis, but it was never regenerated or repaired.
- **M1-M5's exclusion is configuration-scoped**, not a permanent verdict, as stated in Step 4 -
  a configuration harder than ensemble size 3 (not evaluated here, and no new CLI runs were made
  to test one) might revive their usefulness.
- **Statistical analysis**: as in both completed ranking campaigns, n=3 pools x 3 reps = 9 samples
  per function per mutant; descriptive only, no significance testing claimed.
- This remains a **replay-only check against the SAME traces and ensembles already produced by
  both completed ranking campaigns** - it has not yet measured anything with a genuinely new
  mutant-aware ensemble selection (i.e., no ranking function was ever asked to optimize *for*
  mutation detection; these are simply the coverage-optimized ensembles each function already
  produced, scored post-hoc against mutants they were never selected with in mind).
