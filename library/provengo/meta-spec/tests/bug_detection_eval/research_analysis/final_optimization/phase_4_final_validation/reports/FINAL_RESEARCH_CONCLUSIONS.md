# Final Research Conclusions — End of the Final Optimization Campaign (Phases 1–4)

## Recommended configuration

**Ranking function:** `hy3ProfileALogRankingFunction` (unmodified, in `ensemble-code.js`)
**State features:** Approach A — original five
**CTD:** full original 26-unit CTD, 50/50 state/CTD weight (native)
**Tie-breaking:** deterministic (lowest lexicographic trace-index tuple among exact ties)
**Ensemble size:** 5 (primary validated size; also holds directionally at size 3; size 10 untested — see below)

Requires **zero code change** — already present, unmodified, in the existing codebase.

**Runner-up (acceptable alternative, practically equivalent):** `hy2ProfileBLinearRankingFunction`, same structure, 60/40 weight.

## Confidence labels for every major claim

| Claim | Label |
|---|---|
| `hy3ProfileALog` never lost to production or random across 10 independent pools | CONFIRMED (observed fact) |
| That zero-loss pattern is statistically significant | NOT SUPPORTED (p=0.125 and p=0.0625, both >0.05) |
| Winner and runner-up are practically equivalent | PRELIMINARY (2W/7T/1L, p=0.75) |
| CTD contributes no incremental selection influence between 25–100% state weight | CONFIRMED, reproduced on independent data (both Phase 3 development pools and this phase's fresh pools) |
| `combinedCoverageFunctionV3` ≡ `ws1Balanced` ≡ `iw2ProfileB` (selection-identical) | CONFIRMED across every pool tested in the entire campaign |
| B1 has no exploitable signal for any tested ranking function | CONFIRMED (0/40 detections across all 4 methods, all 10 pools) |
| C1 is not usable in a natural-sampling pipeline | CONFIRMED (40/40 NOT_APPLICABLE) |
| The combined (A+new features) state-feature configuration beats Original | NOT SUPPORTED — null result on 8 independent pools (earlier phase of this campaign); not revisited here, result stands |
| Ensemble size 5 vs 3 ordering is consistent | PRELIMINARY (reproduced on the same 5-pool subset, not an independent size-10 test) |
| REPLAY_ERROR rate on F2/F4 (~15-20%) is a real, recurring engineering gap | CONFIRMED, root cause identified (UnmappedIdError), no safe fix deployed yet |

## What changed across the campaign, honestly

- Phase 1 found 6 of 8 ranking functions had zero fault-detection evidence at all — Phase 2 fixed that gap and found `hy3ProfileALog` outperforming production on development data (6 pools, 3W/3T/0L).
- Phase 3 combined this with state-feature and CTD analysis, landing on the configuration above with a fully specified formula.
- Phase 4 (this report) is the independent validation. The direction held — the winner did not lose to production or random even once on fresh data — but the magnitude is too small to call statistically significant at n=10. **This is the honest outcome, not a failure of the campaign.** A result that replicates in direction without reversing, even without significance, is meaningfully stronger evidence than a result that was never independently tested at all.

## What should NOT be claimed to Gera

- Global optimality — not established, not attempted (the search space was deliberately not exhaustively covered, per every phase's own scope limits).
- Statistical significance of the winner's advantage — the data does not support this at n=10.
- That the new state features (B/C approaches) help — the independent 8-pool test from earlier in this campaign found a clean null, and nothing in Phase 4 revisits or overturns that.
- That CTD is useless — it is not; it just doesn't add incremental value in the 25-100% state-weight range tested, and uniquely caught at least one fault (C3) when used alone on one development pool.

## What CAN be presented with confidence

1. A fully-specified, zero-code-change configuration with a real, replicated (if modest) favorable trend over the current production baseline.
2. A rigorous elimination of 2 of 8 ranking "functions" as redundant bookkeeping rather than independent methods (`ws1Balanced`, `iw2ProfileB`).
3. A concrete, root-caused, previously-undiagnosed bug class (`UnmappedIdError`) affecting ~15-20% of F2/F4 evaluations — a clear, scoped next engineering task.
4. A fully frozen, pre-registered, hash-verified experimental protocol — the methodology itself is presentable as rigorous regardless of the effect size found.

## Recommended next step

A confirmatory study with a materially larger independent pool count (the power note in `STATISTICAL_VALIDATION.md` suggests n=10 is underpowered for an effect this size) is the most direct way to either confirm or retire the winner's apparent edge. Secondary: investigate the `UnmappedIdError` class properly (with more time than this phase's safety-conscious "don't trust an unverified filter" decision allowed) to recover the ~15-20% of F2/F4 evaluations currently lost to REPLAY_ERROR — this would increase the usable sample size for free on already-generated pools, without any new SUT replay.
