# State/CTD Interaction (secondary, mathematical check only)

Per the brief's section 9: the full 26-unit CTD remains fixed at its native 50/50 weight in the
primary ablation throughout (sections 3-8). This is a secondary, cheap, score-level check of
whether CTD's presence *changes which features matter* -- not a re-run of the CTD weight-grid
optimization itself (already performed twice, in Phase 3 and Phase 4 of this campaign, both times
finding CTD flat across the 25%-100% state-weight range; not repeated here).

## Method

Re-ran the leave-one-out selection experiment (Experiment A) at `stateWeight=1.0` (state-only,
CTD's contribution zeroed out of the objective entirely) across all 11 development pools, using the
same `subset_select.js` machinery with its new `stateWeight` parameter (default 0.5, the frozen
value; only this secondary check uses 1.0). No new SUT replay -- purely a different exhaustive
score-based selection, same mathematical rigor as Experiment A/B.

## Result: feature importance ranking is essentially unchanged with or without CTD

| Removed feature | Selection changes, 50/50 (frozen) | Selection changes, state-only (1.0) |
|---|---|---|
| `BOOK_LOANED_WITH_ACTIVE_HOLD` | 0/11 | 0/11 |
| `LOAN_BLOCKED` | 1/11 | 1/11 |
| `LOAN_AND_HOLD_SAME_PAIR` | 2/11 | 2/11 |
| `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS` | 6/11 | 5/11 |
| `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS` | 7/11 | 8/11 |

The three near-saturated features (`BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_BLOCKED`,
`LOAN_AND_HOLD_SAME_PAIR`) show **exactly identical** selection-impact counts whether or not CTD is
in the objective. The two live features (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`,
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) swap by one pool each (7↔8 and 6↔5) -- noise-level movement
within an n=11 sample, not a rank reversal. Both remain, by a wide margin, the two most
selection-impactful features under either weighting.

## Answer to brief question 8 ("Does the CTD contribution change Feature importance?")

**No, not materially.** CTD's presence or absence in the objective does not change which state
features drive ensemble selection. This is consistent with -- and reinforces -- Phase 3/4's
repeated finding that CTD adds little incremental fault-detection value once State has any
non-trivial weight: here we see directly that CTD is not even quietly *rescuing* or *masking* the
otherwise-redundant features' apparent importance. The redundancy of `BOOK_LOANED_WITH_ACTIVE_HOLD`
and the saturation pattern among the three "easy" features is a property of the state formula and
this project's candidate corpus, independent of CTD.

## State-only vs. State+CTD vs. CTD-only mean scores (full 5-feature configuration)

| Configuration | Mean score across 11 pools |
|---|---|
| CTD-only (state weight 0) | 50.000 (= 50 x mean CTD coverage, which saturates to 1.0 in every pool tested) |
| State-only (state weight 1.0), full 5 features | not separately tabulated here (score scale differs per-pool; selection-impact table above is the relevant comparison) |
| State+CTD, 50/50 (frozen) | 96.013 |

CTD alone reaches full saturation (CTD coverage = 1.0, i.e. all 26 units covered) in every one of
the 11 pools tested when state weight is 0 -- consistent with Phase 3's finding that CTD is easy to
saturate at ensemble size 5 with this project's candidate generator. This is additional, independent
confirmation (from a different angle -- feature-importance stability rather than weight-grid
fault-detection) of the same CTD-flatness conclusion reached twice already in this campaign, not a
new finding on its own.

No further replay was launched for this secondary check, per the brief's explicit instruction
("Do not launch expensive additional replay experiments unless the score-level results show a
genuinely informative question") -- the result above (importance ranking unchanged) does not
surface a new question that would justify one.
