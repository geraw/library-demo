# Research Progress Report: Coverage-Based Ranking Functions for Fault-Revealing Test Selection

Prepared for advisor meeting. Branch `parameter-coverage-redesign` (HEAD `b1bf56f`); master
(`44adbe9`) and all seven existing ranking functions remain unmodified throughout this analysis.

## 1. Research objective

Our long-term objective is not to validate the seven existing coverage-based ranking functions in
isolation, but to determine the most effective combination of (i) State Coverage features, (ii)
CTD Parameter Coverage features, (iii) feature weighting, and (iv) ranking-function design for
maximizing **actual fault detection** under a fixed test-ensemble budget — and, where the existing
design is shown to be weak, to propose and justify better alternatives.

## 2. Work completed

1. A reliability defect in our SUT-launching infrastructure (an unread subprocess output pipe,
   causing freshly-started doctoral mutant servers to hang after ~30-47 requests) was diagnosed
   with direct causal evidence and repaired, confined entirely to our own evaluation code.
2. Two independent candidate-ensemble generation strategies were designed and implemented:
   "Natural" (unmodified `provengo sample`/`ensemble`) and "Fault-Relevant" (post-generation
   selection by model-agnostic structural metrics: entity revisit depth, lifecycle recreate
   cycles, cross-entity fanout, concurrent-hold depth).
3. A 132-candidate exploratory pilot (3 validated faults — B1, F1, F6 — the only 3 of 12 with a
   detector generic enough to apply to arbitrary candidates; 2 tracks × 2 sizes × 3 pools × 11
   candidates each) was executed with full, untruncated trace replay.
4. **This task**: a full offline re-analysis of that pilot's raw data — not a restatement of its
   summary numbers — covering State Feature saturation/redundancy, CTD unit saturation/
   redundancy, ranking-function behavior decomposition, offline counterfactual rescoring, and a
   dedicated audit of incomplete replays.

## 3. Current experimental setup

8 scored ranking methods (7 research functions + production `combinedCoverageFunctionV3`) plus
random selection; ensemble sizes 3 and 5; 12 independently generated pools (3 per track×size
cell); full 80-event trace replay against freshly isolated SUT subprocesses per trace per fault
per arm. Fault set restricted to B1/F1/F6 by design, since the remaining 9 of 12 validated faults
have no detector that works on a generically-generated candidate (only on their own hand-built
trigger sequence) — this restriction, not an oversight, is why this pilot cannot speak to overall
fault-detection capability, only to these three.

## 4. Main empirical findings (cross-checked directly against raw data in this task)

- **B1 was never detected (0/132), in every cell.** F1 was detected in 98/132, F6 in 91/132.
- **State Coverage is nearly saturated**: all 5 features are present in 97.7-100% of the 132
  candidates. `LOAN_BLOCKED` is present in literally every candidate.
- **CTD Parameter Coverage is even more saturated**: 20 of 26 units (77%) are hit by every single
  candidate; only 6 units (all requiring a reference to an already-deleted entity) ever vary.
- **`ws1BalancedRankingFunction` and the production `combinedCoverageFunctionV3` are numerically
  identical** on every one of the 132 candidates (identical min/max/mean/standard deviation) —
  not merely similar. Comparing "8 functions" in the pilot was effectively comparing 7.
- Ranking-selected candidates outperformed random selection on mean faults detected in all 4
  cells, by a small but consistent margin (+0.056 to +0.278).
- The three functions that reward *repetition* across traces (`mink5`, `hy2ProfileBLinear`,
  `hy3ProfileALog`) showed the strongest score-to-detection correlation (0.3-0.56); the three
  presence-only functions (including production) showed the weakest or undefined correlation,
  directly explained by the saturation finding above: a presence-based score has almost no
  variance left to correlate with anything once the underlying feature is nearly always present.
- An offline re-scoring experiment (same 132 candidates, no new replay) found that a **trivially
  simple, uncapped sum of per-feature trace repetition counts** — no CTD term, no importance
  weights — correlates with total detections at ρ=0.557, matching or exceeding every existing
  formula's best individual-cell result. This is a same-data re-analysis finding, explicitly not
  an independently validated result, and is reported with that caveat.

## 5. Critical limitations

- **Exploratory, not confirmatory**: n=33 candidates per cell, 3 pools, 2 faults with any outcome
  variance at all. No statistical significance is claimed for any comparison above.
- **The 12 doctoral faults, including F1/F6 used throughout this analysis, were already used to
  develop and validate the detection oracle itself.** Any apparent predictive relationship found
  here between a ranking function/feature and fault detection should be read as a hypothesis for
  independent testing, not as an externally validated result.
