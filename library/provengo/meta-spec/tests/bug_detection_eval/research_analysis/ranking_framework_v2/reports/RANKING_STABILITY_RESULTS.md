# Ranking Optimizer Stability Results

## Setup

`provengo ensemble --help` was checked directly: there is no `--seed` argument. "Independent
seeds" therefore means independent process invocations with byte-identical CLI arguments, run
one after another, against the same existing pool
(`real_fault_detection_sprint/data/fresh_pool.json`, 10 traces — not a newly generated pool).

3 functions × 3 repeats, size 3, `-a genetic` (the default optimizer):
- `combinedCoverageFunctionV3` — the production baseline.
- `ws1BalancedRankingFunction` — proven mathematically identical to it (prior audit this
  session).
- `mink5RankingFunction` — a clearly different formula, as a contrast case.

Command, unchanged from every prior invocation in this research line:
`provengo ensemble --ranking-function=<fn> --size=3 -s fresh_pool.json -o <out>.json .`
Raw ensembles: `data/stability/ens_<fn>_size3_rep{1,2,3}.json`. Full log:
`logs/stability_repeats.log`. Comparison script: `scripts/compare_stability_results.py`.

## Result

| Function | Reported score (all 3 reps) | Distinct ensembles selected across 3 reps |
|---|---|---|
| `combinedCoverageFunctionV3` | 100.000 / 100.000 / 100.000 | **3 of 3 different** |
| `ws1BalancedRankingFunction` | 100.000 / 100.000 / 100.000 | **3 of 3 different** |
| `mink5RankingFunction` | 76.000 / 76.000 / 76.000 | **3 of 3 different** |

Pool indices selected (sorted tuples of the 3 chosen traces, by position in `fresh_pool.json`):

```
combinedCoverageFunctionV3: (2,5,7) / (0,2,6) / (1,2,6)
ws1BalancedRankingFunction: (3,6,7) / (0,2,6) / (1,2,8)
mink5RankingFunction:       (2,7,8) / (2,6,8) / (0,2,7)
```

Cross-function overlap: `combinedCoverageFunctionV3` and `ws1BalancedRankingFunction` share
exactly one selection, `(0,2,6)`, out of 3 draws each; `mink5RankingFunction` shares none with
either.

## Interpretation

**CONFIRMED** (not merely re-affirmed from a single run, now directly measured): the optimizer
reaches the *same reported score* every time for a given function, but the *specific ensemble* it
settles on varies run-to-run, even for the two functions whose formula is mathematically
identical. This is a genuine property of the optimizer/search procedure on this score landscape
at this pool/size, not an artifact of candidate-pool composition, since both the production
function and its exact mathematical twin behave identically to each other in this respect while
still disagreeing with each other on *which* optimal ensemble to report.

This directly explains — and upgrades from PRELIMINARY to CONFIRMED-mechanism — the second prior
audit's finding that `combinedCoverageFunctionV3` appeared to "tie with random" in one real
fault-detection run while its mathematical twin caught an extra fault on the same saturated
score: both functions have access to the *same set* of equally-optimal ensembles, and which
member of that set either one actually returns is close to arbitrary from one invocation to the
next. A single comparison run cannot distinguish "function A is better than function B" from
"function A got luckier this one time" whenever their landscape is this flat at the optimum.

**What remains open (correctly left as HYPOTHESIS, not resolved by this probe)**: *why* the
genetic optimizer is non-deterministic without an exposed seed — a JVM `HashMap`/`HashSet`
iteration-order dependency, an unseeded `System.nanoTime()`-derived RNG, or genuine population
randomness are all consistent with what was observed, and distinguishing between them would
require reading `StrictGuidedRun.java`'s optimizer internals, which is protected and out of scope
for this pass.

## Recommendation carried into `UPDATED_EXPERIMENT_PROTOCOL.md`

Any future ranking-function comparison that reports "function A selected more faults than
function B" from a *single* run per function is not distinguishing formula quality from this
now-confirmed run-to-run selection variance. ≥3 repeats per function per pool per size, with
detection rates reported as a range or distribution rather than a single number, is the minimum
needed to make that comparison meaningful — this is the single highest-leverage fix available
before any further ranking-function experiment is worth running.
