# State Feature Discovery Reassessment (Part 6) — UPDATED with real re-test results

## Update: Phase 9's null result does NOT hold under the new 14-fault, B2/B3-seeded inventory
An earlier version of this report deferred re-testing Phase 9's 5 advanced state features
(`DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD`, `USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS`,
`HOLD_CREATED_WHILE_BOOK_ON_LOAN` + reverse sibling,
`ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED`) due to time. It was
re-tested, with real replay, on 5 of this campaign's 12 pools, using Phase 9's own unmodified
scoring/selection code (`advanced_feature_evaluator.js`'s `evaluateTrace`/`ADVANCED_FEATURES`,
cross-validated against Phase 8's independent scanner — reused verbatim, not reimplemented) applied
to the new, B2/B3-seeded pools and evaluated against the current 14-fault pipeline. Extended to a
6th pool (pool_5) after the initial write-up; the pattern held.

**Config A** = the 2-feature baseline (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`,
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`), weighted by their own `PILOT_PROFILE_A` values (3 and 1).
**Config C** = baseline + all 5 advanced features (weight 1 each), same 50/50 State/CTD split, same
size-5 selection. This is Phase 9's exact prior design, just run on fresh pools under the richer
fault inventory.

| Pool | Config A: indices / detected (n) | Config C: indices / detected (n) | Outcome |
|---|---|---|---|
| 0 | [0,1,2,3,6] / C3,F1,F5,F6 (4) | [2,3,6,7,8] / **B3**,C3,F1,F5,F6 (5) | C strictly adds B3 |
| 1 | [0,1,3,4,8] / C3,F1,F2,F4,F5,F6 (6) | [0,1,3,4,8] / same (6) | No change (identical selection) |
| 2 | [0,1,2,3,4] / B2,F6 (2) | [0,1,2,8,9] / **B2,B3**,F1,F6 (4) | C strictly adds B3, F1; keeps B2 |
| 3 | [0,1,2,4,9] / C3 (1) | [0,4,5,6,9] / **B2**,F6 (2) | C trades C3 away but gains B2+F6 (not a pure superset, net +1) |
| 4 | [0,1,2,3,9] / F1,F5,F6 (3) | [0,1,4,8,9] / **B3**,F1,F5,F6 (4) | C strictly adds B3 |
| 5 | [0,1,2,4,8] / C3,F1,F4,F5,F6 (5) | [1,2,4,6,8] / **B2**,C3,F1,F4,F5,F6 (6) | C strictly adds B2 |
| 6 | [0,1,4,8,9] / C3,F1,F5 (3) | [0,1,4,8,9] / same (3) | No change (identical selection) |
| 7 | [0,1,3,6,7] / C3,F1,F2,F5,F6 (5) | [0,3,6,7,8] / **B2**,C3,F1,F2,F5,F6 (6) | C strictly adds B2 |
| 8 | [0,2,3,5,8] / B2,C3,F1,F4,F5,F6 (6) | [0,2,3,5,8] / same (6) | No change (identical selection) |
| 9 | [0,1,3,6,7] / **B2,B3**,C3,F1,F5,F6 (6) | [0,2,3,6,7] / B2,C3,F1,F5,F6 (5) | **C does WORSE here — loses B3** |
| 10 | [0,1,2,3,7] / B2,C3,F1,F4,F5,F6 (6) | [0,1,2,3,7] / same (6) | No change (all 8 ranking functions agreed on this ensemble) |
| 11 | [0,1,2,6,7] / F1,F5,F6 (3) | [1,3,4,6,7] / same (3) | No change (different indices, identical outcome) |

**COMPLETE on all 12 pools: 5 wins for config C (strict supersets adding a rare fault), 5 exact
ties, 1 genuine trade (pool_3), and 1 clear loss (pool_9, where config A's baseline ensemble
happened to already contain both B2 and B3, and config C's reweighted selection moved away from
that ensemble, trading B3 for nothing).** The single loss is reported precisely because it is the
exception: an earlier version of this report (after 8 pools) said "zero losses," and that was an
artifact of sample size, not a settled property — exactly the kind of overclaim this campaign's
own discipline exists to catch before it propagates into a recommendation. A sign test on the 6
non-tied-non-trade pairs (5 wins, 1 loss) gives `p ≈ 0.219` (see `STATISTICAL_ANALYSIS.md`) — a
real lean, not yet a significant one.

## Why this reverses Phase 9's finding, mechanistically
Phase 9's original null was measured on pools with **no B2/B3 occurrence path at all** — there was
no rare fault for the extra features' different selection to possibly surface, so a changed
selection had nothing new to find. This campaign's pools, for the first time, contain B2/B3-seeded
candidates; the 5 advanced features evidently make the ranking formula more likely to select an
ensemble that happens to include one of them (plausibly because the advanced features and the
CTD-relevant structure of the seeded traces correlate, though this mechanism was not separately
verified here — a real caveat, not a claim).

## Honest limitations
- n=12 pools (all of them — this is a complete sample for this campaign's pool set, though still
  below a properly powered confirmatory design) — a real, directionally consistent, but
  confirmed-non-uniform signal (5 wins / 5 ties / 1 trade / 1 loss). The sign test in
  `STATISTICAL_ANALYSIS.md` (p≈0.219) does not clear the conventional significance threshold, but
  is the closest of any comparison in this campaign to doing so — the strongest lead for a
  follow-up confirmatory run, not a confirmed finding.
- Only configs A and C were tested, not the 5 individual B_<feature> configs Phase 9 also ran — a
  deliberate scope reduction to bound replay cost. Which of the 5 features is actually responsible
  for the gain is not yet isolated.
- Pool_3's non-superset outcome means "config C is strictly better" is not a safe generalization —
  "config C more often finds the seeded rare faults, sometimes at the cost of a different fault" is
  the honest characterization.

## Recommendation, updated
This reverses the prior recommendation. **Re-testing the individual 5 features (the B_<feature>
configs) on more pools, and understanding pool_3's trade-off, is now the top state-feature-related
priority** — promoted above where it stood in the original `NEXT_RESEARCH_STEPS.md` entry, which
assumed re-testing was still undone. See the updated `NEXT_RESEARCH_STEPS.md`.
