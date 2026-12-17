# Ensemble Size Sensitivity (Separate From Primary Size-5 Comparison — Not Combined)

Scope per frozen config: winner/runner-up/production, predefined subset = fresh pools 0–4, size 3. Size 10 is **declared degenerate and not run**: each pool contains exactly 10 traces, so a size-10 "ensemble" is the entire pool (C(10,10)=1) — every ranking function necessarily selects the identical ensemble, which would be a true but vacuous result. This is the brief's own explicitly permitted fallback ("if the pool generation strategy degenerates at size 10, do not force the experiment; report the limitation").

## Size-3 results (5 pools, real SUT replay, 12 unique replays + 3 reused via dedup, 541.4s)

| Pool | Winner | Runner-up | Production |
|---|---|---|---|
| p4_pool_0 | 5 | 5 | 3 |
| p4_pool_1 | 3 | 3 | 2 |
| p4_pool_2 | 5 | 5 | 5 |
| p4_pool_3 | 4 | 2 | 2 |
| p4_pool_4 | 4 | 2 | 2 |
| **mean** | **4.2** | **3.4** | **2.8** |

Winner never loses to either reference at size 3 either (0 losses to runner-up, 0 losses to production, across these 5 pools). The direction matches the size-5 primary result exactly (winner ≥ runner-up ≥ production in aggregate), which is a useful consistency check between the two ensemble sizes, but **this is a 5-pool subset, not an independent n=5 sample** — it is the same 5 pools used in the CTD-sensitivity track, and overlaps with pools 0–4 of the primary size-5 comparison. Do not add this n to the primary statistics; it corroborates the direction, it does not increase statistical power.

## Conclusion

The winner's qualitative advantage over production is not an artifact specific to size 5 — it reproduces at size 3 on the same pools. Size 10 could not be meaningfully tested with the current 10-trace pool-generation strategy; a future size-10 study would need pools with materially more than 10 candidates (e.g. 20–30) to leave real selection freedom. This is flagged as a concrete, actionable gap for the next research stage, not something this phase attempted to force.
