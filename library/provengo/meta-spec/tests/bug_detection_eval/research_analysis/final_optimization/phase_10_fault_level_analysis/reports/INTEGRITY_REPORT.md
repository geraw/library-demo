# Integrity Report — Phase 10

## Branch and protected files

- Branch throughout: `ranking-framework-improvements` (verified via `git branch --show-current`
  at both the start of the original run and during this recovery).
- `git diff --stat` against `ensemble-code.js`, `fault_oracles.py`, and `sut_launcher.py`: empty —
  zero changes to any protected file.
- `git status --short`, excluding untracked (`??`) entries: empty — nothing staged, nothing
  modified in a tracked file.
- No commit, stage, or push occurred.
- No new trace generation, no new SUT replay, no changes to the 2 retained state-feature
  definitions, the ranking formula, CTD, or weights. This phase read Phase 9's existing raw
  results and the existing, unmodified `trace_validity_filter.py` detector; it did not invoke any
  replay or SUT process.

## Crash and recovery

The original Phase 10 execution crashed with an API connectivity error (`ENOTFOUND`) after
writing 7 of the 9 required reports (`FAULT_DETECTION_MATRIX.md`, `CONFIGURATION_DIFFERENCES.md`,
`PER_FAULT_COMPARISON.md`, `FEATURE_LEVEL_IMPACT.md`, `RANKING_SELECTION_ANALYSIS.md`,
`NEXT_RESEARCH_DIRECTION.md`, `FAULT_BLIND_SPOTS.md`) and the supporting `data/` and `scripts/`
files, but before writing `HEBREW_ADVISOR_REPORT.md` or this report. Its last self-reported status
("Now the research direction, Hebrew report, and integrity report") was treated as unreliable per
standing instruction and not relied on — recovery instead inspected file timestamps, directory
contents, and raw JSON/CSV data directly.

No live or orphaned process was found associated with this phase (expected, since it is
read-only/analysis-only and should never have spawned a long-running process).

## Errors found and corrected during recovery (disclosed, not hidden)

Recovery did not treat "file exists" as "file is correct." Every existing report's key numeric
and completeness claims were spot-checked against Phase 9's raw `comparison_result.json`
(88 rows, 9 primary faults, `missing_count: 0`) and the Phase 10 scan's own
`data/full_validity_scan_all_11_pools.json`. Four real errors were found and fixed in place:

1. **`FAULT_DETECTION_MATRIX.md`**: `F4`'s `NOT_DETECTED` count was transcribed as 48; the correct
   value, independently recomputed from the raw rows, is 52 (32 `DETECTED` + 52 `NOT_DETECTED` +
   4 `NOT_APPLICABLE` = 88). The row's own `DETECTED`/applicable-total/detection-rate figures were
   unaffected (applicable total was already correctly 84; only the `NOT_DETECTED` column cell
   itself was a typo). Fixed.

2. **`PER_FAULT_COMPARISON.md`**: the report claimed "zero differences, anywhere" at the full
   six-status (`status_by_fault` dict) level, explicitly describing this as a "dict equality
   check." Independent recomputation found this specific claim false: 15 of 77 non-baseline
   (pool, config) pairs, across 4 pools, show a differing *secondary* status for 1-2 faults each
   (19 fault-cells total) — transitions among `NOT_APPLICABLE`/`NOT_DETECTED`/`REPLAY_ERROR`, never
   involving a `DETECTED` status on either side. The narrower, correct claim — that the `DETECTED`
   fault-identity *set* is identical in all 88 cells (and all 231 cross-config pairs) — was
   independently re-verified and holds exactly. The report was corrected to state the accurate,
   narrower claim and to disclose the 15 cells' actual differences, including a previously
   undisclosed finding that 2 of the swaps introduce new `REPLAY_ERROR` instances tied to the
   generation-defect-flagged traces documented in `FAULT_BLIND_SPOTS.md`. This is a real, if
   secondary, finding this phase can now report with more precision than the original draft.

3. **`FEATURE_LEVEL_IMPACT.md`**: amended with a short correction section reflecting the above —
   4 of the 5 new features are implicated in a secondary-status change in at least one pool; 2 of
   them specifically introduce new `REPLAY_ERROR` cells. The "detection-neutral" conclusion is
   unchanged and remains independently re-verified as literally true; "purely neutral" was
   overclaimed and is now described more precisely as "detection-neutral, mildly
   replay-reliability-negative in a few specific pools."

4. **`FAULT_BLIND_SPOTS.md`**: the claim "confirmed `BOOK`-type violation appears in 6 of 11
   pools" (in a sentence that was also grammatically garbled — "7 of the 10 primary faults'
   confirmed BOOK-type violation appears in 6 of 11 pools") was independently recounted directly
   from `data/full_validity_scan_all_11_pools.json`: the correct count is **7 of 11 pools**
   (`v4_pool_1`, `v4_pool_2`, `v5_pool_1`, `v5_pool_2`, `v5_pool_3`, `v5_pool_4`, `v5_pool_7`).
   The "at least 3 of 10 traces flagged" and "30-70%" prevalence-range claims were also
   independently re-verified against the same file and are accurate (min `flagged`/`of` = 3/10,
   max = 7/10). Fixed; the garbled sentence was also rewritten for clarity.

5. **`NEXT_RESEARCH_DIRECTION.md`**: its "smallest next experiment" section proposed re-running
   the 11-pool validity scan, under the stale assumption that only 5 pools had been checked. By
   the time `FAULT_BLIND_SPOTS.md` was written (one file later in the same crashed run), that
   11-pool scan had actually already been completed — the two files simply fell out of sync when
   the process crashed before reconciling them. Corrected to reflect that the scan is done and to
   propose the actual next experiment (a single-trace replay test of explanation B).

No other report's numeric claims were found to be in error during this recovery's spot-checks
(`CONFIGURATION_DIFFERENCES.md`'s specific quoted trace-swap examples for `v5_pool_2`, `v4_pool_2`,
and `v5_pool_6`, and its full 11-pool distinct-index-set table, were independently re-verified
against raw `indices` fields and match exactly).

## Why this matters

None of the 5 corrections above changes this phase's central scientific conclusion — the
DETECTED-fault-set is genuinely identical across all 8 configurations on all 11 development pools,
confirmed twice independently (once by the crashed run, once by this recovery, from the same raw
data) — but the first correction set (items 2-3) narrows an overclaimed "literally everything is
identical" statement to the true, slightly less strong, but still fully supported statement, and
surfaces one real new finding (REPLAY_ERROR introduction in specific swaps) that the original
draft's overclaim had actually obscured. This is exactly the kind of error this campaign's
recovery protocol (verify raw data, don't trust self-reported completion) is meant to catch, and
it caught a real one here, not just a hypothetical one.

## Disk and process state

- Free disk at end of recovery: 28GB (no replay or generation work was run, so no change from the
  original crash point).
- No duplicate writer: this recovery was launched as the sole active agent on this directory,
  per the resume instruction's "use one writer only" requirement; no other agent or process
  touched this directory concurrently.
