# New Ranking Research Proposals

**Research hypotheses, not implementations.** No formula below has been added to
`ensemble-code.js` or any production file. Six of these build directly on
`research_analysis/NEW_RANKING_FUNCTION_PROPOSALS.md`'s own A-F catalog (summarized, not
duplicated in full — read that file for complete derivations); three are new to this audit,
filling gaps the brief's category list asks for that the existing catalog did not cover
(diversity-aware ensemble selection, explicit complementarity between traces, and a direct
tie-breaking fix motivated by `RANKING_IMPLEMENTATION_AUDIT.md` Finding 1).

## Carried over from `NEW_RANKING_FUNCTION_PROPOSALS.md` (summarized; see that file for full detail)

| Proposal | Category | Core idea | Evidence status |
|---|---|---|---|
| A1 `minAllCategoriesRankingFunction` | Rare/all-or-nothing state weighting | Zero state credit unless every feature is hit (not a fraction) | HYPOTHESIS — likely invisible at current saturation (97.7-100% per feature), useful mainly as a diagnostic |
| B1 `repetitionSumStateRankingFunction` | Repetition-sensitive | Uncapped linear sum of per-feature trace counts, no importance weights | **PRELIMINARY** — its state term alone achieved ρ=0.557 vs. total faults detected on the same 132 candidates, exceeding any of the 8 existing functions' best single-cell correlation (0.563, achieved only by `mink5` in 1 of 4 cells); explicitly disclosed by its authors as same-data re-analysis, not independent validation |
| C1 `complexityWeightedStateRankingFunction` | Rare/important-state weighting (principled, not subjective) | Weights `{1,1,1,2,2}` by a disclosed complexity rule, not an unexplained profile | HYPOTHESIS — not yet scored |
| D1 `stateCtdInteractionRankingFunction` | Interaction-aware | Bonus credit when a state condition and a non-saturated CTD unit co-occur in the SAME trace | HYPOTHESIS — the only existing proposal addressing the "no function models interactions" gap found in `RANKING_IMPLEMENTATION_AUDIT.md` |
| E1 `hybridDiversityRepetitionInteractionRankingFunction` | Hybrid | Combines B1+interaction+non-saturated-CTD fraction | HYPOTHESIS, most speculative, explicitly disclosed as such by its own authors |
| F1 `sizeAdaptiveMinKRankingFunction` | Adaptive | `k = min(ensemble_size, 5)`, resolving `mink5`'s documented ceiling effect below size 5 | HYPOTHESIS — mechanically safest (degrades to already-tested behavior), not yet scored |

## New to this audit

### G1 — `tieBreakingDiversityRankingFunction` (directly motivated by `RANKING_IMPLEMENTATION_AUDIT.md` Finding 1)

```
primary_score = combinedCoverageFunctionV3(ensemble)   // unchanged formula
tiebreak_score = repetitionSumStateRankingFunction(ensemble)   // or any frequency-sensitive term
final_score = primary_score + epsilon * tiebreak_score,  epsilon small enough that
              final_score's rank order matches primary_score's whenever primary_score differs,
              and only falls back to tiebreak_score's rank order among exact ties.
```

**Problem addressed**: Finding 1 showed the production function and its exact twin
`ws1Balanced` select *different* ensembles among score-ties, with a real, observed difference in
actual fault detection (F6 caught vs. missed) on the one sprint run available. A presence-only
score that saturates will produce many ties; **which tied candidate is returned is currently
decided by the genetic optimizer's internal tie-breaking/random state, not by any researcher
choice** — this proposal makes tie-breaking an explicit, disclosed secondary criterion instead of
an implicit side-effect of search randomness. **Why existing functions fail to address this**: none
of the 8 existing functions has a tie-breaking mechanism at all; ties are resolved entirely outside
the ranking function, by the optimizer. **Mathematical intuition**: lexicographic ordering
(primary first, secondary only among exact primary ties) via a sufficiently small epsilon.
**Disadvantage**: choosing epsilon small enough to never override the primary ordering, yet large
enough to matter among near-floating-point-identical ties, requires care; an epsilon too large
silently changes the primary function's own behavior, defeating the point. **How to validate**:
first confirm, offline, that this does NOT change `combinedCoverageFunctionV3`'s ranking on any of
the 132 existing candidates except among already-exact ties; only then test whether it changes
which ensemble a live `provengo ensemble` run selects, before any fault-detection claim.

