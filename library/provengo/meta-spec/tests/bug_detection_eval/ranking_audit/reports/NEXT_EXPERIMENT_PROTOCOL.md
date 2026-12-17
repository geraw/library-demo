# Next Experiment Protocol

**Design only — not run.** No new fault-detection experiment, candidate generation, or SUT replay
was executed to produce this report, per the task's explicit restriction.

## 1. Research question

Does any ranking strategy — among the 8 existing functions, `MINK3` (recommended replacement for
`NL2_harmonic`, not evaluated in the 3-fault pilot), and the research-only proposals in
`NEW_RANKING_RESEARCH_PROPOSALS.md` — select test ensembles that detect more real faults than
random selection, **on data not used to develop or select any of these candidates**?

## 2. Dataset discipline — three explicit tiers

| Tier | Purpose | What may use it |
|---|---|---|
| **Development** | Deriving/tuning formulas, choosing which of 20→7 candidates to keep, identifying saturated features/units | The 40-trace screening pool (`ranking_function_screening/`), the 132-candidate 3-fault pilot, all `research_analysis/` offline re-analyses (B1 proposal, redundancy findings) — **all already "spent" on development; none may be used again as if independent** |
| **Validation** | Checking whether development-tier findings replicate | **New** `provengo sample` pool(s), generated fresh for this experiment, never seen by any formula-selection or feature-discovery step above |
| **Final confirmatory** | The single number reported as "does ranking beat random" | A **second, independent** fresh pool, generated AFTER all formula/feature choices are frozen, used exactly once, no further tuning permitted afterward |

This is stricter than any single experiment run so far: the real fault-detection sprint's one
fresh pool functioned as a validation-tier dataset only (it revealed the production/tie-breaking
finding) — it was never used to select or tune a formula, so it remains usable as one validation
point, but **it alone is not a confirmatory dataset** (n=1 pool; see `STATISTICAL_VALIDITY_REPORT.md`).

## 3. Candidate pools

- At least **3 independent validation pools** and **1 independent confirmatory pool**, each a
  fresh `provengo sample` invocation (own SUT reset), size ≥10 traces (the robustness study found
  pool-to-pool state-coverage heterogeneity even at n=4 pools of 10 — more/larger pools reduce,
  but do not eliminate, this).
- Record for every pool: model revision/HEAD hash, random seed, trace count, max trace length,
  generation command, trace hashes, generation duration — exactly the discipline the real sprint
  already applied to its one pool (`FRESH_CANDIDATE_REPORT.md`), extended to every pool here.
- Ensemble sizes: 3 and 5 (consistent with every prior study, for comparability), plus **one
  larger size (e.g. 8-10)** specifically to test whether State/CTD saturation (confirmed at sizes
  3-5 everywhere examined) persists or eases — currently UNKNOWN, flagged in
  `STATE_CTD_QUALITY_ASSESSMENT.md`.

## 4. Methods compared

