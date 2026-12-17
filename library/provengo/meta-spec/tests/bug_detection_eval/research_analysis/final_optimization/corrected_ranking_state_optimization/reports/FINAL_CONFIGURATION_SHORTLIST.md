# Final Configuration Shortlist

## Headline outcome of this corrected campaign
**The frozen baseline is retained, unchanged: `hy3ProfileALogRankingFunction`, 26-unit CTD, 50/50
State/CTD, ensemble size 5, deterministic tie-break.** No configuration in this corrected campaign
clears a defensible bar for replacing it. This is a direct, honest consequence of Phase 1's
integration audit: the overnight campaign's one near-significant lead (the Phase-9 5-feature
re-test, p≈0.219) turned out to measure a different formula, and the correctly-integrated version
of the same idea is a clean 0/12 null (`CORRECTED_STATE_ABLATION.md`).

## Ranked real leads from this corrected campaign
| Candidate | Status | Evidence |
|---|---|---|
| `complementaryStateCtdRankingFunction` (Phase 6, new) | **Most promising, n too small to act on** | 2 real replay-confirmed wins (strict supersets, gaining B3 and B3+F1), 0 losses, out of 12 pools — but only 2 non-tied data points |
| `mink3RankingFunction` vs. Production | **Real, cleaner-than-hy3 edge, not significant** | 4W/7T/1L, p≈0.375 |
| `mink3RankingFunction` vs. `hy3ProfileALog` | **Real, one-sided, n too small** | 2W/10T/0L |
| Properly-integrated Phase-9 5-feature extension | **Settled null** | 0/12 pools change selection once correctly integrated into the real formula |
| Individual intra-pair State weighting | **Settled null** (re-verified sound) | 0/12 pools change selection under any tested split |
| State/CTD ratio (25%-100% State) | **Settled null** (re-verified sound) | Flat; only the CTD-only extreme (0% State) changes selection, for a specific, now-understood mechanistic reason (`CTD_RARE_FAULT_ANALYSIS.md`) |

## Why no change is recommended yet
Every real lead above rests on a very small number of non-tied pools (1-5), on a pool population
whose independence caveat (`SAMPLING_INDEPENDENCE_ANALYSIS.md`) further weakens any count-based
significance claim. Per this campaign's own standing discipline: a non-significant result is not
evidence of equivalence, and a small real lead is not evidence of superiority. Nothing here
justifies touching the frozen baseline.

## What should happen next, ranked
1. **Confirm or discard the new candidate formula** (`complementaryStateCtdRankingFunction`) on a
   genuinely fresh, independently-seeded pool population — see `INDEPENDENT_VALIDATION_PROTOCOL.md`.
   This is the single most information-dense next step: it is the only lead in this corrected
   campaign that is both mechanistically well-motivated (Phase 1/3/6's causal chain) and already
   real-replay-confirmed on its first 2 test cases.
2. Sweep the new candidate's weight split (0.5/0.3/0.2 was a single point) at the selection-screening
   level before committing more replay budget to any one split.
3. Investigate routing state detection through the validated REST-reconstruction logic
   (`STATE_OBSERVABILITY_VALIDATION.md`) to remove the missing-marker disadvantage identified in
   `CTD_RARE_FAULT_ANALYSIS.md` at its source, rather than working around it with a new formula —
   a larger, more invasive change (it would alter what every real ranking function observes), not
   attempted in this campaign, but the most structurally complete fix of the root cause.
3. A dedicated `mink3` vs. Production confirmatory comparison, if resources allow a second
   confirmatory track alongside item 1.
4. Resolve C2 — still blocked on the user's discussion with Gera/Yehoshua; not something this
   campaign can move on its own.

## What this campaign explicitly does not claim
No global optimum. No proven superiority of any configuration, including the new candidate formula.
The single biggest finding of this entire corrected campaign is methodological, not a performance
result: three prior phases (6, 9, and the overnight campaign) were unknowingly testing a parallel
research formula instead of the real production ranking function, and every number derived from
that formula needed re-interpretation, not blind trust.
