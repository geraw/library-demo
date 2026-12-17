# New Ranking Function Proposals

Branch `parameter-coverage-redesign`, HEAD `b1bf56f`, unchanged. **None of the existing seven
functions or the production baseline was modified anywhere in this task.** Every proposal below
is a new, separate candidate. Where a proposal's intuition is supported by a real offline
recomputation against the 132 pilot candidates (`research_analysis/scripts/counterfactuals.py`,
`counterfactual_results.json`), that evidence is cited explicitly and labeled as exploratory,
same-data re-analysis — **not** independent validation, per Task D/Task 10's explicit
instruction. No proposal below has been tested on held-out data.

## Real, measured finding that motivates several proposals

Offline recomputation on the same 132 candidates found that a **dead-simple, uncapped sum of
per-state-feature trace-repetition counts** (no CTD term at all, no importance weighting, no
cap) achieves **Spearman ρ=0.557 against total faults detected** (0.398 vs F1, 0.455 vs F6) —
higher than any of the 8 existing functions' *best* single-cell correlation (0.563, achieved by
`mink5` only in one of four cells) when measured the same way across the pooled 132 candidates,
and achieved by a formula an order of magnitude simpler than `hy2`/`hy3`. **This is an
exploratory re-analysis finding on the same data the pilot already collected, not a new,
independently-validated result** — it directly motivates Proposal B1 below, disclosed with this
exact caveat.

## A. MIN-based coverage

### A1 — `minAllCategoriesRankingFunction`
```
score = 100 · ( 0.5 · min_i∈{1..5}[ I(feature_i hit) ] · (any-deficiency penalty) + 0.5 · ctd )
```
Concretely: `state_term = 0` if *any* of the 5 features is missing, else `1` — an all-or-nothing
gate, not a fraction. **Intuition**: the existing MIN-k family already rewards *repetition* of a
feature across multiple traces; this proposes rewarding *simultaneous breadth* instead — an
ensemble only gets full state credit if every feature is reached by *something* in it, with zero
partial credit for reaching 4 of 5. **Weakness addressed**: presence-based scoring (`ws1Balanced`/
production) gives almost-full credit once 4-5 of 5 features are reached, which is nearly always
(97.7-100% per feature, `STATE_FEATURES_ANALYSIS.md`) — an all-or-nothing gate would at least
penalize the rare (1-3/132) candidates that miss one. **Likely failure mode**: given how rare a
miss is, this would behave almost identically to the existing presence function in 128+/132 cases
— a real risk that this "improvement" is itself invisible at these ensemble sizes, which is itself
useful information, not a reason to skip testing it. **How to test**: recompute on the same 132
candidates offline first (cheap, no new SUT calls) to check whether it actually produces different
rankings before any live evaluation.

## B. Repetition-sensitive coverage

### B1 — `repetitionSumStateRankingFunction` (directly evidence-motivated, see above)
```
score = 100 · ( 0.5 · (Σ_i count_i) / (5 · ensemble_size) + 0.5 · ctd )
```
where `count_i` is the number of traces in the ensemble reaching state feature `i` (no cap,
unlike `mink2/3/5`), normalized by `5 · ensemble_size` (the maximum possible sum) to stay in
[0,1]. **Intuition**: don't cap repetition credit at a fixed k at all — reward every additional
trace that reaches a feature, linearly, forever. This is `hy2ProfileBLinearRankingFunction`
*without* the subjective importance weights (Profile B), isolating whether the importance
profile was pulling its own weight or whether plain uncapped frequency does the work.
**Weakness addressed**: `mink5`'s own documented ceiling (its k=5 cap cannot discriminate below
ensemble size 5); an uncapped sum never hits a ceiling at any ensemble size. **Evidence**: the
0.557 correlation above is for *exactly this formula's state term alone* (no CTD half was even
included in that number) — adding the CTD half per the formula here is proposed but not yet
measured. **Possible failure mode**: unbounded repetition credit could let one feature's trace
count dominate the score if features have very different natural frequencies — worth checking
feature-by-feature contribution before trusting the aggregate. **How to test**: same offline
recomputation methodology, then (if still promising) a live replay pilot on **held-out** pools
never used to develop this formula.

## C. Weighted coverage (by business-rule complexity, not popularity)

