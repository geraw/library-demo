# Optimization Methodology — Staged Plan for Finding the Best Coverage-Based Ranking Strategy

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, unchanged. This is a methodology proposal,
not an execution — no new ranking function or SUT campaign was run to produce it.

## Why a staged methodology is needed now, not only in the abstract

This task's own offline analysis (`RANKING_FUNCTION_COMPARISON.md`, `STATE_FEATURES_ANALYSIS.md`)
found that 3 of the 8 functions already compared in the pilot (`ws1Balanced`, `iw2ProfileB`,
`combinedCoverageFunctionV3`) are either numerically identical or near-identical in behavior, and
that the apparent "winners" (`mink5`, `hy2`, `hy3`) were never tested on data independent of the
same 132 candidates used to observe the pattern in the first place. Any further formula
development from here, without a staged process, would repeat exactly this problem at a new
formula instead of fixing it.

## Stage 1 — Feature validation and selection (offline, no new candidates)

- Recompute per-feature saturation, redundancy, and detection-association (as done in this task)
  against a **second, independent set of candidates** not yet analyzed — e.g. the original
  size-3/size-5 ranking evaluations' own raw ensembles (`ranking_eval_ensemble3/`,
  `ranking_eval_post_fuzzing/`), to check whether this task's saturation finding (97.7-100% state
  presence, 77% CTD unit saturation) replicates outside the 3-fault pilot's own 132 candidates,
  or is itself an artifact of this specific pool generation.
- Decide, with that evidence, whether `LOAN_BLOCKED` is retained, investigated further (as
  recommended here), or given a stricter trigger condition — **not** removed by rarity (it is not
  rare) and **not** removed without the Stage-1 replication check above.
- Output: a frozen, documented feature set for Stage 2 — changes to State/CTD definitions
  themselves are out of this task's scope and would need their own separate sign-off, since they
  touch Gera's model's instrumentation, not just the ranking layer.

## Stage 2 — Ranking-function development (offline, development data only)

- Develop new formulas (`NEW_RANKING_FUNCTION_PROPOSALS.md`) and tune any free parameters (e.g.
  the weights in `complexityWeightedStateRankingFunction`) **only against a designated
  development pool**, generated fresh, never reused in Stage 4/5.
- **The existing B1/F1/F6 pilot data (132 candidates) is hereby designated as already-spent
  development data, not available for Stage 4/5 validation** — it has already been looked at
  exhaustively in this task (every correlation, every saturation number) to motivate the new
  proposals, which is itself a form of information leakage into formula design, disclosed here
  explicitly rather than ignored.

## Stage 3 — Weight and parameter optimization (offline, same development data, explicit
## overfitting controls)

- Any numeric weight search (e.g. picking the exact mixing coefficient in Proposal D1's
  interaction bonus) happens only on the development pool from Stage 2, with the resulting
  formula **frozen** before Stage 4 begins — no further tuning once Stage 4 data is touched.
- Record every parameter value tried and why, not only the final choice — so a future reviewer
  can tell a principled search from a single lucky guess.

## Stage 4 — Independent validation (fresh pools, fresh SUT replay, held out from Stages 1-3)

- Generate **new pools, independently**, for both tracks and both sizes, that were not used in
  Stage 1-3 and are not the 3-fault pilot's 132 candidates.
- Run the frozen formulas from Stage 3 (new proposals) alongside the unchanged 8 existing
  functions and random selection, under the **same fairness constraints** already established in
  `NEXT_RANKING_EXPERIMENT_PROTOCOL.md` (equal candidate counts, equal replay budget, identical
  fault set, deterministic tie-breaking).
- This is the first point at which a new formula's correlation with real detection may be
  reported as a validation result rather than a development-time observation.

## Stage 5 — Final comparison against existing functions and baselines

- Compare Stage 4's validation results for every formula (new and existing) side by side, with
  the same statistical caveats as the 3-fault pilot (Spearman where defined, explicit
  `undefined` otherwise, no significance claims from an exploratory sample size).
