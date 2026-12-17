# State Feature Observability Validation (Section 3)

## Scope clarification, verified from source first

Only the 5 ORIGINAL features have a native-marker ground truth to validate reconstruction against
(`ensemble-code.js`'s `STATE_FEATURES` is exactly these 5; `pilotStateFeaturesHitByTrace` is the
only marker-based detector in `ensemble-code.js`). The 2 additional and 5 advanced features were
**never** marker-based — `seven_feature_evaluator.js` and `advanced_feature_evaluator.js` are
themselves pure REST-event reconstructions from the moment they were written (confirmed by reading
both files directly). For these 7, there is no separate "ground truth" to compare against; their
correctness evidence is their own unit tests (Phase 9: 30/30 passing) and Phase 8's independent
cross-validation of the 5 advanced features (hand-traced spot-check against raw event logs,
documented in `phase_8_reachability_triage/TRACE_EVIDENCE.md`). This campaign did not find or build
a second, independent implementation of these 7 to cross-check against — a real limitation, noted
below, not glossed over.

## Original 5: full confusion matrix (extends Stage 3.7's agreement-rate-only report)

Reused Stage 3.7's validated `reconstruct_original5_from_rest.py` and `extract_marker_ground_truth.js`
verbatim (imported, not reimplemented); ran `scripts/validate_observability_full_matrix.py` across
the identical 110-trace, 4-campaign corpus Stage 3.7 used.

| Feature | TP | FP | TN | FN | n | Precision | Recall |
|---|---|---|---|---|---|---|---|
| `LOAN_BLOCKED` | 80 | 0 | 30 | 0 | 110 | 1.000 | 1.000 |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 79 | 0 | 31 | 0 | 110 | 1.000 | 1.000 |
| `LOAN_AND_HOLD_SAME_PAIR` | 74 | 0 | 36 | 0 | 110 | 1.000 | 1.000 |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 35 | 0 | 75 | 0 | 110 | 1.000 | 1.000 |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 50 | 2 | 58 | 0 | 110 | 0.962 | 1.000 |

**Zero FN anywhere** — the reconstruction never *misses* a feature the marker caught. The 2 FP
cases for `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` are exactly the 2 trace-truncation-at-80-events
cases Stage 3.7 already explained: the REST-triggering event fires, the trailing marker event
never gets recorded because the trace is cut off first. **These are not reconstruction errors** —
recall is 100% and the "false positive" is relative to an incomplete ground truth, not a wrong
reconstruction. No "unknown" category was needed: Stage 3.7 already established there is no
genuinely unobservable case for these 5 features from REST data alone, so this campaign's section-3
requirement ("never silently assign false when unavailable") is satisfied by construction — every
cell above is a real TRUE/FALSE determination.

Event-ordering and success-vs-rejection handling: both are inherent to `reconstruct_original5_from_rest.py`'s
design (it replays events through a success-gated in-memory model, identical mechanism to
`seven_feature_evaluator.js`/`advanced_feature_evaluator.js`) — not separately re-tested here, since
Stage 3.7 already found and fixed the 3 real bugs in exactly these dimensions (exact-pair duplicates,
unguarded DELETE, LOAN_BLOCKED's reactive-not-attempt-based trigger).

## Frequency-count agreement (not just binary presence)

Not separately computed in this campaign — Stage 3.7's validation reported binary agreement only,
and this campaign did not re-run a frequency-count-specific comparison. **Flagged as a real,
disclosed gap**: `PILOT_PROFILE_A`-weighted ranking functions use `pilotLogFreq(count, size)`, a
function of the *count*, not just presence — a reconstruction that gets presence right but
undercounts repeat occurrences within one trace would still pass the table above while silently
biasing any ranking formula that depends on exact counts. Given `pilotLogFreq`'s logarithmic
damping, this is unlikely to matter much in practice (presence vs. count=2 already compresses most
of the signal), but it was not verified and should not be assumed.

## The 7 non-marker features: no observability gap by construction, but no independent cross-check either

Since they were never marker-detected, there is no "missing marker" problem for them analogous to
the original 5's generator-trace issue — `seven_feature_evaluator.js`/`advanced_feature_evaluator.js`
compute directly from REST events for BOTH natural and generated (B2/B3) traces identically. The
real limitation is methodological, not an observability gap: their correctness rests on unit tests
and one independent cross-check (Phase 8, advanced features only), not a second from-scratch
implementation compared against real ground truth the way the original 5 now have. This is noted
in `FINAL_STATE_SELECTION_DECISION.md` as a residual limitation for any UNRESOLVED classification
tied to these features.

## Consequence for Section 6's exhaustive subset analysis

All 12 features can be scored on BOTH natural and generator-produced (B2/B3-seeded) traces without
any feature reading a forced/fabricated default — the original 5 use Stage 3.7's validated
REST-reconstruction (not the marker detector) for this purpose in every script this campaign wrote,
exactly as Stage 3.7 recommended wiring it. **Important caveat carried forward and reconfirmed**:
`exhaustive_subset_sweep.js` and `targeted_configs_analysis.js` use `pilotStateFeaturesHitByTrace`
(the real, marker-based detector) for the original 5, NOT the REST-reconstruction, for consistency
with the real production `hy3ProfileALogRankingFunction`'s own behavior — meaning this campaign's
score-level screening results for the original 5 still carry the generator-trace marker-blindness
limitation documented in `CTD_RARE_FAULT_ANALYSIS.md` (prior campaign) and `corrected_ranking_state_optimization`.
This was a deliberate choice to measure "what the real, unmodified ranking functions actually see
today," not "what a hypothetically-fixed detector would see" — the latter is a real, available
follow-up (wire in the REST-reconstruction for generator traces specifically) that this campaign
did not implement as a code change, consistent with the brief's "do not develop new Ranking
Functions" scope limit (changing the production detector's input source for one trace type would
be a borderline case closer to "fixing the ranking function's behavior" than "selecting features").
