# Research Findings — Approach A/B/C State-Feature Comparison (n=3 pools)

All numbers below are drawn directly from `data/aggregate_results.json`
(`aggregate_results.py`'s output), never hand-copied or rounded from a prior report.

## The actual paired numbers (distinct faults detected per ensemble)

| Pool | A | B | C | B−A | C−A |
|---|---|---|---|---|---|
| pool_0 | 4 | 3 | 4 | **−1** | 0 |
| pool_1 | 3 | 3 | 3 | 0 | 0 |
| pool_2 | 4 | 5 | 5 | **+1** | **+1** |
| mean diff | — | — | — | 0.0 | +0.33 |

## Hypothesis verdicts

- **H1 (new features alone discriminate better than original)** — **NOT SUPPORTED.** Approach B
  has equal or worse (never better) exact-tie counts than A on all 3 pools
  (`FEATURE_DISCRIMINATION_RESULTS.md`).
- **H2 (combined features add complementary information)** — **PRELIMINARY, mixed.** A and C
  select the identical ensemble in 2 of 3 pools; differ in 1 of 3. Where they differ (pool_2),
  C matched B's higher detection count (5 vs A's 4). Too few pools to generalize.
- **H3 (new/combined features improve actual distinct fault detection)** — **PRELIMINARY, not
  confirmed, and NOT uniformly positive.** Approach B actually detected *fewer* faults than A
  on pool_0 (3 vs 4) — a real loss, not just noise — then tied on pool_1 and won on pool_2
  (B−A: −1, 0, +1; mean exactly 0). Approach C, by contrast, was never worse than A in any pool
  (C−A: 0, 0, +1; mean +0.33) — a cleaner, if still n=3, pattern: *combining* new features with
  the original ones did not hurt detection in this data, even though the new features *alone*
  (Approach B) did, once.
- **H4 (reduced score saturation does not necessarily imply improved fault detection)** —
  **CONFIRMED, directly, by this phase's own data.** Approach B has dramatically worse
  discrimination than A on every pool (`FEATURE_DISCRIMINATION_RESULTS.md`'s 90/252, 21/252,
  1/252 tie counts) yet detection, relative to A, went down, stayed flat, and went up across the
  3 pools — discrimination quality and fault-detection outcome did not move together at all.

## Headline, stated plainly

**Approach C (combined features) was never worse than Approach A (original only) on any of the
3 pools, and strictly better on one. Approach B (new features alone) was actually worse than A
on one pool, before being better on another.** The honest reading: *combining* the new features
with the original ones is, on this small sample, a safe-or-better choice; *replacing* the
original five with the two new ones alone is not — it cost a real detected fault on pool_0.
This is a materially different, more specific finding than "new features help," and it is the
one genuinely new claim this phase's real replay data supports.

**This is not evidence that either new feature individually causes better detection.** The one
pool where C/B pulled ahead of A (pool_2, gaining F3) did so by selecting different traces
entirely — the CTD term (identical formula, different trace subset) almost certainly
contributed alongside the state term, and this design cannot isolate the two. n=3 pools is far
too small to generalize any of this beyond "worth testing at larger N" (see
`NEXT_RESEARCH_STAGE.md`).

## What is actually confirmed vs. still open

| Claim | Status |
|---|---|
| Approach B discriminates candidate ensembles worse than A at this pool size | CONFIRMED (direct tie-count measurement, 3/3 pools) |
| Approach A and C select the same ensemble more often than not | CONFIRMED for these 3 pools (2/3) — PRELIMINARY as a general claim |
| Worse discrimination does not imply worse fault detection | CONFIRMED by this phase's own counter-example (H4) |
| New/combined features improve fault detection overall | HYPOTHESIS — directionally suggested, nowhere near confirmed at n=3 |
| Either new feature individually causes a specific fault's detection | UNKNOWN — not isolated from CTD/trace-selection effects in this design |

## Consistency across pools

Only 1 of 3 pools showed A/C selection divergence, and that is also the only pool where the
fault-detection outcome differed meaningfully from A's own baseline. The other 2 pools are
fully consistent with each other (A==C selection, same detected set for A and C; B detected the
same set as A on pool_1, a strictly smaller set on pool_0). **No pool contradicts another** — the
findings are consistent, just thin.
