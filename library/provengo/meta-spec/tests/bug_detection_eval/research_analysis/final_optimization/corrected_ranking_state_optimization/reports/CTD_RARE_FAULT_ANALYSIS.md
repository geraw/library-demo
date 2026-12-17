# Why CTD-only Detected Rare Faults More Effectively (Phase 7)

## Method
This phase is data analysis of already-collected real evidence (overnight campaign's
`CTD_STATE_INTERACTION.md`, `B2_B3_SAMPLING_ANALYSIS.md`, and Stage 3.7's observability findings),
not new replay — the needed evidence already exists, and this phase's own instruction allows
investigating the mechanism directly without necessarily requiring fresh data if the existing
evidence already supports a specific causal answer.

## The mechanism: the missing-marker disadvantage, not a general "CTD is behaviorally diverse"
story

**Established facts, all already real and verified (not assumed):**
1. Generated B2/B3 candidates are pure-REST; they carry no native Provengo marker events
   (`B2_B3_SAMPLING_ANALYSIS.md`, confirmed structurally in Stage 3.7).
2. The real `pilotStateFeaturesHitByTrace` (every non-CTD-only ranking function's state source) is
   purely marker-based (`RANKING_INTEGRATION_AUDIT.md`). Therefore every generated B2/B3 trace
   scores exactly 0 on all 5 original state features' presence, **regardless of the real fault
   content it carries** — not because the state is genuinely absent, but because the detector
   cannot see it in this trace format.
3. The State/CTD ratio sweep (`CTD_STATE_INTERACTION.md`, re-verified sound in
   `RANKING_INTEGRATION_AUDIT.md`'s Phase-5 check) found selection is **flat from 100% down to 25%
   CTD weight** — any nonzero State weight in that range still dominates selection on these pools.
   **Only at 0% State weight (CTD-only) does the marker blindness toward generated traces stop
   mattering**, because CTD scoring reads raw REST request/response data directly
   (`ctdParameterCoverageDetails`), never markers.
4. CTD-only's real replay results (`CTD_STATE_INTERACTION.md`): its only 2 clean wins and both
   mixed trades, out of 12 pools, are **exactly** the pools where a rare, generated fault (B2 and/or
   B3) was gained — never a case where CTD-only uniquely found a *common*, non-seeded fault any
   other formula missed. Its 5 losses are all on common faults, by exactly 1 each.

## Which of Phase 7's candidate explanations this supports
- **"The missing-marker disadvantage of generated traces"** — **primary, well-evidenced
  explanation.** Every non-CTD-only formula structurally undervalues the State contribution of a
  generated trace to zero; CTD-only is the only tested configuration immune to this, and its wins
  line up exactly with where that immunity matters (rare, generated faults) and nowhere else.
- **"Genuine CTD behavioral diversity"** — plausible secondary contributor to *which* non-rare-fault
  ensemble CTD-only ends up picking when the rare-fault candidate isn't the deciding factor, but not
  separately isolated in this phase (would need a comparison on pools with zero generated
  candidates at all, which this campaign's current pool population does not have — all 12 overnight
  pools are drawn from the same B2/B3-seeded population). Not ruled in or out definitively.
- **"Specific CTD units"**, **"Ranking Function aggregation"**, **"Complementarity between selected
  Traces"** — not separately tested; the marker-blindness explanation already accounts for the
  observed pattern without needing these, so they were not pursued further within this phase's
  scope.

## Why CTD-only also loses common faults
Losing a common fault by exactly 1, consistently, is the flip side of the same mechanism: CTD-only
ignores the State term entirely, so on pools where the rare-fault candidate isn't competitive or
isn't present in a way that matters for that pool's outcome, it is simply a worse, State-blind
selector than a formula that correctly rewards common-fault-relevant state coverage — it has no
compensating advantage there, only the cost of giving up State information altogether.

## Consequence
This is not evidence that CTD-only is "secretly the best formula" — it is evidence of a **specific,
mechanistic, disclosed flaw in how the current generated-candidate population interacts with every
marker-dependent formula**, including the frozen baseline. The two real remedies, both already
named as open items rather than implemented here:
1. Route the ranking functions' state detection through the validated REST-reconstruction logic
   (`STATE_OBSERVABILITY_VALIDATION.md`'s Approach A) instead of the marker-only detector — this
   would let every formula, not just CTD-only, see a generated trace's true state content, removing
   the asymmetry rather than exploiting it.
2. Approach B (guided native generation) if ever made feasible — see
   `STATE_OBSERVABILITY_VALIDATION.md`.
Neither is implemented in this phase (both would change how the real ranking functions observe
state, which this campaign's discipline requires surfacing explicitly rather than doing quietly).
