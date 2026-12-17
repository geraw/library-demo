# Existing Feature Overlap — Phase 8

Whether each candidate is already implicitly represented by the two currently-retained State
Features (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`), computed from
the real per-trace boolean matrix over all 955 traces (`data/per_trace_matrix.json`), not asserted
from the candidates' names or descriptions.

## Candidate vs. the 2 retained features (trace-level co-occurrence)

| Candidate | candidate=true | also co-occurs with ≥1 retained feature | candidate=true but **both** retained features false |
|---|---|---|---|
| `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` | 614 | 562 | **52 (8.5%)** |
| `ENTITY_DELETE_...REMOVED` (STRICT) | 61 | 56 | **5 (8.2%)** |
| `ENTITY_DELETE_...REMOVED` (LOOSE) | 108 | 84 | **24 (22.2%)** |
| `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` | 412 | 406 | **6 (1.5%)** |
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` | 212 | 181 | **31 (14.6%)** |
| `HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED` | 293 | 276 | **17 (5.8%)** |
| `LOAN_SURVIVES_OWN_HOLD_CANCELLATION_SAME_PAIR` | 439 | 380 | **59 (13.4%)** |
| `HOLD_SURVIVES_OWN_LOAN_RETURN_SAME_PAIR` | 417 | 363 | **54 (12.9%)** |
| `USER_RELOANS_SAME_BOOK_AFTER_RETURN` | 339 | 298 | **41 (12.1%)** |

**Interpretation**: every candidate has a real, non-trivial fraction of traces (1.5%–22%) where it
fires while **neither** retained feature fires. This means none of the 7 candidates is a strict
logical subset of the 2-feature retained configuration at the trace level — they each carry some
information the current configuration does not capture. This is necessary but **not sufficient**
evidence of fault-detection value: it only shows the candidates are not redundant *markers*; whether
that extra marked information corresponds to extra *detected faults* is exactly the real-replay
question Phase 7 and this phase both explicitly leave to the next (implementation) phase.

`USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS` has the lowest independence (98.5% of its hits
already co-occur with a retained feature, usually `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` since both
require ≥2 simultaneous holds, just fanned out differently) — consistent with Phase 7's own
"could turn out to behave like `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`" caveat, though the 1.5% that
*doesn't* overlap is itself a real, if small, distinguishing signal, not zero.

## Sibling-pair overlap (near-duplicate check)

| Pair | both | A only | B only | neither |
|---|---|---|---|---|
| `HOLD_CREATED_WHILE_BOOK_ON_LOAN` vs. `..._AVAILABLE_THEN_LATER_LOANED` | 110 | 102 | 183 | 560 |
| `LOAN_SURVIVES_..._HOLD_CANCELLATION` vs. `HOLD_SURVIVES_..._LOAN_RETURN` | 186 | 253 | 231 | 285 |

Both sibling pairs are **far from perfectly correlated** — most traces that hit one do not hit the
other. This empirically supports Phase 7's framing that the two orderings/directions are genuinely
distinct scenarios at the trace level, not a single feature counted twice. (Whether a real SUT's
*code paths* treat them identically is still untested — this only concerns scenario occurrence.)

## Overlap among the 2 new previously-developed-but-unadopted features

Not re-measured here (out of this phase's candidate set — Phase 6 already settled their value at
zero incremental real fault detection); `USER_RELOANS_SAME_BOOK_AFTER_RETURN`'s relationship to the
corrected `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` is by construction mutually exclusive (same
book vs. different book cannot both be true for the same loan event), so no co-occurrence overlap
is possible or meaningful between them — they are already-known logical complements, not an open
overlap question.
