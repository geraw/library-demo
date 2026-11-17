# Phase 17 Section 13 — Feature-Set Neutrality Verification

Every infrastructure item built or proposed in this phase, checked explicitly against
"does this benefit Method S and Method B symmetrically, or could it structurally favor
one":

| Item | Touches feature coverage? | Favors S or B? |
|---|---|---|
| `precondition_trigger_instrumentation.py` | No — operates on raw REST replay logs only, never imports `phase14b_features/` | Neutral by construction |
| `contract_aware_oracle.py` (CONTRACT_AWARE mode) | No — applies identically to any replayed event regardless of which feature set (if any) selected the trace it came from | Neutral — a contract violation is either present in a trace's events or not, independent of why that trace was selected |
| `defect_family_catalog.md`'s C1-C3 | No — none reference `LOAN_BLOCKED_VIA_*`, `BOOK_DELETE_BLOCKED_*`, or any of the 13/5 feature names; grounded purely in `sut.py`/`interfaces.library.js` | Neutral |
| `feasibility_gate.py` | No — operates on a family's trace-level detection rate, not on which selector picked which trace | Neutral |
| Candidate pool-size increase (K3 / Section 9) | Changes `C(n,5)` for BOTH methods identically — both Method S and Method B select from the exact same enlarged candidate pool, per the standing Phase 15/17 requirement (Section 10's "every candidate pool must be shared by Method S and Method B") | Neutral — re-verified, not just assumed: nothing in `common_selection.py` (Phase 14B, unread/unmodified this phase) depends on pool size in a feature-set-specific way |

## Confirmed invariants carried forward unchanged from Phase 15

Directly re-checked this phase, not assumed:
- Both methods still would draw from identical candidate pools (no separate-pool logic
  exists anywhere in this phase's new code — `run_full_corpus_diagnosis.py` and all
  diagnostic scripts operate on the single already-frozen `fresh_pools/` set, read-only).
- `common_selection.py` (Phase 14B's frozen symmetric selector) was not opened,
  imported, or modified anywhere in Phase 17's new files — the only selector-adjacent
  code this phase wrote is the feasibility-gate's `p_ensemble_detects`, which computes a
  property of a *family*, not a ranking decision.
- The persistent 13-vs-5 feature-count asymmetry (documented in Phase 14B/16) is
  **unchanged and unresolved** — this phase does not touch it, per the task's own
  instruction to document, not resolve, that confound.

## Items that are NOT neutral by nature (disclosed, not hidden)

- A future mutant selected from the C1-C3 catalog could, in principle, happen to
  correlate with one feature set's typical ensemble composition purely by chance (e.g.
  if C3's trigger condition tends to co-occur with a state one feature set captures and
  the other doesn't). This is not evaluated here — the catalog's independence review
  in Section 11 only checked independence from *other mutants*, not from either feature
  set's typical selections, because doing so before any confirmatory run would itself
  require looking at comparative outcomes, which the task's own Section 6.10/16 explicitly
  forbids before acceptance. This is flagged as an open methodological question for
  whoever runs the next confirmatory phase, not resolved here.
