# Feature Frequency Analysis — Phase 9

Computed over the full, already-validated 955-trace Phase 8 corpus (`scripts/quality_analysis.js`,
reusing `phase_8_reachability_triage/data/per_trace_matrix.json` directly, since
`EXISTING_TRACE_VALIDATION.md` already confirmed the JS evaluator reproduces that matrix exactly
on every trace both tools could read). Raw output: `data/quality_analysis_result.json`.

## Trace-level occurrence frequency

| Feature | Trace hits / 955 | Population fraction |
|---|---|---|
| `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 614 | 64.3% |
| `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 412 | 43.1% |
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 212 | 22.2% |
| `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 293 | 30.7% |
| `ENTITY_DELETE_..._STRICT` | 61 | 6.4% |
| *(reference)* `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` (retained) | 439 | 46.0% |
| *(reference)* `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` (retained) | 418 | 43.8% |

All 5 new candidates occur at frequencies in the same general range as the 2 retained features —
none is a rare edge case at the trace level (consistent with Phase 8's reachability finding that
all 5 are "abundant" or "observed" with substantial counts).

## Explicitly not conflating frequency with value

Per the brief's section 6 instruction, this frequency data describes how often each predicate is
**observable in a trace**, which is a precondition for a feature to matter but not evidence that it
does. `ENTITY_DELETE_..._STRICT` is the rarest of the 5 (6.4%) by construction — it is a 3-step
sequence, so lower frequency than a single-event predicate is expected and not itself a quality
concern (the earlier Phase 7/8 finding that rarity ≠ unimportance applies here directly: this is
precisely the kind of boundary-condition feature that is rare by its own logical structure, not
because it is marginal).
