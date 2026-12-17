# Per-Fault Comparison: Each New Configuration vs. Baseline `A` — Phase 10

Independently recomputed from raw `comparison_result.json` by `scripts/build_matrix.py`
(`identical_detected_set_everywhere_vs_A` + `offsets_vs_A` fields in
`data/fault_level_analysis_result.json`), not taken on Phase 9's word.

## Result: zero DETECTED-set differences anywhere — but secondary-status labels do differ in some swapped cells (correction made during Phase 10 recovery)

For every one of the 11 pools and every one of the 7 non-baseline configurations
(`B_×5`, `C`, `D` — 77 (pool, config) pairs checked against that pool's `A`):

- **Faults detected by both `A` and the new configuration**: identical to `A`'s detected set in
  every single case.
- **Faults detected only by the baseline**: **none, anywhere.**
- **Faults detected only by the new configuration**: **none, anywhere.**
- **The set of DETECTED faults is identical in all 88 cells** (independently re-verified against
  raw `comparison_result.json` during this phase's recovery: comparing `detected_primary` sets
  directly gives 0 mismatches across all 77 non-baseline pairs). This is the core answer to
  Section 3's central question: **no real fault gain was ever offset by a real fault loss.**
- **Correction**: an earlier draft of this report claimed the stronger result that the full
  six-status `status_by_fault` dict (not just the DETECTED set) was identical in every cell. That
  claim was checked again during recovery and is **not accurate** — 15 of the 77 non-baseline
  pairs (across 4 pools: `v5_pool_1`, `v5_pool_3`, `v5_pool_5`, `v5_pool_7`) show a differing
  *secondary* status for 1-2 faults each (19 individual fault-cells total), even though none of
  these differences ever involves a `DETECTED` status on either side. All are transitions among
  the non-detected statuses:
  - `NOT_APPLICABLE` → `NOT_DETECTED` (`v5_pool_1`'s `F4`, `v5_pool_5`'s `F3`): the swapped-in trace
    makes the fault's precondition applicable where `A`'s ensemble didn't, but it still isn't
    triggered.
  - `NOT_DETECTED`/`NOT_APPLICABLE` → `REPLAY_ERROR` (`v5_pool_3`'s `F2`+`B2`, `v5_pool_7`'s `F3`):
    **the swapped-in trace is one of the generation-defect-flagged traces documented in
    `FAULT_BLIND_SPOTS.md`**, so replaying it raises a new `REPLAY_ERROR` where `A`'s ensemble had
    none for that fault. This is a genuinely new, disclosure-worthy finding: in `v5_pool_3`,
    `B_USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`, `B_HOLD_CREATED_WHILE_BOOK_AVAILABLE_
    THEN_LATER_LOANED`, `C`, and `D` all introduce 2 new `REPLAY_ERROR` instances (`F2`, `B2`)
    versus `A`'s 0; in `v5_pool_7`, `B_HOLD_CREATED_WHILE_BOOK_ON_LOAN`,
    `B_ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT`, and `C`
    each introduce 1 new `REPLAY_ERROR` (`F3`). None of these ever flips a fault to or from
    `DETECTED`, so the detection-count and detection-identity null result stands exactly as
    reported — but it means a few of these new features' selection changes measurably *increase*
    replay-error exposure on specific pools with zero offsetting detection benefit, which is a
    small net negative, not a strictly neutral one. See `FEATURE_LEVEL_IMPACT.md` and
    `FAULT_BLIND_SPOTS.md` for how this connects to the broader trace-generation-defect finding.
- **Did a new feature change fault identity without changing the total?** No — the `DETECTED`
  fault identity never changed (this scenario, which Phase 9's brief and this phase's Section 3
  explicitly worried about — "improvements in some faults offset by losses in others" — was
  checked for directly and did not occur even once at the detection level). What *did* change in
  15 cells is a non-detection status label, as detailed above — a real but narrower finding than
  the original draft claimed.

## Cross-configuration check (not just vs. `A`)

Section 3 of the brief asks only about comparisons against the baseline, but this phase also
checked every pair of *non-baseline* configurations against each other as a stronger test: if
`B_X` and `B_Y` ever detected different fault sets on the same pool, that would still be
consistent with each individually tying `A`. Re-verified during recovery directly against raw
`comparison_result.json`: **zero DETECTED-set differences** among all `C(7,2)=21` config pairs
across all 11 pools (231 comparisons, 0 `detected_primary`-set differences) — the same 15 cells
flagged above as secondary-status (not detection) differences do propagate into some non-baseline
pairs too (e.g. two configs that both introduce a `REPLAY_ERROR` on the same fault via different
swapped traces can still disagree on a *third* fault's secondary status), but none of them is a
`DETECTED`-set difference. The corrected, precise claim is: 0/231 pairs differ in which faults were
actually detected; a minority do differ in secondary status labeling, consistent with the
`A`-vs-non-`A` correction above.

## Interpretation

This is the strongest possible negative result at the fault-detection level: not a coincidental
tie in the *count* (which could hide a 1-for-1 swap), but literal identity of the detected-fault
set in all 88 cells. Section 4 below explains this is not because ensembles stayed the same —
several configurations selected measurably different ensembles (see
`CONFIGURATION_DIFFERENCES.md`) — but because, on this specific trace population, the swapped
traces happened to carry equivalent fault-detection payloads.
