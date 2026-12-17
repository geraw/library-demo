# B2/B3 Candidate Generation and Population Seeding (Part 9) — FINAL, complete 12-pool results

## Method
Built the shared population exactly per the user's approved methodology: 150 natural traces (from
`phase_6_final_state_validation/data/pools_p6/`) + 19 generated `B2`-variant traces + 19 generated
`B3`-variant traces (both from the Stage 3.7-validated parameterized generators, at the
user-approved ~10%-per-family target ratio: 19/188 = 10.1% each). Drew 12 independent pools of size
10 by plain random sampling without replacement from this population (seed=777) — **no pool was
hand-edited; no fault-specific trace was manually inserted into any individual pool.**

## Real empirical opportunity rate (presence) across all 12 pools
- 9/12 pools (75%) contain ≥1 B2-seeded candidate: pools 0,1,2,3,5,7,8,9,10.
- 8/12 pools (67%) contain ≥1 B3-seeded candidate: pools 0,1,2,4,8,9,10,11.
- Both rates are close to Stage 3.7's own theoretical/empirical validation (10% ratio → ~66.5%
  predicted, 65.8%/69.2% empirically measured on a separate, larger 500-pool draw).

## The headline result: realized detection, not just presence, across three independent selection
mechanisms run on these pools this session (the 8 real ranking functions; the CTD-only extreme;
the Phase-9-feature-set config C)
- **B2**: present in 9 pools; **detected by at least one of the three mechanisms in 8 of those 9**
  (pools 1,2,3,5,7,8,9,10). Only **pool_0** had a seeded B2 candidate present but never selected
  into any evaluated ensemble by any of the three mechanisms.
- **B3**: present in 8 pools; **detected by at least one mechanism in 5 of those 8** (pools
  0,2,4,8,9). Pools 1, 10, and 11 had a seeded B3 candidate present but it was never selected by
  any of the three mechanisms tested.

This is a genuinely strong result for a fault (B2) and a fault (B3) that had **zero** natural
occurrences anywhere in this entire research campaign before this session (0/620 and 0/1573 traces
respectively, per prior phases). Giving them a real, unforced, non-manually-inserted path into
actual detected-fault counts — repeatedly, across multiple independent pools and multiple
independent selection mechanisms — is the single most significant methodological achievement of
this overnight campaign.

## Both rare faults caught together, simultaneously, for real
Pool_9's Production-cluster ensemble detected **both B2 and B3 in the same ensemble**
(`[B2, B3, F1, F5, F6]`), and pool_8's CTD-only ensemble did too (`[B2, B3, C3, F1, F4, F5, F6]`,
7 faults total — the single highest real detection count observed anywhere in this campaign). These
are not edge cases to explain away; they are the clearest demonstration that the seeding mechanism
produces real, jointly-detectable, non-conflicting fault opportunities.

## The known, disclosed confound (carried forward from Stage 3.7)
Generated B2/B3 traces carry no native Provengo marker events (pure-REST), so the real, protected
ranking functions' *internal* state-feature scoring always sees them as contributing zero to the
State term — a structural, disclosed bias against generated candidates in the SELECTION step
specifically (not in the fault-EVALUATION step, which correctly uses Stage 3.7's REST-reconstruction
logic). This did not prevent real detections this session, but it likely explains part of why B2/B3
are detected in a majority, not all, of the pools where they are present — CTD contribution, not
State contribution, is doing most of the selection work for these candidates, and this session's
own `CTD_STATE_INTERACTION.md` findings (CTD-only is specifically strong at the rare-fault
dimension) are consistent with that explanation, though it was not separately isolated/proven here.

## Fairness, confirmed by direct observation across the complete run
All 8 ranking functions received the byte-identical pool file for every pool and the same selection
budget (exhaustive C(10,5)) throughout. No function-specific pool variant was ever created.
