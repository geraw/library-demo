# Independent Pool Generation

## Timing benchmark (performed first, per brief section 6, before any outcome was observed)

| Pool | Generation duration |
|---|---|
| pool_0 | 17s |
| pool_1 | 19s |
| pool_2 | 23s |
| pool_3 | 25s |
| pool_4 | 21s |
| pool_5 | 23s |
| pool_6 | 26s |
| pool_7 | 21s |

Mean ≈ 22s/pool — far cheaper than Phase 4's logged 342s/pool for the same command on the same
model revision (machine/system-load variance between sessions, not a methodology change; the
command, flags, and model revision are byte-identical). This is why pool count was revised from
an initial plan of 5 up to 8 — **decided immediately after this benchmark, before any pool was
selected or replayed**, i.e. before any fault-detection outcome existed to be influenced by.

Real SUT replay remains the actual bottleneck (~83-150s per approach-evaluation, confirmed
empirically this phase — see per-pool `elapsed_s` fields in `data/pools_v5/*_eval_*.json`), not
pool generation. With 8 pools × 3 approaches for the primary function, plus 3 pools × 3 approaches
for the exploratory secondary-function subset, total replay cost is 33 approach-evaluations ×
~90-150s ≈ 50-80 minutes — the real constraint that kept this phase at 8 pools rather than the
suggested 10-15.

## Independence verification

All 80 traces across the 8 fresh pools were hashed (SHA-256 over the canonicalized JSON, first 16
hex chars) immediately after generation, before any extraction, selection, or replay step touched
them:

| Pool | Trace hashes (truncated, first 3 of 10 shown) |
|---|---|
| pool_0 | 8b1fb1c0acc91041, 875a25ebad13f5fc, d8dccda212aef674 |
| pool_1 | 8df89264f0396287, e2741fae5b29430f, a583dee1a8006b85 |
| pool_2 | af7110284b3ba011, fdd681a683242aa0, 6dfe6375023020dd |
| pool_3 | 00212d4761c8f08c, c468ab1a88bf5627, df510442beb033cf |
| pool_4 | 249577c08e70b10f, 8b8c90b8987347ef, 4d72f1344be905ad |
| pool_5 | d410113de37d229e, 6e1c1e9736d13781, dded3b4f22a39da4 |
| pool_6 | 59cc6f03afbbac24, 7cc714263801115f, ed024929cc0f9096 |
| pool_7 | 22116ce16d7b9f96, dc22900b425667df, 6e9c7373d69c703b |

**All 80 hashes across all 8 pools are mutually distinct — zero duplicates, zero overlap with the
development pool** (`real_fault_detection_sprint/data/fresh_pool.json`, used only for formula
validation in `FROZEN_EXPERIMENTAL_PROTOCOL.md`, never as one of these 8 evaluation pools).
Verified programmatically (`python -I`, SHA-256 over `json.dumps(trace, sort_keys=True)`), not
spot-checked.

No trace was filtered, discarded, or regenerated based on activating any feature or detecting any
fault — each pool was generated once with `--overwrite`, before any extraction/selection/replay
step ran against it.

## Disk footprint, disclosed

Each raw pool file is large (~342-368 MB; `provengo`'s own trace serialization overhead, the same
known issue flagged in every prior phase, not something this phase's tooling adds) — 8 pools add
≈2.9GB. Disk was at 94% used / ~30GB free before this phase's generation step and remained at 94%
/ ~30GB free after (the 2.9GB fits within the day's existing margin; see
`INTEGRITY_AND_REGRESSION_REPORT.md` for the precise before/after figures and a cleanup
recommendation).
