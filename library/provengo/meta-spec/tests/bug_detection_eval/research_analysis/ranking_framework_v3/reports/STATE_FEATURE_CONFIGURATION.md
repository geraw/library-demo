# State Feature Configuration Readiness (brief §6)

## What the brief asks for already exists

`real_fault_detection_sprint/src/seven_feature_evaluator.js` (built in an earlier phase this
session) already implements exactly brief §6's requirement: configurable feature sets —
`CONFIGURATIONS = {A: original 5, B: +CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS, C: +USER_RELOANS_
AFTER_RETURN_DIFFERENT_BOOK, D: both new features}` — plus `configCoverage(ensembleUnion,
configKey)` to report coverage scoped to any one configuration. Feature extraction
(`evaluateTrace`/`evaluateEnsemble`) is already fully separate from any ranking formula (which
lives in `ensemble-code.js`, untouched), and switching configurations never touches the original
model. Re-run against `fresh_pool.json` in this phase to confirm it still works:

```
A: 5/5 (100%)   B: 5/6 (83.3%)   C: 6/6 (100%)   D: 6/7 (85.7%)
```

No new code was needed for this requirement — it was already complete.

## Preserved: the corrected `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`

Unchanged since Phase 2's DAL re-verification (re-confirmed consistent with `dal.js`'s one-
active-loan-per-user invariant; no further change made or needed).

## A discrepancy correction: `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`'s real occurrence rate

Three consecutive reports this session cited, without re-deriving it, that this feature occurs in
**31.8%** of "the one independent pool" and called it "the standout finding of the whole state-
feature research line" (φ=0.463 against fault detection):
`ranking_audit/reports/STATE_CTD_QUALITY_ASSESSMENT.md` → `next_research_audit`'s
`CURRENT_RESEARCH_STATE.md`/`EXECUTIVE_SUMMARY.md`/`STATE_FEATURE_AUDIT.md` →
`ranking_framework_v2/reports/STATE_FEATURE_VALIDATION.md`.

Tracing the number to its origin (`research_analysis/state_feature_discovery/
RECOMMENDED_FEATURE_SETS.md`) shows it comes from the **original discovery-phase simulator** —
the same simulator Phase A of the very first sprint this session explicitly flagged as having
"incorrectly counted rejected requests as successful state transitions," before the real,
corrected `seven_feature_evaluator.js` was built. The second audit's own report admitted it was
"not re-derived from raw data in this pass (time-boxed — flagged)" — a flag that the next two
reports both missed and re-cited as settled fact.

**Re-measured directly with the current, corrected evaluator in this phase:**

| Pool | Traces | `CROSSED_LOAN_HOLD` occurrence |
|---|---|---|
| `fresh_pool.json` (the genuinely independent pool from the real sprint) | 10 | **0/10 (0%)** |
| `ranking_pilot_3fault/pools/**` (larger natural-trace corpus) | 120 | **8/120 (6.7%)** |

Both numbers are far below 31.8%, and the smallest, most-independent sample (`fresh_pool.json`)
shows **zero** occurrences. This does not retract the feature's *correctness* (Phase 2 confirmed
the fixed implementation matches the DAL) — it retracts the specific *discrimination* number, and
with it, the "standout finding" framing. `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` is, on this
evidence, a genuinely RARE feature in naturally-sampled traces, not a moderately-common one — its
fault-detection association (φ=0.463) was computed against the same inflated-occurrence dataset
and should be treated as UNKNOWN pending re-derivation against real occurrence data, not as
PRELIMINARY-and-promising.

## Readiness conclusion

The mechanism (configurable feature sets, cleanly separated from ranking) is CONFIRMED ready.
The specific numeric claim about one new feature's discrimination value that has been built on
top of it for three reports is **not** — it needs to be redone from the real evaluator before any
further ranking-function or feature-selection claim relies on it.
