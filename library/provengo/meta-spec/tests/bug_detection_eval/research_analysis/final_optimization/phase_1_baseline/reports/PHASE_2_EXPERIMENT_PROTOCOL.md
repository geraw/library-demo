# Phase 2 Experiment Protocol (specification only — not run this phase)

## Which should come first: State Features, CTD, or Ranking Function?

**Recommendation: Ranking Function, not State Features or CTD.**

Rationale: the State Feature dimension (A/B/C) has now been tested twice (Phase 4 development,
Phase 5 independent) and produced a clean, confirmed null result at ensemble size 5 under the one
ranking function tested. Pushing further on state features without first knowing whether a
*different* ranking function would even expose their differences risks spending the next
experimental budget on a dimension that may be capped by the formula, not the features — exactly
the H3 question ("does the effect depend on the ranking formula?") that Phase 5 left
INCONCLUSIVE on only 3 pools. CTD is already confirmed independent and fixed; there is no open
question about it that blocks anything else. Ranking function is the dimension with the most
unexplored surface (6 of 8 functions have zero fault-detection evidence) and the one whose answer
would change how to interpret a repeat of the feature comparison.

## Research question

Does the A-vs-B-vs-C null result (Phase 5, `mink5`, n=8) hold under a ranking function with a
genuinely different mathematical treatment of feature information — specifically one of the
other 6 untested functions, chosen for structural distinctness rather than the `hy3ProfileALog`
pick (which, this phase confirms, happened to select identically to `mink5` on the 3 pools
tested, making it a weak cross-check in retrospect)?

## Hypothesis

H3 (carried from Phase 5): the relative performance of Feature configurations A/B/C depends on
the Ranking formula. Currently INCONCLUSIVE. A function that weights features very differently
from MIN-k's hard-redundancy-cap (e.g. `iw2ProfileBRankingFunction`'s binary-presence, 0.7/0.3
weighting) is a stronger test of H3 than `hy3ProfileALog` turned out to be, precisely because
Phase 2's audit already found `iw2ProfileB` tends toward different selection behavior from the
MIN-k family on at least some corpora.

## Candidate configurations

- Ranking functions: `iw2ProfileBRankingFunction` (binary presence, different weighting ratio)
  as the primary pick for this reason; `mink2RankingFunction` (same family as `mink5` but
  different k, cheaper structural contrast) as a secondary option if budget allows a second run.
- Feature configs: reuse the frozen A/B/C definitions unchanged — do not re-tune them.
- Ensemble size: 5 (the only size with any existing fault-detection baseline to compare against).

## Development vs validation data

- Use Phase 4's 3 pools and Phase 5's 8 pools, reused read-only, purely to validate that the new
  ranking function's reimplementation matches the real CLI (as Phase 4/5 did for `mink5` and
  `hy3ProfileALog`) — this is formula-validation, not outcome-tuning, and costs no new SUT replay.
- Generate fresh pools for the actual comparison (do not reuse Phase 5's 8 pools as if they were
  independent a second time under a new formula — that would make this phase's result
  non-independent of Phase 5's own null finding on those same traces).

## Controlled variables

Ensemble size (5), CTD definition/weighting (fixed, confirmed independent), tie-breaking policy
(the same neutral deterministic rule), fault inventory (the same frozen 10), replay/oracle
semantics (unchanged adapters).

## Independent variable

Ranking function (the one new function chosen) × Feature configuration (A/B/C).

## Primary metric

Distinct validated faults detected per selected ensemble (same definition, same 10-fault
inventory).

## Secondary metrics

Selection divergence from `mink5`'s choice on the same pools (does a structurally different
function pick different ensembles more often than `hy3ProfileALog`'s 0/8 did?); score
discrimination/tie-count; applicability-adjusted rate, reported separately per the standing rule.

## Experimental budget

Given the confirmed ~90-150s/evaluation replay cost: a design of **5 fresh pools × 3 approaches
× 1 new ranking function = 15 evaluations ≈ 25-40 minutes of real replay** is a reasonable
first step — smaller than Phase 5's 8-pool run, deliberately, since this is a targeted
formula-dependence check, not a full independent replication. Expand to 8 pools only if the
5-pool result disagrees with Phase 5's null (i.e., if it looks like H3 might actually be true),
per the standing "small real result beats a large unfinished one" principle this program has
followed throughout.

## Stopping criteria

- If the new function's A/B/C result is also a null (matches Phase 5): report as further evidence
  against H1 under a second, genuinely distinct formula — strengthens the "state features aren't
  the bottleneck at size 5" conclusion considerably.
- If the new function's A/B/C result diverges meaningfully from the null: this is the first real
  evidence for H3, and should trigger expansion to more pools before any claim, not an immediate
  conclusion from n=5.
- Do not run a third ranking function in the same session "just to be sure" without first writing
  up whichever of the two outcomes above occurred — this program's own repeated-seed stability
  work showed that un-time-boxed exploration is how incomplete reporting happens (as it did for
  Phase 5 itself this time).

## Statistical analysis plan (frozen now, before any outcome)

Pools remain the paired unit of analysis. Report win/tie/loss counts and mean paired difference,
exactly as Phase 4/5 did. Do not claim significance from n=5; label PRELIMINARY regardless of
direction. If expanded to n=8, re-apply the same non-significance-claiming discipline unless a
specific, pre-stated test is justified by that point.
