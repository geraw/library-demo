# Overnight Campaign Recovery State — FINAL

## Status: complete, nothing left running
- Branch: `ranking-framework-improvements`. Nothing staged/committed/pushed. All protected files
  verified byte-identical.
- Disk: 24GB free (started 27GB).
- All 12 fresh independent pools built and persisted at `data/pools/pool_{0..11}.json`, with full
  provenance at `data/pool_provenance.json`.
- **Main ranking-function comparison (Part 5 + 9): COMPLETE.** All 12 pools, all 8 functions, 96
  (pool, function) records, 35 distinct (pool, ensemble) real replays. Actively monitored to
  completion this session (see `reports/INTEGRITY_AND_REGRESSION_REPORT.md` for the disclosed
  process-management issue and its resolution).
- **Phase-9-feature re-test (Part 6): COMPLETE.** All 12 pools, config A vs. config C.
- **CTD-only replay (Part 8): COMPLETE.** All 12 pools.
- **Weight/CTD selection-sensitivity sweep (Part 7/8): COMPLETE** (was already complete before this
  extension round).
- **Zero background processes alive, zero Monitors armed** at end of session (verified via `ps aux`
  and explicit `TaskStop` calls).

## What's genuinely NOT done (disclosed, not hidden)
- No formal pre-registered confirmatory experiment — everything in this campaign is exploratory
  (Part 11's standing rule: these 12 pools are now "development" pools, not independent validation
  pools, for any future confirmatory comparison).
- The Phase-9 config-B (individual feature) sub-configs were not tested, only A and C.
- No new state-feature candidates from the Phase 7 18-feature catalog were implemented.

## Deliverables status (Part 13's 17 required files)
All 17 present under `reports/` (or `data/experiment_configuration_registry.json` for #13). All
are now FINAL, complete-sample versions (not partial), with two documented self-corrections kept
visible rather than silently fixed:
1. `RANKING_FUNCTION_COMPARISON.md` explicitly retracts an earlier partial-data overclaim ("hy3
   never catches a rare fault") once the complete 12-pool data showed it was wrong.
2. `STATE_FEATURE_DISCOVERY.md` explicitly notes an earlier "zero losses" claim (at 8 pools) was
   an artifact of sample size once pool_9 produced a real loss at 9 pools.

See `OVERNIGHT_EXECUTION_SUMMARY.md` and `HEBREW_ADVISOR_REPORT.md` for the final synthesis, and
`NEXT_RESEARCH_STEPS.md` for what should happen next.
