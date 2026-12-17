# Ranking and Selection Mechanism Analysis — Phase 10

Section 6 asks which of 5 candidate explanations accounts for "same detection count across all 8
configurations," with data support for each.

## A. Different ensembles exposing the same faults — **directly observed, strongest-supported**

Not an inference: `CONFIGURATION_DIFFERENCES.md` shows 8/11 pools select at least one genuinely
different ensemble across the 8 configurations (verified index-set diffs, e.g. `v5_pool_2`'s
trace-1-for-trace-5 swap), and `PER_FAULT_COMPARISON.md` confirms the detected-fault set is
identical in every one of those cases. This is the direct, proximate mechanism — not a hypothesis
about why, but a description of what is measurably happening: swapping which trace occupies a
slot in the ensemble, when it happens, lands on a fault-equivalent substitute every time in this
dataset.

## B. Strong overlap in fault-relevant behavior between candidate traces — **plausible, partially supported, not directly measured this phase**

Consistent with A, but a deeper claim: it implies the traces being swapped in and out generally
carry very similar fault-relevant payloads, not just coincidentally in these 8/11 cases. This
phase did not compute trace-level fault-detection contribution (which single-trace fault coverage
this would require is not in Phase 9's raw data — the data available is ensemble-level, not
trace-level). **Cannot be confirmed or ruled out from existing data**; flagged as missing evidence
below.

## C. Saturation in the available fault inventory — **directly supported, both ends**

From `FAULT_DETECTION_MATRIX.md`: `F5` and `F6` are detected in 100% of applicable cells
(ceiling-saturated — any reasonable ensemble catches them, so no feature choice can improve on
"always detected"). `B1` and `B2` are detected in 0% of applicable cells (floor-saturated — see
`FAULT_BLIND_SPOTS.md` for evidence these require scenario preconditions essentially absent from
current trace generation, so no feature choice among the ones tested can move them either). Of
the 9 primary faults, only `F1` (0.727), `F2` (0.300, partly error-contaminated), `F3` (0.205,
heavily error- and applicability-contaminated), `F4` (0.381), and `C3` (0.364) sit in a range where
a feature-driven ensemble change could plausibly move the needle at all — and even among those,
Section 3/4 showed zero actual movement for these 5 candidates. **This substantially narrows the
"addressable" fault surface for any future State Feature work to roughly 5 of the 9 primary
faults** (and realistically fewer once `F2`/`F3`'s error contamination is addressed), which is
itself a partial explanation for why finding a feature that moves the overall count is hard: most
of the inventory's faults are already locked at a ceiling or floor no feature choice can affect.

## D. Insufficient diversity in generated traces — **directly supported by this phase's own new evidence**

`FAULT_BLIND_SPOTS.md` Section 3 shows that 5-7 of each 10-trace pool's traces are flagged by the
existing (if imperfect) validity-filter heuristic across 5 of the 11 development pools, and in 4
of those, at least one flagged trace carries the *confirmed* out-of-order RTV bug. A pool where
roughly half the traces carry a generation irregularity has a narrower effective diversity than
its nominal size-10 suggests — fewer genuinely independent, uncontaminated candidates for the
ranking function to meaningfully choose among. This does not by itself prove trace *diversity* in
the business-scenario sense is low (that is a different question from generation correctness), but
it does mean a meaningful fraction of the "different ensembles" in Section A above may be
choosing among a smaller effective pool than assumed, which would make fault-detection
equivalence across swaps more likely, not less.

## E. Limitations in the selected State Features — **weakly supported; the least likely primary explanation**

If this were the dominant cause, selection itself should rarely change (features too weak to move
scores). That is not what was observed: `FEATURE_LEVEL_IMPACT.md` shows real, substantial
selection sensitivity (up to 6/11 pools for one candidate). The bottleneck is not that these
features fail to discriminate at the scoring level — it is that discrimination at the scoring
level does not, on this trace population, translate into discrimination at the fault-detection
level. This explanation is not ruled out as a *contributing* factor (a feature could in principle
be scoring-sensitive yet still conceptually irrelevant to any of the 9 primary faults' triggering
conditions — plausible for at least `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`, given its
high correlation with an already-retained feature) but the data does not support it as the primary
or sole explanation the way C and D are directly supported.

## Ranked summary

1. **C (fault inventory saturation, both ceiling and floor) and D (trace-generation irregularities
   narrowing effective diversity)** are the best-supported explanations, each with direct
   quantitative evidence from this phase.
2. **A (same-faults-different-ensembles)** is the directly observed mechanism connecting C/D to the
   null result, not a competing explanation — it is how C/D manifest at the fault-detection layer.
3. **B (trace-level overlap)** is a plausible deeper account of A but untested with available data.
4. **E (feature limitations)** is the least supported as a primary cause, though plausible as a
   secondary factor for specific features (notably `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_
   BOOKS`).

## Missing evidence

No trace-level (as opposed to ensemble-level) fault-detection contribution data exists in any
prior phase's raw results. Establishing explanation B with confidence would require either (a)
single-trace replay (an ensemble of size 1) across the relevant swapped-trace pairs, or (b) an
oracle-level static analysis of each trace's content against each fault's precondition without a
live replay. Neither was run this phase (would require new replay work, out of this read-only
phase's scope) — proposed as the minimal follow-up experiment in `NEXT_RESEARCH_DIRECTION.md`.
