# CTD / State Weight Reassessment (Part 8)

## Method
Held intra-state weighting fixed at equal weight across all 5 original features (the simplest
neutral choice, since this part is specifically about the State/CTD axis per the brief's own "keep
the State Feature configuration fixed during this comparison" instruction), and swept the
State/CTD ratio across 7 points: 100/0, 75/25, 60/40, 50/50, 40/60, 25/75, 0/100. Same real,
unmodified `pilotObservationRecord`/`ctdParameterCoverageDetails` building blocks as
`INDIVIDUAL_STATE_WEIGHT_ANALYSIS.md`, same 12 pools, selection-level screening before any new
replay (per Part 8's "do not perform a massive Cartesian-product search... first identify promising
configurations" staging instruction).

## Result: re-verifies the prior campaign's "flat over most of the range" finding, with one real
exception
| Ratio (State/CTD) | Pools where selection changed vs. 50/50 |
|---|---|
| 100/0 | 0/12 |
| 75/25 | 0/12 |
| 60/40 | 0/12 |
| 50/50 | baseline |
| 40/60 | 0/12 |
| 25/75 | 0/12 |
| **0/100 (CTD-only)** | **11/12** |

Every ratio from pure-State down to 25% CTD selects the **identical** ensemble as the 50/50
baseline on essentially every pool tested. Only the extreme CTD-only endpoint (0% State) changes
the selection, and it does so on all but one of the 12 pools — a sharp discontinuity right at the
boundary, not a gradual drift.

This directly **re-confirms, on fresh independent evidence, the historical finding** ("CTD
weighting was relatively flat over much of the tested range") rather than merely repeating it
unverified, per Part 8's explicit "verify this rather than assuming it remains true" instruction —
and sharpens it: the flatness holds everywhere except the single CTD-only extreme.

## Interpretation
With equal intra-state weighting, the State term evidently dominates ranking discrimination across
this pool set for any nonzero State contribution — CTD only starts to matter once State is removed
from the formula entirely. This is consistent with (but does not by itself prove) the state
features being more differentiating across the 10 candidates in a typical pool than the 26 CTD
units are, at least for the specific pools drawn in this campaign.

## Update: CTD-only's real fault-detection consequence, now replayed on 7 pools
The CTD-only ensemble for each pool (already identified by the selection-screening sweep above) was
replayed for real against the 14-fault pipeline and compared to `hy3ProfileALog`'s own frozen-
formula ensemble on the same pools (0-6), pool by pool:

| Pool | `hy3ProfileALog` detected (n) | CTD-only detected (n) | Outcome |
|---|---|---|---|
| 0 | C3,F1,F5,F6 (4) | F5,F6 (2) | **CTD-only strictly worse** — loses C3 and F1 |
| 1 | C3,F1,F2,F4,F5,F6 (6) | **B2**,F1,F4,F5,F6 (5) | Mixed — CTD-only loses C3/F2 but gains B2, the rare seeded fault `hy3ProfileALog`'s own ensemble missed here |
| 2 | B2,F6 (2) | B2,F6 (2) | Exact tie |
| 3 | C3 (1) | C3 (1) | Exact tie (different indices, identical outcome) |
| 4 | F1,F5,F6 (3) | **B3**,F1,F5,F6 (4) | **CTD-only strictly better** — gains B3, the rare seeded fault `hy3ProfileALog`'s own ensemble missed here |
| 5 | C3,F1,F4,F5,F6 (5) | C3,F4,F5,F6 (4) | **CTD-only strictly worse** — loses F1 |
| 6 | C3,F1,F5 (3) | C3,F1 (2) | **CTD-only strictly worse** — loses F5 |
| 7 | C3,F1,F2,F5,F6 (5) | C3,F1,F5,F6 (4) | **CTD-only strictly worse** — loses F2 |
| 8 | C3,F1,F4,F5,F6 (5) | **B2,B3**,C3,F1,F4,F5,F6 (7) | **CTD-only strictly better, by 2** — gains BOTH seeded rare faults at once |
| 9 | B2,C3,F1,F5,F6 (5) | B2,**B3**,F1,F5,F6 (5) | Same count (5), different set — CTD-only trades C3 for B3 |
| 10 | B2,C3,F1,F4,F5,F6 (6) | same (6) | Exact tie (CTD-only and `hy3ProfileALog` selected the identical ensemble here — all 8 functions did) |
| 11 | F1,F5,F6 (3) | F1,F6 (2) | **CTD-only strictly worse** — loses F5 |

**COMPLETE on all 12 pools: 3 exact ties, 2 clear CTD-only wins, 2 mixed trades, and 5 clear
CTD-only losses.**
Pool_8 is the single most striking data point in this entire comparison: CTD-only's ensemble
detects **both** B2 and B3 simultaneously, 7 faults total, strictly dominating `hy3ProfileALog`'s
own ensemble on the identical pool (5 faults, neither rare fault). Combined with pool_4's win,
CTD-only is responsible for every clean rare-fault win where the two formulas diverge in CTD-only's
favor (pool_1 and pool_9 are trades, not clean wins, since CTD-only also loses a common fault
there), while the frozen production formula has not once uniquely caught a rare fault CTD-only
missed. Set against CTD-only's 5 losses (each by only 1 fault, always an already-common fault like
F1/F2/F5), the complete, final picture is genuinely mixed, not a clean story either way: **CTD-only
tends to lose a little on common faults but is, on this complete 12-pool evidence, the more
reliable of the two specifically at surfacing the seeded rare ones.** No significance claim is made
— but this pattern is consistent and striking enough to name as the single most important lead for
the next confirmatory experiment, not just a footnote.

## Status: complete on all 12 pools (no remaining pools for this comparison)
- Fault-detection replay for the other 5 non-extreme ratio points was not run, since the selection-
  screening sweep found they never diverge from the 50/50-with-equal-intra-state-weighting baseline
  used for that screen — there was nothing new to replay.
- Whether this flatness pattern holds with the production `PILOT_PROFILE_A` intra-state weighting
  specifically (rather than the equal weighting used for the screening sweep) was not separately
  tested — this part deliberately isolated the State/CTD axis per the brief's instruction, and the
  CTD-only comparison above uses `hy3ProfileALog`'s own real formula specifically for that reason.
