# CTD-Weight Sensitivity Validation (Secondary, Explicitly Non-Redefining)

Scope per frozen config: winner (`hy3ProfileALog`) only, Approach A only, predefined subset = fresh pools 0–4 (chosen before generation), state weight in {25%, 100%} — 50% (native) is the frozen primary winner and is reused from the primary comparison, not rerun.

**This track must not and does not redefine the winner.** 50/50 remains frozen regardless of this result, per the brief's own instruction.

## Result

At both 25% and 100% state weight, the selected ensemble is **identical** to each other on all 5 pools tested, and both weight settings' detected-fault sets are identical to each other on every pool:

| Pool | Indices (25% & 100%, identical) | Detected (25% & 100%, identical) |
|---|---|---|
| p4_pool_0 | [1,2,3,5,7] | C3, F1, F4, F5, F6 |
| p4_pool_1 | [0,1,2,6,8] | F1, F5, F6 |
| p4_pool_2 | [0,2,3,5,6] | C3, F1, F2, F4, F5, F6 |
| p4_pool_3 | [3,4,5,7,8] | C3, F1, F5, F6 |
| p4_pool_4 | [0,2,3,6,7] | C3, F1, F5, F6 |

## Is this consistent with Phase 3?

Yes — Phase 3's development-pool weight grid found the score essentially flat from 100% down to 25% state weight for `hy3ProfileALog`, with only the 0% (CTD-only) extreme diverging. This phase's narrower, pre-registered check on **completely independent pools** reproduces that flatness exactly: not just similar scores, but the identical selected ensemble at both tested weights, with zero marginal influence from CTD across this range on this data.

## Interpretation

CTD is not useless (Phase 3 found CTD-only alone still detects real faults, including one — C3 on one pool — that state-only missed), but within the 25–100% state-weight range, it contributes **zero incremental influence** on which ensemble gets selected from these pools. The practical implication: the native 50/50 split is not doing meaningful work distinct from a 100%-state split on this data, but changing it is not expected to hurt either. No change to the frozen winner is warranted from this result alone.

Label: CONFIRMED (flatness reproduced on independent data) at the specific weight points tested; UNKNOWN whether this holds outside the 25–100% range (0% CTD-only was not retested this phase, per the 50% exclusion rule — that boundary's behavior is Phase 3 development-set evidence only).
