# Phase 8 — Reachability Results (summary)

Read-only scan of **existing** Trace pools already on disk, for the 7 candidates Phase 7
prioritized (9 predicates counting the two named sibling pairs separately). No new traces were
generated, no source file was modified, no SUT replay was run. Script:
`scripts/reachability_scan.py`; raw output: `data/scan_full.json`, `data/per_trace_matrix.json`.

## Search coverage

**162 raw trace-pool files, 955 individual traces**, spanning 11 distinct generation campaigns
across this research project's history (Phase 4 and Phase 6 final-validation pools, the
`ranking_framework_v2`–`v5` stability/size corpora, the original `real_fault_detection_sprint`
data, the `candidate_generation_design` smoke pools, and the `ranking_pilot`/`ranking_pilot_3fault`
pilot pools). 97 other `.json` files under the same directories were correctly skipped as
non-trace artifacts (selection lists, per-pool feature extractions, evaluation summaries) — verified
by inspection, not assumed. 0 files failed to parse. Full file list and per-file trace counts are in
`data/scan_full.json`.

**Explicitly excluded, with reasons** (coverage limitation, disclosed per the brief's own
requirement):
- `ranking_pilot_3fault/raw_ensembles/` (18GB) — a strict superset of the already-scanned
  `ranking_pilot_3fault/pools/` from the same generation run; scanning it would not change any
  reachability conclusion and was skipped to bound runtime.
- `tests/phase15_evaluation/`, `tests/phase22_final_experiment/`, `tests/ranking_eval_harder_pilot/`,
  `tests/ranking_eval_post_fuzzing/`, `tests/phase14b_features/`, `tests/ranking_eval_ensemble3/`,
  `tests/mutation_pilot/` — these are **siblings of**, not contents of,
  `bug_detection_eval/` (confirmed by path: they sit directly under `tests/`, one level up).
  No report in Phases 1–7 of this campaign has ever referenced them; their generation
  configuration, CTD setup, or even target SUT is not established for this campaign. Mixing them
  in without that provenance check would risk a false reachability conclusion grounded in a
  different experiment's sampler weights. Excluded, not silently ignored.

## Headline result

| Candidate | Trace hits | Distinct pools | Classification |
|---|---|---|---|
| `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 614 / 955 | 161 / 162 | **OBSERVED** — abundant |
| `ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED` (strict 3-step) | 61 / 955 | 59 / 162 | **OBSERVED** |
| same, loose variant (two blockers cleared, next attempt succeeds, no forced intervening re-rejection) | 108 / 955 | 86 / 162 | **OBSERVED** |
| `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 412 / 955 | 156 / 162 | **OBSERVED** — abundant |
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` (different-user sub-case) | 212 / 955 | 68 / 162 | **OBSERVED** |
| `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` (sibling, mirror ordering) | 293 / 955 | 137 / 162 | **OBSERVED** |
| `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` | **0 / 955** | 0 / 162 | **REQUIRES_TARGETED_GENERATION** (see below — not `POSSIBLY_UNREACHABLE`) |
| `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` | 439 / 955 | 161 / 162 | **OBSERVED** — abundant |
| `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR` (sibling) | 417 / 955 | 159 / 162 | **OBSERVED** — abundant |
| `USER_RELOANS_SAME_BOOK_AFTER_RETURN` | 339 / 955 | 155 / 162 | **OBSERVED** — abundant |

8 of the 9 predicates are already richly reachable in existing data — most in the majority of
pools. The one exception, `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN`, is genuinely absent across
every one of the 955 traces scanned.

## Why `SYSTEM_FULLY_SATURATED_ALL_BOOKS_ON_LOAN` is classified `REQUIRES_TARGETED_GENERATION`, not `POSSIBLY_UNREACHABLE`

The brief explicitly forbids concluding unreachability from absence alone. Here there is a named,
documented, non-speculative mechanism for the absence: `lib_stories.js:292-297`'s own comment
states the sampler is "eager to delete" — a deletion is offered as soon as any entity becomes
eligible, and the comment names this as a known weighting issue the model's authors already
identified ("Lowering the weight of the deletion events in the sampler is the remedy; the model
itself does not need to change"). Nothing in the DAL (R1/R2) forbids 4 simultaneous loans; the
absence across 955 traces from 11 independent campaigns is best explained by sampler weighting,
not logical unreachability. `POSSIBLY_UNREACHABLE` would overstate uncertainty where a concrete,
already-identified cause exists; `REQUIRES_TARGETED_GENERATION` is the accurate classification —
a pool generated with deletion-event weight turned down would directly test this, which this
read-only phase does not do.

See `CANDIDATE_BY_CANDIDATE_ANALYSIS.md` for full per-candidate detail, `TRACE_EVIDENCE.md` for
concrete trace/pool IDs, and `EXISTING_FEATURE_OVERLAP.md` for the overlap-with-retained-features
analysis.
