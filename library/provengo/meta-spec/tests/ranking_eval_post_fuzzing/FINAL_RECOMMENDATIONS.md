# Final Recommendations — Post-Fuzzing Ranking Function Evaluation

Based on 72/72 completed real executions across 3 independent pools (see `EXPERIMENT_RESULTS.md`
for full numbers). All claims below separate "different" from "higher-scoring" and "quality" from
"diversity," per the task's integrity checks - none of this is a bug-detection conclusion.

**Correction (2026-11-18): an earlier version of this section singled out
`hy2ProfileBLinearRankingFunction` as underperforming the optimizer's exhaustive baseline. That
claim was wrong - caused by a CSV-parsing bug in this evaluation's own analysis script, not by
optimizer or formula behavior. See `CORRECTION_hy2_optimizer_finding.md`. The corrected finding is
the opposite: the optimizer finds the literal global optimum for every one of the 8 functions, on
every pool, every time - there is no standout underperformer.**

## Which functions are meaningfully different

- **`mink2RankingFunction`** is the least correlated with the other MINK/HY functions (r=0.67-0.82
  vs. 0.82-0.97 among the rest) while also, like the production default, always finding the exact
  global optimum. It looks like the most distinct *well-behaved* alternative to the production
  default among the seven research functions.
- **`mink5RankingFunction`** and **`hy2ProfileBLinearRankingFunction`** are the most tightly
  correlated pair (r=0.97) among functions that vary at all - they appear to respond to largely
  the same ensemble properties.

## Which functions appear redundant (at this configuration)

`ws1BalancedRankingFunction`, `iw2ProfileBRankingFunction`, and the production default
`combinedCoverageFunctionV3` are statistically indistinguishable from each other in this
evaluation: all three scored *exactly* 100 on *every* one of the 72 real selected ensembles, and
all three always land on the exhaustive global optimum. This does not mean they are the same
formula (their definitions differ) - it means **this experimental configuration (10-trace pools,
5-trace ensembles, 26-unit CTD) is too easy for them to show any difference**. Any claim that they
are redundant in general, or interchangeable with the production default, would be premature;
what is actually shown is that a harder configuration is needed to tell them apart.

## Which functions deserve further evaluation

1. **`mink3RankingFunction`** and **`hy3ProfileALogRankingFunction`** - both show real,
   non-saturated variance (std 1.57 and 1.65) and strong-but-not-perfect correlation with the
   MINK5/HY2 pair; worth checking whether that variance tracks something meaningful (e.g.
   per-feature repetition/balance) or is just a byproduct of the achievable maximum itself varying
   slightly by pool, with a harder pool.
2. **`mink2RankingFunction`** as the best-behaved distinct alternative found here - a reasonable
   second candidate alongside the production default for the next, harder-configuration round.

## Recommended next research step

**Re-run this same protocol with a harder configuration before drawing any further conclusions.**
The single biggest limitation surfaced here is that full State+CTD coverage is trivial at this
pool/ensemble size under the new, smaller 26-unit CTD universe - six of eight functions never
showed a single point of separation on coverage, and three never varied at all. Concretely:
increase the pool-to-ensemble ratio (e.g. 20-trace pools with a 5-trace ensemble, or keep 10
traces but drop ensemble size to 3) so that no function can trivially reach full coverage, then
repeat this exact protocol (same 8 functions, same metrics, same integrity checks) and see whether
the differences found here persist, sharpen, or disappear. Only after that - and still before any
mutation-testing/bug-detection step, which remains explicitly out of scope - should a subset of
these 8 functions be selected to carry forward.

## What is robust vs. preliminary

- **Robust** (reproduced across all 3 independent pools, 9/9 runs each): the saturation of
  ws1/iw2/production at 100; the genetic optimizer reaching the literal global optimum for every
  one of the 8 functions, every pool, every time (no optimizer-quality problem found for any
  function); score-level determinism combined with ensemble-level non-determinism within a fixed
  pool.
- **Preliminary** (n=9 per function, no significance testing, single configuration): the specific
  correlation values between MINK3/MINK5/HY2/HY3; the claim that mink2 is "the most distinct
  well-behaved alternative" - true in this configuration, not yet shown to generalize.