- Report pool-by-pool results, not only pooled aggregates (per this task's own finding that one
  pool, `track2_fault_relevant_size5_pool2`, concentrated 52 of 185 `REPLAY_INCOMPLETE` cases
  essentially alone — aggregating away this kind of pool-specific effect would hide exactly the
  information a confirmatory study needs to catch).

## Development vs. validation vs. held-out test data

| Dataset | Used for | Reused later? |
|---|---|---|
| 3-fault pilot (132 candidates, this task's own analysis) | Stage 1/2 motivation only | **No — spent, excluded from Stage 4/5** |
| Stage 2/3 development pool(s) | Formula design + parameter tuning | No — excluded from Stage 4/5 |
| Stage 4 validation pools | First independent test of frozen formulas | Becomes historical once reported; a true held-out *test* set would need a **fourth**, never-yet-generated pool, reserved explicitly for a future confirmatory publication-grade claim, not spent even in Stage 5 |

## Preventing overfitting to B1/F1/F6 specifically

The 3-fault scope (B1, F1, F6) was chosen because they are the only 3 of 12 validated faults with
a **generic** detector (`ORACLE_VALIDATION_REPORT.md`). Any formula whose design is motivated by
*these three faults' specific preconditions* (e.g. weighting `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`
because it correlates with F1 in this exact dataset) risks overfitting to a 3-fault slice that was
chosen for *measurability*, not for being representative of the other 9. **Mitigation**: Stage 4
validation should include, as soon as feasible, at least a subset of the other 9 faults once the
precondition-matching layer recommended in `NEXT_RANKING_EXPERIMENT_PROTOCOL.md` exists — a
formula that only helps B1/F1/F6 and not the other 9 should be reported as such, not generalized.

## Preventing leakage from known doctoral fault-triggering sequences

**Disclosed directly, not hedged**: `fault_oracles.py`'s hand-built trigger sequences for all 12
faults were read, in full, by the same research process proposing these new formulas. This is a
real form of leakage already present and not reversible. The concrete mitigations already in
place and to be continued: (1) no candidate pool at any stage is permitted to contain one of
those exact hand-built sequences as one of its traces (`CANDIDATE_GENERATION_DESIGN.md`'s
existing rule, carried forward); (2) Track 2's structural metrics are defined in terms general
enough to apply to any model (entity revisit depth, fanout, concurrent holds), not as literal
copies of any fault's sequence, with the two fault-motivated metrics disclosed as such; (3) this
document's Stage 1 explicitly separates "informed by having read the faults" (unavoidable, given
who is doing the research) from "directly encodes a fault's exact sequence into a candidate"
(avoidable, and avoided).

## Pool independence, equal budgets, statistical uncertainty, reproducibility

All four are already operative requirements, carried forward unchanged from
`NEXT_RANKING_EXPERIMENT_PROTOCOL.md`: 3 independent pools per (track, size) cell, identical
candidate counts and replay budgets per method within a cell, Spearman reported as `undefined`
rather than forced, and every pool/ensemble/score/result file retained on disk with recorded
generation commands.

## Optimization target: total detections vs. unique faults detected

**Recommended target: maximize the number of *distinct* faults detected across the test budget,
not the raw sum of detections**, for a concrete, evidence-based reason: in this task's own data,
F1 and F6 are both detected very frequently (73-98%), while B1 is detected 0% — a formula that
maximizes *total* detections could in principle "win" purely by getting slightly better at the
two already-easy faults, while contributing nothing toward the faults that are actually hard to
reach. Maximizing *unique faults covered* directly rewards progress on faults like B1 (and, once
measurable, the 9 body/state faults) instead of letting easy faults dominate the objective. This
recommendation should itself be revisited once more than 3 faults are measurable, since "unique
faults covered" can saturate just as easily as State/CTD coverage did if the fault set is small.