### G2 — `complementarityEnsembleRankingFunction` (diversity-aware ensemble selection)

```
score = 100 · ( 0.5 · state + 0.5 · ctd ) − penalty · redundancyWithinEnsemble(ensemble)
redundancyWithinEnsemble = average pairwise trace-level feature-set overlap (Jaccard) among the
  ensemble's own traces — high when every trace in the ensemble hits the same features, low when
  traces complement each other.
```

**Problem addressed**: none of the 8 existing functions considers whether the traces *within* one
candidate ensemble are complementary or redundant with *each other* — they only measure the
ensemble's union against the universe. Two ensembles with identical union coverage can differ
enormously in how much each individual trace contributes (one ensemble might have 1 trace doing
all the work and 4 redundant copies; another might have 5 traces each contributing uniquely).
**Why existing functions fail to address this**: presence-only (Set-union) scoring is, by
construction, blind to within-ensemble redundancy; `mink2/3/5` reward *repeating* a feature across
traces, the opposite of what this proposal rewards (de-emphasizing redundant traces). **Mathematical
intuition**: a diversity/complementarity penalty, analogous to combinatorial-coverage set-cover
objectives. **Disadvantage**: actively trades off against the MIN-k family's own rationale
(repetition can be a deliberate feature, e.g. to survive a single flaky trace) — this proposal
is explicitly the opposite philosophy, disclosed as such, not presented as strictly better.
**How to validate**: offline recomputation on the 132 existing candidates first (cheap), checking
whether it produces meaningfully different rankings from the presence-only baseline before any
live test.

### G3 — `nonSaturatedUnitsOnlyRankingFunction` (CTD-focused, evidence-targeted)

```
score = 100 · ( 0.5 · state + 0.5 · (hit ∩ NON_SATURATED_CTD_UNITS).size / NON_SATURATED_CTD_UNITS.size )
NON_SATURATED_CTD_UNITS = the 6 units identified in CTD_FEATURES_ANALYSIS.md as ever varying
  across the 132-candidate corpus (all DELETED-class).
```

**Problem addressed**: `CTD_FEATURES_ANALYSIS.md` found the current 26-unit CTD term behaves like
a 4-5-unit metric wearing a 26-unit label, since 20 units are always hit. This proposal makes that
explicit by scoring only the units already shown to discriminate, rather than diluting the CTD
term's variance across 20 constant units. **Why existing functions fail to address this**: every
existing function (including the 7 research candidates) uses the full, undifferentiated
26-unit CTD fraction. **Disadvantage**: this is **evidence-targeted to one specific corpus**
(the 132-candidate 3-fault pilot) — the 6 "non-saturated" units were identified there, and might
not be the same 6 on a structurally different pool; using them without re-verifying on fresh,
independent data risks exactly the overfitting-to-the-corpus failure mode the brief warns against
(`EXPERIMENTAL_EVIDENCE_ANALYSIS.md` §7). **How to validate**: re-identify the non-saturated unit
set on a FRESH, independent pool first; only use the fixed 6-unit list above as a starting
hypothesis, never as a settled fact.

## Explicitly not proposed

A function that re-weights the two existing importance profiles (`PILOT_PROFILE_A`/`B`) using
fault-detection data from the 3-fault pilot was considered and **rejected as a proposal** here,
because it would be tuning a formula's weights against the same data later used to claim it
detects faults better — exactly the methodological error `NEXT_EXPERIMENT_PROTOCOL.md` and the
brief's Task 10 explicitly warn against. If pursued, it must use a held-out validation split,
never the development corpus, from the start.
