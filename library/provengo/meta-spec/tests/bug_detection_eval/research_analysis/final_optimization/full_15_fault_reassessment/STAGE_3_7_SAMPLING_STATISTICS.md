# Stage 3.7, Decision 2/3/7: Population-Mixing and Pool-Drawing — Empirical Validation

## Methodology implemented (matching the user's approved decisions exactly)

Per decisions 2/3/7: build ONE shared candidate population (natural traces + generator-seeded
candidates, mixed), then draw pre-registered fresh pools as plain independent random samples from
that population — **never** manually insert a seeded trace into any individual pool. This script
(`scripts/sampling_validation.py`) does exactly that: no pool is hand-edited; every pool is
`random.sample(population, 10)`.

- **Natural traces**: 150 real traces reused from 15 existing pools
  (`phase_6_final_state_validation/data/pools_p6/pool_0..14.json`) — real `provengo sample` output,
  not regenerated (no new SUT runs needed for this validation question).
- **Seeded traces**: parameterized B2/B3 variants from Decision 1 (`generate_batch`, 19 of each at
  seeds 1000+/2000+, to hit the target ratio against this population size).
- **Population size**: 150 + 19 + 19 = 188.
- **r (requested)**: 10% per fault family. **r (actual, this population)**: 10.11% each (19/188) —
  close to the target; exact 10% isn't achievable with integer counts against a fixed natural-trace
  count, disclosed rather than rounded away.

## Empirical result — does 10% behave as the original proposal predicted?

Drew **500 independent pools** of size 10 (seed 42) from the 188-trace population.

| | B2 | B3 |
|---|---|---|
| Pools with ≥1 opportunity | 329/500 | 346/500 |
| **Empirical P(opportunity in pool)** | **65.8%** | **69.2%** |
| Exact hypergeometric P (pop=188, seeded=19, pool=10) | 66.5% | 66.5% |
| Original proposal's binomial approximation (§2.2) | ~65% | ~65% |

**The empirical result matches the exact theoretical value closely for both fault families**, and
both are consistent with the original proposal's binomial approximation (which assumed an
effectively-infinite population; the exact hypergeometric calculation for this finite 188-trace
population gives 66.5%, confirming the approximation was reasonable at this population size). **The
10% ratio is validated as behaving as designed**: roughly two-thirds of pools get a genuine
opportunity, one-third don't — a real, variable, informative outcome rather than "always available"
or "basically never available."

Raw results: `data/stage_3_7_sampling_statistics.json`.

## "Independent pools" — a precision that must be disclosed, not glossed over

Each pool is an **independent random draw from the same shared population**, not a
mutually-exclusive partition of it. Measuring this directly: of the 124,750 possible pool-pairs
among the 500 drawn pools, **53,469 (42.9%) share at least one trace** between them. This is
expected and statistically unproblematic for the campaign's established paired-pool methodology
(each pool's own outcome is still an independent realization of the sampling process; the SAME set
of ranking functions is compared within each pool, exactly as every prior phase has done) — but it
is a different notion of "independent" than "no two pools ever contain the same trace," and future
reports describing this protocol must say which one they mean rather than let a reader assume
disjointness.

## Generator duplicate rate carried over from Decision 1

15.8% duplicate rate for both B2 and B3 variant batches at `max_fillers=4` — disclosed again here
since it directly affects how many *genuinely distinct* seeded candidates actually enter the
population (16 effective distinct B2 variants and 16 distinct B3 variants out of 19 requested each,
in this run). Not a blocker for this validation, but worth widening the filler/seed space before a
production-scale run that needs a larger distinct-candidate pool.

## Recommendation on the 10% ratio

**Retain `r = 10%` per fault family** as validated, not merely proposed — the empirical behavior at
this ratio, on a realistic population size, matches the theoretical design intent closely for both
B2 and B3. No evidence surfaced here to suggest a different ratio is needed.
