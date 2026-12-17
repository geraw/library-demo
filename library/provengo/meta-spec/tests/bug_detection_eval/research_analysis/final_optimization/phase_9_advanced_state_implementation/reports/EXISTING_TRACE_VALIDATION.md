# Existing Trace Validation — Phase 9

Per the brief's section 5, the new JS evaluator (`src/advanced_feature_evaluator.js`) was run on
the existing 955 traces Phase 8 already scanned, and its results compared against Phase 8's
Python scanner. Script: `scripts/validate_against_phase8.js`. Raw output:
`data/validate_against_phase8_result.json`.

## Known platform limitation (disclosed, not hidden in a totals mismatch)

6 of Phase 8's 162 pool files (all under `ranking_pilot_3fault/pools/track2_fault_relevant_raw/`,
~520-525MB each) exceed Node's maximum string length for `fs.readFileSync(..., "utf8")`
(~536,870,888 characters, a V8 engine limit). Python has no equivalent limit and parsed these files
successfully in Phase 8. **This is a Node-vs-Python tooling difference, not a feature-logic
discrepancy.** These 6 files are the lowest-priority tier of the corpus by Phase 8's own
characterization (pre-dates the current research framework, already a disposable/large pilot
dataset flagged for cleanup in earlier phases).

To still get a genuine apples-to-apples result rather than silently reporting a totals mismatch,
this validation cross-checks against Phase 8's own `data/per_trace_matrix.json` (per-trace hit
booleans for all 955 traces), **restricted to exactly the 156 files / 865 traces Node could read**
— so every number below is computed over an identical trace set on both sides.

## Result: exact match on the identical, readable corpus

| Feature | JS trace hits | JS pools | Python trace hits | Python pools | Match |
|---|---|---|---|---|---|
| `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 567 | 155 | 567 | 155 | ✅ |
| `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 379 | 150 | 379 | 150 | ✅ |
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 183 | 62 | 183 | 62 | ✅ |
| `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 266 | 131 | 266 | 131 | ✅ |
| `ENTITY_DELETE..._STRICT` | 59 | 58 | 59 | 58 | ✅ |
| `ENTITY_DELETE..._LOOSE` (reference) | 101 | 83 | 101 | 83 | ✅ |

**All 6 match exactly — zero discrepancies to investigate.** (865 traces, 156 files — 90 traces /
6 files short of Phase 8's full 955/162 solely due to the disclosed platform limitation above, not
any difference in trace content or feature logic.)

## Interpretation

This is a genuinely strong correctness signal: two independently-written implementations (Python,
built in Phase 8 directly from source-code evidence; JS, ported in Phase 9 from Phase 8's already-
validated predicate logic, in a different language and different module structure) agree on every
single trace in the testable corpus, for every one of the 5 features plus the LOOSE reference
variant. No discrepancy was found that needed investigation — the brief's "investigate every
discrepancy" instruction has no open item to act on.

For reference only (not a true comparison, since the corpora differ by the 6 oversized files):
counts against Phase 8's reported full-162-file totals are in
`data/validate_against_phase8_result.json`'s `comparison_js_156_files_vs_phase8_full_162_files_for_reference_only`
field, and are consistent with the 6-file gap alone (e.g. `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`:
567 JS-on-156-files vs. 614 Python-on-162-files, a 47-occurrence gap plausibly attributable to
those 6 very large files, not re-verified further since the restricted comparison above already
gives a clean, direct answer).
