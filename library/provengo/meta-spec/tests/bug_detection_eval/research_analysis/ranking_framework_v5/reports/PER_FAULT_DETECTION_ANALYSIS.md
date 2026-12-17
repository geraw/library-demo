# Per-Fault Detection Analysis

Tally across all 24 primary-function evaluations (8 pools × 3 approaches), full 6-status
vocabulary, no recoding:

| Fault | DETECTED | NOT_DETECTED | NOT_APPLICABLE | REPLAY_ERROR | Notes |
|---|---|---|---|---|---|
| B1 | 0 | 24 | 0 | 0 | Always applicable, never detected this phase — consistent with every prior phase |
| F1 | 15 | 9 | 0 | 0 | Fires often |
| F6 | 23 | 1 | 0 | 0 | Fires almost always |
| F5 | 24 | 0 | 0 | 0 | Fires every single time — the most reliable detector in the inventory |
| F2 | 9 | 7 | 3 | 5 | Meaningful detection rate, but also the most error-prone adapter |
| C3 | 7 | 17 | 0 | 0 | Applicable every time, detected ~29% of evaluations — not "every pool/approach" as Phase 4 reported; see below |
| F4 | 11 | 9 | 3 | 1 | Meaningful detection rate |
| F3 | 0 | 5 | 13 | 6 | **Never detected this phase** — Phase 4's single natural-sampling detection does not repeat |
| B2 | 0 | 14 | 7 | 3 | Never detected — consistent with every prior phase (Phase 3's finding: doesn't activate even on its own scripted trigger) |
| C1 | 0 | 0 | 24 | 0 | Its precondition shape never occurred in any of this phase's 8 pools — consistent with Phase 3's 0/220 finding |

## Correction to a Phase 4 claim: C3 is not unconditionally detected

Phase 4's `PHASE_4_READINESS.md` described C3 as "validated positive detection, applicable and
detected in every pool/approach combination run this phase" (true for Phase 4's own 3 pools).
**This phase's larger, independent 8-pool sample shows C3 detected in only 7 of 24 evaluations
(~29%)** — applicable every time, but genuinely probabilistic in whether the natural ensemble
happens to trigger it, not deterministic. Phase 4's "every pool/approach" framing was accurate
for its own n=3 but should not have been read as a general property — this phase's larger sample
corrects that impression. C3 remains a real, validated, reasonably-frequent detector; it is not
a guaranteed one.

## Which faults drive the 3 pools where B (New-only) differs from A (Original)?

No single fault explains B's variance — it is spread across three different faults in three
different pools, which is itself informative:

- `pool_3`: B loses **F6** relative to A/C.
- `pool_4`: B gains **C3** relative to A/C.
- `pool_5`: B loses **F4** relative to A/C.

This pattern — a different fault involved each time, with no consistent direction — is what
would be expected from B selecting a substantially different, high-tie-count, effectively
near-arbitrarily-broken-tie ensemble each time (B's state term averages over only 2 features,
`FEATURE_LEVEL_ANALYSIS.md` showed this produces 50-240 exact ties per pool) rather than from any
systematic effect of the new features' semantics. **This is evidence AGAINST a real causal
relationship between the new features and these three outcome differences** — leave-one-fault-out
sensitivity is not needed to isolate a single driving fault, because there isn't one; the
variance looks like selection noise, not a feature effect.

## REPLAY_ERROR distribution — checked for bias, found none

15 REPLAY_ERROR instances occurred (F2: 5, F3: 6, F4: 1, B2: 3), split exactly 5/5/5 across
Approaches A/B/C — no approach was disproportionately affected. In `pool_3` and `pool_4`
specifically, A and C show *identical* REPLAY_ERROR patterns (same faults, same pools) because A
and C selected the identical ensemble there — the errors are a property of those specific traces
under replay, not of the ranking approach. **This phase did not implement a retry policy for
REPLAY_ERROR** (brief section 11's "where practical" rerun was not done, given the time already
spent on the main 8-pool × 3-approach run) — disclosed as a real limitation in
`INTEGRITY_AND_REGRESSION_REPORT.md`, not hidden. Given the even, pool-correlated (not
approach-correlated) distribution, retrying is unlikely to change the headline C-vs-A null
result, but it could change F2/F3/F4/B2's own applicability/detection counts and should be done
before those specific faults' numbers are treated as final.