- **185 of ~1,716 (trace, fault) replay pairs were `REPLAY_INCOMPLETE`**, audited in this task:
  52 on B1, 81 on F1, 52 on F6; 66 in the Natural track vs. **119 in the Fault-Relevant track**
  (nearly double); 82 at size 3 vs. 103 at size 5; and, per-candidate, **ranking-selected
  candidates showed a materially higher incomplete rate (≈1.57/candidate) than random candidates
  (≈0.94/candidate)**. Investigated directly: every sampled case is a deterministic, trace-content
  property (an unmapped `@{...}` placeholder, identical in both the healthy and faulty arm of the
  same trace — never a hang or a reliability regression) concentrated heavily in a few specific
  pools (one pool alone, `track2_fault_relevant_size5_pool2`, accounts for 52 of the 185). These
  pairs were correctly excluded from both the detection numerator and denominator throughout, per
  protocol, but the concentration in the Fault-Relevant track and in ranking-selected candidates
  means this pilot's two headline comparisons (Natural vs. Fault-Relevant; ranking vs. random)
  rest on a somewhat smaller and unevenly-distributed effective sample than the raw "132
  candidates" figure suggests. This should be stated explicitly in any claim drawn from this
  pilot.

## 6. What we learned about State Coverage

The five features are not rare — they are nearly universal at the pool/ensemble sizes tested,
which is the opposite problem from the one usually worried about. One pair
(`BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`) is perfectly redundant in this data
(phi=1.0). `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` and `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` are the
most information-distinct and show the clearest (still modest) ties to F1 and F6 respectively,
matching their known business meaning. No feature has any measurable relationship to B1, because
B1's actual precondition — a multi-step, multi-user hold-queue hand-off — has no corresponding
state marker in the model at all. This is a concrete, named gap: the existing five features
describe *simultaneous concurrency*, not *sequenced hand-off*.

## 7. What we learned about CTD Parameter Coverage

Effectively, CTD Parameter Coverage is a 6-unit discriminator wearing a 26-unit label at these
ensemble sizes: 20 of 26 units require no real precondition and are hit by every candidate. The
6 units that do vary all share one structural property — referencing an already-deleted entity —
and this is also the only category the 26-unit universe tests for sequencing at all. Combined
with an independent finding from the candidate-generation design work (0 of 22 naturally-sampled
traces across two samples ever contain a create→delete→*recreate* cycle), this points to a
specific, well-evidenced gap: the universe has no unit for *id reuse after deletion*, which is
exactly what at least one validated fault (C3) depends on.

## 8. What we learned about ranking functions

Most of the apparent diversity among the eight scored functions is illusory at small pool sizes:
one pair is exactly identical, a third tracks them closely enough to share rank correlations in
several cells, and the three that distinguish themselves do so for an identifiable, mechanical
reason (rewarding repetition against an otherwise-saturated feature set) rather than an
unexplained emergent property. No function was best in every cell. We now have a concrete,
testable hypothesis — uncapped repetition sensitivity, even without any importance weighting —
for why they differ, rather than only an empirical ranking of which one "won" this pilot.

## 9. Proposed methodological improvements

A five-stage methodology (feature validation → formula development → parameter tuning →
independent validation → final comparison) with explicit, disclosed separation between
development data (including this pilot's own 132 candidates, now spent), tuning data, and a
genuinely held-out validation set — detailed in `OPTIMIZATION_METHODOLOGY.md`. The key proposed
change in objective: optimize for the number of *distinct* faults detected under the budget, not
total detections, specifically because our own data shows two faults (F1, F6) are already easy
and one (B1) is currently unreachable by any tested method — a total-detections objective would
reward getting marginally better at the easy faults over making any progress on the hard one.

## 10. Next research milestones

1. Build a generic precondition-matching layer for the 9 body/state faults that currently have
   no detector beyond their own hand-built sequence (prerequisite for any fault set larger than
   3).
2. Re-run the State/CTD saturation analysis against an independent dataset (the original
   size-3/size-5 campaigns' raw ensembles) to check whether the saturation finding generalizes
   beyond this pilot's specific pools.
3. Investigate the Fault-Relevant track's elevated `REPLAY_INCOMPLETE` rate and its concentration
   in specific pools before trusting any Natural-vs-Fault-Relevant comparison at a larger scale.
4. Execute Stage 2/3 of the proposed methodology (formula development and tuning) on a fresh
   development pool, explicitly excluding this pilot's 132 candidates.

## 11. Specific questions for advisor feedback

1. Is restricting the confirmatory experiment's primary analysis to 3 of 12 faults (until the
   precondition-matching layer exists) an acceptable interim scope, or should that engineering
   work be prioritized before any further ranking-function comparison?
2. Given that `ws1BalancedRankingFunction` is numerically identical to the production baseline,
   should it be retired as a separate research candidate, or kept as an intentional sanity check?
3. Does the proposed shift in optimization target (unique faults detected, not total detections)
   match the department's/your own view of what this line of research should ultimately optimize
   for?
4. Is the disclosed leakage from having read all 12 faults' hand-built trigger sequences while
   designing new candidate-generation metrics and ranking-function proposals an acceptable,
   sufficiently-disclosed limitation for a thesis-level claim, or does it need a stricter
   firewall (e.g. a second researcher who has not read the fault definitions designing Track 2)?