### C1 — `complexityWeightedStateRankingFunction`
```
score = 100 · ( 0.5 · Σ_i w_i·I(feature_i hit) / Σ_i w_i + 0.5 · ctd ),  w = {1,1,1,2,2}
```
Weights assigned **not** from a subjective importance judgment (as `PILOT_PROFILE_A/B` already
are, explicitly, per their own code comments) but from a concrete, disclosed rule: `+1` for a
simple pairwise-concurrency feature (`BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`,
`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`), `+2` for a feature whose business meaning requires relating
*two different* entities of the *same* type simultaneously to *one* user
(`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) or a confirmed real fault precondition. **This still
encodes a judgment call** (what counts as "more complex") — disclosed as such, not claimed
objective. **Weakness addressed**: `iw2ProfileB`'s own weights are explicitly flagged in
`ensemble-code.js` as "subjective... not empirically validated" — this proposal at least ties the
weighting rule to a stated, falsifiable criterion instead of an unexplained profile. **Failure
mode**: a wrong complexity assignment could systematically *hurt* detection if the "more complex"
feature turns out not to matter more. **How to test**: compare its correlation against `iw2ProfileB`'s on the
same 132 candidates first (cheap check of whether the *reasoned* weights beat the *subjective*
ones at all before any new SUT work).

## D. Interaction-aware ranking

### D1 — `stateCtdInteractionRankingFunction`
```
score = 100 · ( 0.4 · state + 0.4 · ctd + 0.2 · I(state AND a non-saturated CTD unit both hit by the SAME trace) )
```
**Intuition**: today's 50/50 blend rewards state and CTD coverage *independently* — a candidate
can max out both without ever having a single trace that does both at once. This proposal gives
explicit bonus credit for a trace that *simultaneously* satisfies a state condition and a
genuinely discriminating (non-saturated) CTD unit — directly targeting the kind of compound,
multi-dimensional scenario the 12 doctoral faults actually depend on (every validated fault
requires a specific *combination* of entity relationships, not an isolated feature).
**Weakness addressed**: presence-only, independent-dimension scoring cannot distinguish "two
separate traces each doing one simple thing" from "one trace doing both things together," even
though the latter is structurally closer to what a real multi-step fault needs. **Failure mode**:
defining "same trace" co-occurrence requires per-trace tracking (already available via
`pilotObservationRecord`'s per-trace machinery, not a new mechanism) but the *cutoff* for which
CTD units count is itself a judgment call, disclosed here as the non-saturated six identified in
`CTD_FEATURES_ANALYSIS.md` specifically (fault-motivated, flagged, not claimed general-purpose).
**How to test**: offline recomputation first, exactly as above.

## E. Hybrid ranking

### E1 — `hybridDiversityRepetitionInteractionRankingFunction`
```
score = 100 · ( 0.3 · state_presence + 0.3 · repetitionSum_state + 0.2 · ctd_nonsaturated_fraction + 0.2 · interaction_bonus )
```
Combines B1 (repetition), the non-saturated-CTD finding from `CTD_FEATURES_ANALYSIS.md`, and D1's
interaction bonus into one formula, explicitly as a hypothesis-generation exercise, not a
considered final design — intentionally the most speculative of the five, included because the
task asked for a hybrid family and because its components were each independently motivated by
real findings above, not because this specific combination has been tested at all (it has not;
offline recomputation of this exact formula was not performed in this pass — flagged as a gap).

## F. Adaptive ranking

### F1 — `sizeAdaptiveMinKRankingFunction`
```
k = min(ensemble_size, 5);  score = 100 · ( 0.5 · minK(k) + 0.5 · ctd )
```
**Intuition**: directly resolves `mink5`'s own documented ceiling effect (its doc comment:
"below size 5 the k=5 threshold cannot saturate... degrades toward plain per-feature frequency")
by letting k track the ensemble's own size instead of a fixed constant — at size 3, this behaves
like `mink3`; at size 5 or above, like `mink5`. **Weakness addressed**: a single fixed-k formula
is either too loose (small k wastes repetition credit at large sizes) or too strict (large k
never saturates at small sizes) — this proposal removes the need to pick one k for every size.
**Failure mode**: this is the most mechanically safe proposal (it degrades gracefully to existing,
already-evaluated behavior at the two sizes already tested) but has not itself been scored on any
candidate in this pass — flagged as not yet computed, a one-line addition to
`counterfactuals.py` for a future pass, not done here to avoid any appearance of cherry-picking
results after the fact.

## What was NOT done, and why

**No proposal above was scored against live fault-detection outcomes beyond the exploratory
`counterfactual_results.json` numbers already disclosed for B1's state term.** Per Task 10's
explicit restriction, none of these formulas were tuned against the final B1/F1/F6 results with
the intent of then claiming they generalize — B1's correlation number is reported as what it is
(a re-analysis of already-collected data), and every other proposal is reported as an untested
hypothesis, exactly per the distinction the task requires.
