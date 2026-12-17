# Ranking Function × State Feature Interaction (brief section 10)

## Status: deferred this phase, disclosed explicitly — not attempted-and-abandoned

This phase's replay budget was consumed by the primary 7-function comparison (sections 8-9),
which was prioritized because it was the larger unknown identified by Phase 1 (6 of 8 functions
had zero fault-detection evidence at all before this phase) and because it was a prerequisite for
interpreting any future feature-interaction result correctly (see below). No new attempt at the
full A/B/C × 7-function matrix was started and cut off mid-way; it was not started at all, and
that is stated here rather than implied by omission.

## What feature-interaction evidence exists

Only Phase 4/5's own result, for `mink5RankingFunction` alone: a clean null across both the 3
development pools and the 8 independent pools (Combined vs. Original: 0 wins / 8 ties / 0 losses,
means 3.75 vs. 3.75; New-only vs. Original: noise-level). That evidence is **not re-derived or
re-claimed by this phase** — it belongs to Phase 4/5 and is cited, not repeated.

## Why this phase's own finding changes how that null should be read

Phase 1 and Phase 4/5 ran the A/B/C feature comparison under a single ranking function, `mink5`.
This phase's own `RANKING_FUNCTION_MATHEMATICAL_ANALYSIS.md` and
`TIE_BREAKING_SENSITIVITY.md` establish that `mink5` belongs to the **least-saturated** function
family (0.8% of the size-5 search space tied on average) — i.e. it is already the function most
likely to be *sensitive* to small differences in available information, including a changed
feature set. If even the least-saturated function showed no state-feature effect, that is
somewhat stronger evidence against H1 (new features help) than if a heavily-saturated function
like the union family had been used instead — a saturated function's state term might simply
never move enough to reveal a feature-set difference, regardless of whether the features
themselves carry information.

This reasoning is presented as **HYPOTHESIS-level interpretive context**, not as a finding this
phase ran an experiment to confirm. It is the basis for Priority 2 in
`PHASE_3_STATE_OPTIMIZATION_PROTOCOL.md`: testing A/B/C specifically under `hy2ProfileBLinear` (the
most independent non-baseline function, confirmed by the original robustness pilot across 4 pools
and 3 sizes) would test the *complementary* case — a function that is NOT already known to behave
like `mink5`, strengthening or weakening the null from a genuinely different angle rather than
repeating the same test.

## Do not over-read the absence of new data

Per the brief's explicit instruction: **"Do not interpret Phase 5's null result as proof that new
Features are universally useless."** This phase adds no new evidence either way on H1/H2 — it
only narrows *why* the existing null might generalize or might not, and names the specific next
test that would tell.
