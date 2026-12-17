# State Feature Ablation Reassessment (Part 6, continued)

Not re-run in this campaign for the same reason given in `STATE_FEATURE_DISCOVERY.md`: replay
budget was prioritized for the B2/B3 availability experiment. This section records what the prior
campaign established and what explicitly was not re-verified here.

## Prior finding (final_optimization Phase 5, full 32-subset leave-one-out analysis on the original
5 features, 11 development pools)
- `LOAN_BLOCKED`, `BOOK_LOANED_WITH_ACTIVE_HOLD`, `LOAN_AND_HOLD_SAME_PAIR`: 0/11 pools affected when
  removed, individually or jointly, across two independent real-replay experiments.
- `BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`: costs 3/11 pools when removed alone.
- The 2-feature subset `{BOOK_WITH_MULTIPLE_ACTIVE_HOLDS, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS}`
  reproduced full-five detection exactly (0W/11T/0L).
- Phase 6 independently confirmed this 2-feature subset on 15 genuinely fresh pools (non-inferior
  to the original 5, under a pre-registered margin) and additionally established — via real
  replay, not inference — that **both** retained features are individually necessary (each alone
  loses real detections).

## What this campaign adds, and what it does not
This campaign's `BASELINE_VERIFICATION.md` surfaces an important clarification: this entire
ablation history concerns the research-layer FAULT-EVALUATION adapter set, not the real ranking
formulas' own feature weighting (which always uses all 5 original features via a frequency-
importance profile — see that report). This distinction does not overturn any of Phase 5/6/9's
fault-detection findings, which were about evaluation-time feature usage throughout, but it means
future reports should be precise about which "state features" sense is meant.

No new ablation replay was run on the 14-fault inventory in this campaign. The 3-redundant /
2-necessary conclusion from Phase 5/6 is carried forward as established, prior evidence — not
re-asserted as freshly re-verified under the larger fault set.
