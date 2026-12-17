# Ensemble Size Readiness (brief §7)

Smoke-tested `provengo ensemble --ranking-function=mink5RankingFunction` against
`real_fault_detection_sprint/data/fresh_pool.json` (10 traces) at sizes 3, 5, and 10. All three
completed without error — the CLI/optimizer path is configurable by size with no code change
needed in our research-owned layer.

| Size | Result | Notes |
|---|---|---|
| 3 | rank 76.000, completed in ~114s (under concurrent system load from the stability batch) | normal |
| 5 | rank 92.000, completed in ~161s | normal |
| 10 | rank 92.000, completed in ~141s | **degenerate case** — see below |

## A real edge case, not a bug

At size 10 (== the pool's own size), the optimizer logs:
`WARN [ENSEMBLER] Desired suite size is the same size as the size of samples, therefore sample
will stay the same.` and returns the entire pool unchanged — there is nothing to optimize, since
every trace must be included. This is the correct, sane behavior for that edge case, but it
means **any size-sensitivity experiment using this 10-trace pool cannot actually test size=10 as
an independent condition** — it degenerates to "evaluate the whole pool," not "select 10 best of
N." A size-sensitivity experiment needs a pool strictly larger than the largest size tested (e.g.
a pool of 20+ traces to meaningfully test size=10).

## What is and isn't ready for brief §7's full experiment

- **Ready**: the CLI/optimizer accepts and correctly processes size 3/5/10 with no crashes;
  `seven_feature_evaluator.js`'s feature extraction is size-agnostic (operates per-trace, unioned
  per-ensemble, unaffected by how many traces are in the ensemble); ranking-function normalization
  was not separately re-derived in this phase but no size-dependent anomaly was observed in any of
  the 3 runs.
- **Not ready**: a genuine size=10 (or larger) comparison needs a bigger candidate pool than the
  10-trace `fresh_pool.json` this phase's other experiments standardized on — generating one is
  explicitly out of scope for this phase (brief §3: "use existing candidate pools only"; no new
  pool was generated anywhere in this phase).

## Recommendation

The brief's full ensemble-size experiment (§7) should be run against `ranking_pilot_3fault`'s
existing size3/size5 pools (already present, already independent of `fresh_pool.json`) for a true
3-vs-5 comparison, and against a NEW pool of at least 15–20 traces (generated fresh, following the
real sprint's own documented generation protocol) before size=10 can be tested as anything other
than "the whole pool."
