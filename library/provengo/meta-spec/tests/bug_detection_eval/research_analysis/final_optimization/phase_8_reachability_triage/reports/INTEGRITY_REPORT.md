# Integrity Report — Phase 8

## Scope compliance
- **Read-only, as required**: no new Trace generation, no SUT replay, no source-code
  modification. The only files written are this phase's own 7 markdown reports, one Python
  analysis script (`scripts/reachability_scan.py`), and small JSON result/matrix files
  (`data/scan_full.json`, `data/scan_p6_only.json`, `data/per_trace_matrix.json`) — all brand new
  files under `phase_8_reachability_triage/`, nothing pre-existing touched.
- **Protected files**: verified untouched via `git diff --stat` against
  `library/provengo/spec/` (model + DAL), `library/provengo/meta-spec/ensemble-code.js`,
  `real_fault_detection_sprint/src/seven_feature_evaluator.js`, and `library/ess-experiment/` —
  all empty diffs.
- **Branch**: confirmed `ranking-framework-improvements` throughout (checked at start and again at
  completion).
- **Staging/commits**: `git diff --cached --stat` empty — nothing staged, nothing committed,
  nothing pushed.
- **Historical results**: no file under any prior phase's `reports/` or `data/` directory was
  modified or deleted; only read.

## Disk space
28GB free at both start and end of this phase (no new large trace data was generated — this
phase's own output is under 1MB total). Never approached the 5GB floor.

## Search-coverage honesty
This phase scanned 162 of the trace-pool files that exist under `bug_detection_eval/` (955
traces), and explicitly documented what was excluded and why (`REACHABILITY_RESULTS.md`): one
18GB directory judged redundant (a superset of already-scanned data from the same generation run),
and several sibling directories one level up from `bug_detection_eval/` whose provenance for this
campaign was never established in any of Phases 1-7's reports. This is disclosed as a coverage
limitation, not presented as literally exhaustive.

## Correctness check performed
One STRICT-variant hit (`pool_8.json` trace 6, user 2) was hand-traced against the raw REST event
log end-to-end and matches the script's recorded result exactly (full trace in
`TRACE_EVIDENCE.md`). This is a spot-check, not a full test suite — flagged honestly as such; a
proper unit-test suite against synthetic fixtures (mirroring `tests/test_seven_features.js`'s own
approach for the existing 2 features) is recommended as part of the Phase 9 implementation work,
not built here since this phase does not implement production code.

## Known approximation disclosed
The `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` STRICT/LOOSE split
is this phase's own operationalization of an inherently ambiguous catalog description (Phase 7
itself flagged the "one marker or three sub-markers" question as undecided) — not a hidden
simplification. Both variants are reported with their counts kept clearly separate throughout all
7 deliverables, and `IMPLEMENTATION_PRIORITY.md` recommends which one to carry forward and why.

## No overclaiming
- `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN`'s absence is reported as absence with an evidenced
  explanation, not asserted as unreachability.
- No candidate's reachability is treated as evidence of fault-detection value. Every report in
  this phase that mentions "value" or "fault exposure" explicitly attributes that framing to Phase
  7's hypotheses, not to this phase's own (read-only) findings.
- The overlap analysis explicitly separates "not a redundant marker" (demonstrated here, at the
  trace level) from "adds real fault-detection value" (not demonstrated here, and not claimed).

## Summary
All Phase 8 integrity requirements satisfied. No protected file touched, no new Trace generated, no
replay run, nothing staged or committed, disk never at risk, search coverage honestly bounded and
disclosed.
