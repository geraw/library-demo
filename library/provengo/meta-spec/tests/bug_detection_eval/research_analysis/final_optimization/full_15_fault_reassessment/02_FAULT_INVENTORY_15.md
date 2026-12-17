# 02 -- Complete 15-Fault Inventory (Stage 3 update)

Updates Stage 2's inventory in light of Stage 3's engineering work. Full per-fault detail with
exact citations is in `02_FAULT_INVENTORY_15.csv` (regenerated via `scripts/regenerate_fault_inventory_csv.py`
using Python's `csv.writer` to guarantee correct quoting -- Stage 2's version had a real,
now-fixed bug: an unescaped comma inside F4's `generic_pipeline_integration` field broke column
alignment for that row and several others once Stage 3 added longer free-text fields).

## Summary counts (corrected)

| Readiness class | Count | Faults |
|---|---|---|
| A. ORACLE_VALIDATED_AND_EVALUABLE | **12** | B1, B4, B5, B6, F1, F2, F3, F4, F5, F6, C1, C3 |
| B. ORACLE_VALIDATED_BUT_REQUIRES_TARGETED_GENERATION | 0 | -- |
| C. ORACLE_VALIDATED_BUT_ACTIVATION_UNRESOLVED | 1 | B3 |
| D. ORACLE_VALIDATED_BUT_INTEGRATION_INCOMPLETE | 1 | B2 |
| E. ORACLE_INVALID_OR_UNVALIDATED | 0 | -- |
| F. NOT_EVALUABLE_WITH_CURRENT_INFRASTRUCTURE | 1 | C2 |

**15/15 faults classified; 12/15 genuinely ready for generic-pipeline experiments today** (up from
Stage 2's correctly-counted 9, once the count/name discrepancy flagged at the start of this Stage
is fixed -- Stage 2's summary table said "10" but named only 9 faults; the true Stage 2 count was
9). This is not "15/15 evaluable" -- B2, B3, and C2 remain genuinely not generic-pipeline-ready,
for three different and clearly distinguished reasons (see below). No fault was forced into
category A without evidence.

## What changed this Stage, and why

- **B4, B5, B6: D -> A.** Stage 2 found these fully oracle-validated, activated, and
  model-reachable, but never wired into the generic per-trace pipeline. Stage 3 wrote generic
  FINDER/DETECTOR adapters (`scripts/b456_fault_adapters.py`), validated them with real
  positive/negative/applicability controls against the live SUT, wired them into a new
  `evaluate_selected_ensemble_v2.py`, and confirmed via regression testing that the original 10
  faults' results are byte-identical before and after. See `B4_B5_B6_INTEGRATION_REPORT.md`.

- **B2: stays non-ready, but the story changes materially.** Stage 2 found B2's EXISTING scripted
  oracle never activates the fault (`REACHABLE_NOT_YET_DETECTED`) and flagged a 3-book chain as
  the untested fix. Stage 3 built and ran that exact 3-book chain against the real live SUT and
  **confirmed real activation** -- a genuine positive finding. However, the EXISTING generic
  pipeline adapter (`state_fault_adapters.py`'s `find_b2_candidates`) scans for the OLD, now-proven
  structurally-incapable 2-book shape, so it will never fire in practice. B2 moves from category C
  (activation unresolved) to **D** (oracle validated + activated, but the generic integration that
  exists is non-functional and needs rewriting) -- a more precise, not a worse, classification.
  See `B2_ACTIVATION_INVESTIGATION.md`.

- **B3: stays in C, with a sharper argument, no change in disposition.** Stage 2 disproved the
  original desync hypothesis empirically; Stage 3's limited source review (not a fresh expensive
  investigation) finds a likely structural reason the fault's guard condition may be
  self-defeating by construction. Decision: do not invest further without a concrete new lead. See
  `B3_INVESTIGATION_DECISION.md`.

- **C1: A (unchanged), but the disclosed counting gap is now resolved.** C1's generic adapter
  works and was already in `FROZEN_FAULT_INVENTORY`; Phase 6's own primary-metric scripts silently
  excluded it. Reconciled this Stage: confirmed C1 was never actually `DETECTED` in any of Phase
  6's 110 result cells, so the gap had zero effect on any reported number. See
  `C1_COUNTING_RECONCILIATION.md`.

- **C2: unchanged (F), not revisited.** Genuinely out of this Stage's task list.

## The central finding, restated with Stage 3's corrections

Every Phase 2-9 ranking/state-feature experiment to date used a 10-fault pipeline inventory
(`B1,F1,F6,F2,F5,F3,F4,C1,C3,B2`), undercounting the number of faults that were ALREADY
oracle-validated and model-reachable (13, once B4/B5/B6 are included) by 3, and ALSO silently
excluding C1 from the primary metric even though it was technically runnable (though this
particular gap turned out to have zero numerical consequence). A future ranking/state-feature
experiment can now draw on a genuinely wider, 12-fault generic-pipeline inventory
(`B1,B4,B5,B6,F1,F2,F3,F4,F5,F6,C1,C3`) -- not yet exercised in any real comparison, since running
that comparison was explicitly out of Stage 3's scope (integration + validation only).
