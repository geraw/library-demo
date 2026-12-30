# Feature Validation Report — 7 State Features

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, unchanged. The original 5 `STATE_FEATURES`
in `ensemble-code.js`/`lib_stories.js` were read, never modified. This report covers correctness
first, discrimination second — per the brief's own instruction not to make performance claims
before correctness is established.

## 1. What was built

`src/seven_feature_evaluator.js` — a standalone, offline, trace-replaying evaluator for the
original 5 features plus the 2 brief-mandated additions:

- `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` (catalog P5): `∃ u1≠u2: loan(u1)=b1 ∧ loan(u2)=b2 ∧
  hold(u1,b2) ∧ hold(u2,b1)`.
- `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` (catalog P8): a user who has returned at least one
  loan successfully re-loans a book they have **not** already loaned before.

It replays each trace's own recorded REST events through a minimal in-memory relationship model
(active loans/holds keyed by the trace's own model-local ids), gating every state transition on
the event's own `expectedResponseCodes` (`expectsSuccess`) exactly as the brief requires:
preserves entity identity (ids tracked per user/book), distinguishes successful from rejected
operations, and reconstructs return/re-loan history across the trace.

## 2. Correctness issue found (and fixed) during test-writing

While writing boundary tests for `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK`, a real bug was
found: the first draft of this sprint's evaluator (adapted from the logic pattern in the
pre-existing `research_analysis/state_feature_discovery/scripts/simulate_state_features.js`)
fires the feature whenever a user who previously returned a loan loans **anything** again — it
never actually checks that the new book differs from a previously-loaned one, despite the
feature's own name and the catalog's own stated definition ("a user returns a loan and later
loans a **different** book"). A same-book re-loan after a return incorrectly counted.

This is a pre-existing gap in `simulate_state_features.js`'s own implementation, not introduced
by this sprint — this sprint's evaluator initially reproduced it, then fixed it (tracking each
user's full set of previously-loaned books and requiring the new loan's book to be outside that
set, not merely "any book"). This is disclosed here rather than silently carried forward, per
the brief's explicit "do not proceed with performance claims if correctness is not established"
rule. The pre-existing research file itself was left untouched (not a protected/production file,
but out of this sprint's scope to modify); this finding should be forwarded to whoever next
touches that script.

## 3. Unit test coverage (`tests/test_seven_features.js`, 15/15 passing)

Positive, negative, boundary, and rejected-operation cases for both new features, plus 4 tests
specifically targeting the exact regression class the brief calls out by name:

- **REGRESSION GUARD**: a trace where every single request is rejected must leave all 7 features
  `false` — passes.
- **REGRESSION GUARD**: a rejected return/cancel must leave the relationship active (no phantom
  removal) — passes.
- Boundary case confirming a same-book re-loan does **not** trigger
  `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` (the bug described in §2, now fixed and pinned by
  this test).
- Boundary case confirming a cancelled hold breaks `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` before
  it completes.

## 4. Cross-check against already-validated existing-feature results

`tests/crosscheck_against_historical.js` runs this sprint's evaluator over the 132 pre-existing
3-fault-pilot candidates (**development-time reuse only, not independent validation**, per the
brief's own rule) and compares its 5-existing-feature ensemble-level results against
`research_analysis/state_feature_discovery/scripts/simulated_feature_data.json`'s
`existing_simulated` column — itself already cross-validated against the real Ctrl markers with
0 mismatches across 660 checks (`STATE_FEATURE_CATALOG.md`).

**Result: 0 mismatches across 660 checks (132 candidates × 5 features).** This sprint's
independently-written evaluator reproduces the same existing-feature results as the
already-validated one. This confirms internal consistency of this sprint's own implementation; it
does **not** re-validate against live SUT markers directly (that validation happened previously,
elsewhere, and is cited, not repeated).

## 5. Discrimination on the fresh 10-trace pool (see `FRESH_CANDIDATE_REPORT.md` for provenance)

| Feature | Frequency (of 10 fresh traces) | Saturated? |
|---|---|---|
| `LOAN_BLOCKED` | 7/10 | No — notably less saturated than the historical 132/132 |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 8/10 | Nearly |
| `LOAN_AND_HOLD_SAME_PAIR` | 8/10 | Nearly |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 4/10 | No |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 2/10 | No |
| `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` | **0/10** | N/A — never observed in this fresh pool |
| `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` | 2/10 | No |

**Caveat, stated plainly: n=10.** Every number in this table and in `coverage_comparison_result.json`
is drawn from a single 10-trace pool — not enough to support a confident discrimination claim on
its own (see `STATISTICAL_VALIDITY_REPORT.md`). What it DOES show, consistently with the
historical 132-candidate finding in `STATE_FEATURES_ANALYSIS.md`/`STATE_FEATURE_CATALOG.md`: the
original 5 features remain close to saturated even on this independently-generated pool, while
`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` is at its most extreme — not merely "less saturated" but
**entirely absent** from this particular fresh pool. This is consistent with, not contradicted
by, the historical catalog's own disclosed caveat that this feature's presence is "highly uneven
across cells" (0% to 45.5%): a second independent sample landing at 0% is additional evidence for
that unevenness, not a new, separate finding.

## 6. Do the two new features add genuine information?

On this fresh pool, no claim of improved fault-detection value can be made (that requires Phase
F's actual detection results, reported separately in `REAL_FAULT_DETECTION_RESULTS.md`, and the
sample is far too small regardless). What CAN be said from this feature-layer analysis alone:
`USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` is **not** saturated here (2/10, vs. the original 5's
7-8/10), so Configuration C (original 5 + this feature) is measurably less saturated than
Configuration A on this pool — consistent with the historical finding (96.2% there vs. 20% here;
both samples agree it is not a constant). `CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` being 0/10 here
means Configuration B's added feature contributes **zero** new discrimination on THIS pool
specifically (any ensemble drawn from these 10 traces scores 0 on it, so it cannot distinguish
between them) — the opposite problem from saturation, but the same practical effect: no
discrimination available either way, on this specific sample. See `RANKING_COMPARISON_REPORT.md`
§"candidate discrimination" for how this plays out at the ensemble level.