All 8 existing functions (unmodified) + `MINK3` (recommended by the robustness study, never
fault-detection-tested) + random baseline (≥5 seeds, not 3 — the 3-fault pilot's n=9 random draws
per cell is already thin) + **at most 2** of the research-only proposals in
`NEW_RANKING_RESEARCH_PROPOSALS.md`, chosen in advance and frozen before touching the validation
pools (G1 `tieBreakingDiversityRankingFunction` is the strongest candidate to prioritize, since it
directly targets `RANKING_IMPLEMENTATION_AUDIT.md` Finding 1's demonstrated real-world consequence).
Adapters, if needed to feed raw ensembles into the pure pilot formulas, must be the already-proven
`provengo_integration_check.js`-style adapter (confirmed byte-identical in the robustness study),
not a new, unverified one.

## 5. Equal budgets, repeated runs

- Identical candidate pool and ensemble-size budget for every method, every pool — never let one
  method see more candidates or more replay attempts than another.
- **Repeat the full optimizer run ≥3 times per (method, pool, size) cell** with different internal
  seeds where the tool allows it — Finding 1 shows the SAME formula can select different ensembles
  across runs when ties exist; one run per cell cannot distinguish "this formula is good" from
  "this run happened to land on a good tied candidate." No report read in this audit has done this
  yet; it is the single most important procedural gap this protocol closes.
- Reproducibility: pin the `provengo` CLI/jar version, record it per run — the real sprint's
  `MEETING_BRIEF.md` found console-rank and offline-recomputed-rank can disagree (an unresolved,
  disclosed uncertainty); use the offline-recomputed-from-written-JSON number as authoritative,
  consistent with every prior study's choice, and re-confirm this convention still holds for
  whatever CLI version the next experiment actually uses.

## 6. Fault-oracle scope — explicit per the brief's requirement

- Primary (natural-candidate) track: **only** B1, F1, F6 — the only 3 of 15 faults with a
  generic, precondition-free detector, confirmed by this session's own prior sprint
  (`FAULT_ORACLE_APPLICABILITY.md`). Every other fault is `NOT_EVALUATED` on this track, by
  construction, every time — never silently omitted from the report, always listed as
  `NOT_EVALUATED` with a count.
- Diagnostic track (hand-built trigger sequences for the other faults, where
  `ALL_FAULTS_REACHABILITY_REPORT.md` provides a proven sequence): run as a **separate, labeled
  track**, never pooled with the natural-candidate comparison, and never used to give one ranking
  method extra fault-specific candidates the others didn't get (same restriction the real sprint
  already applied).
- Healthy/faulty paired validation: reuse `fault_oracles.py`/`sut_launcher.py`/
  `run_paired_validation.py` unmodified, exactly as the real sprint did — do not rebuild.
- Outcome categories kept distinct throughout: `DETECTED`/`NOT_DETECTED`/`NOT_APPLICABLE`/
  `NOT_EVALUATED`/`REPLAY_INCOMPLETE`/`INFRA_ERROR` — never collapsed, never silently redefined
  mid-experiment.

## 7. Statistical analysis plan (pre-registered, before seeing confirmatory-pool results)

- Primary metric: unique faults detected (of 3, natural track) per (method, pool, size), with the
  mean and a bootstrap or exact-combinatorial confidence interval given the small n.
- Secondary: Spearman ρ of each method's own raw score vs. detection count, per cell — as already
  computed for the 3-fault pilot, but computed fresh on the validation/confirmatory pools, never
  reusing the development-tier correlation numbers as if they were new evidence.
- Explicitly forbidden: declaring a winner from the confirmatory pool's single run per cell without
  the ≥3-repeat protocol in §5; reporting a correlation from a cell where the outcome variable is
  constant (must be reported as undefined, per `detected_B1`'s precedent); adjusting any formula
  after seeing confirmatory-pool results and then re-reporting on the same pool as if still
  confirmatory (a changed formula requires a NEW confirmatory pool).

## 8. Computational cost budgeting

Per the real sprint's measured costs (`real_fault_detection_sprint/reports/RANKING_COMPARISON_REPORT.md`
§5, `REAL_FAULT_DETECTION_RESULTS.md` §Runtime): ensemble generation ≈70-150s each (dominated by
`provengo`'s own serialization, not the ranking function), full natural-track replay ≈13.5 min for
~22 ensembles (~37s/ensemble). With 10 methods × 3 pools × 2 sizes × 3 repeats × 3 faults checked
= 540 replay-fault checks at this granularity, **budget ≈5.5-6 hours of SUT replay wall-clock time
alone**, excluding ensemble generation (≈2 more hours at 10×3×2×3=180 generations × ~90s). This
is explicitly NOT a 3-hour-sprint-scale experiment — it requires its own dedicated time allocation,
stated here so the next planning conversation with the advisor has a real cost estimate, not an
implicit assumption that it fits in an afternoon.
