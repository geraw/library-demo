# Final State Feature Recommendation

## Per-feature classification (brief section 12: ESSENTIAL / USEFUL / REDUNDANT / HARMFUL / INCONCLUSIVE)

Classifications below are based on **actual real SUT replay fault-detection evidence**
(`PER_FAULT_ABLATION_RESULTS.md`, `LEAVE_ONE_OUT_RESULTS.md`) — not on saturation or correlation
alone, per the user's explicit standing instruction reinforced on resuming this phase. Each
classification cites the specific evidence that earns it, not the feature's saturation level.

| Feature | Classification | Evidence |
|---|---|---|
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | **ESSENTIAL** | Removing it alone causes a real, replay-confirmed fault-detection loss on 3/11 independent pools (F6 twice, F4's applicability once) — the largest individual effect of any of the 5 features, and reproducible across more than one pool. |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | **USEFUL** (leaning essential) | Removing it alone causes a real loss on 1/11 pools (F1). A single occurrence is real (confirmed by actual replay, not noise) but thinner than M's 3/11; necessary alongside M for the M+U pair to fully match the full-five baseline (0/11 loss), but M-alone's sufficiency without U was not directly replay-tested (mask 8 was not promoted to Experiment C). |
| `LOAN_AND_HOLD_SAME_PAIR` | **REDUNDANT, empirically, within this corpus** | Removing it alone: 0/11 fault-detection loss, despite changing the selected ensemble on 2/11 pools — the changed ensemble detects an identical number of faults. Confirmed jointly: removing it together with L and B (mask24, i.e. keeping only M+U) still produces 0/11 loss. |
| `LOAN_BLOCKED` | **REDUNDANT, empirically, within this corpus** | Removing it alone: 0/11 loss, 1/11 selection change. Same joint confirmation as above (absent from mask24, still 0/11 loss). |
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | **REDUNDANT, empirically, within this corpus** | Removing it alone: 0/11 loss, **0/11 selection change** — the single cleanest redundancy signal in the whole ablation (it never even changes which ensemble gets picked, let alone what gets detected). Same joint confirmation. |

No feature is classified HARMFUL (none consistently *worsens* detection when present) or
INCONCLUSIVE (every feature has a clear, replay-backed answer at this phase's achieved sample size).

### Why "REDUNDANT" here satisfies the brief's own bar, not just saturation

The brief (and the user, on resuming this phase) explicitly forbids calling a feature redundant
"merely because it is saturated or because a small experiment found no difference." The redundancy
claim for L, B, and P rests on **two independent experimental designs, both using real SUT replay,
both agreeing**: (1) removing each one individually, one at a time (Experiment A/LOO), and (2)
removing all three of them *simultaneously* while keeping the other two (Experiment C's mask24) —
with zero measurable fault-detection loss in either case, across all 11 development pools, 21 new
real replays. This is triangulated evidence, not a saturation inference and not a single small
experiment.

## Smallest defensible configuration identified

`{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}` — 2 of the original 5 —
reproduces the full five-feature configuration's real fault-detection performance exactly on all 11
development pools tested (0 wins, 11 ties, 0 losses; mean 3.818 either way).

## Final recommendation: **D, with a flagged path to B pending independent confirmation**

Per the brief's section 12, "the original five remain the default unless evidence supports
changing them," and per section 10's explicit anti-overfitting rule, a reduced configuration
identified using the same pools it is evaluated on cannot be called validated on this phase's data
alone.

**Formal answer: D** (retain all five as the operational default) — because the evidence, while
unusually clean and triangulated, is exclusively development-pool evidence (the same 11 pools used
throughout Phases 2-5 of this campaign) and the brief's own decision rule requires non-development
confirmation before an actual configuration change.

**However**, this is not an uninformative "D" — the evidence is strong enough to specifically
recommend **B** (`{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}` only) as
the candidate for the next phase's independent confirmation, rather than leaving the question open.
`INDEPENDENT_CONFIRMATION_PROTOCOL.md` specifies the exact fresh-pool experiment required before
any actual change to the production default. Until that experiment runs, **no feature is removed**
from the live configuration.

## What would change this recommendation

- If the confirmatory fresh-pool experiment (10+ new pools) shows the 2-feature subset is
  non-inferior to the full five: promote to Outcome B for real, and demote L/B/P from the default
  feature set.
- If it shows even one real loss on independent data: the development-pool result does not
  generalize, and the original five should be retained outright (collapse to a clean Outcome D,
  no further ambiguity).
- A true fault-level Shapley decomposition (32×11 = 352 replays) was out of this ablation's budget
  and remains a listed unresolved item — it would strengthen, but is not required for, the
  recommendation above, since the LOO + mask7/mask24 triangulation already converges independently.
