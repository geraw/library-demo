# Independent Validation Protocol (Section 12)

## Decision: deferred, not executed — and why that is the honest outcome here

Section 12 requires freezing a "proposed final State Feature set" and validating it on genuinely
fresh pools. This campaign's actual finding (`FINAL_STATE_SELECTION_DECISION.md`) is that **no
subset was found that clearly outperforms the currently-deployed 2-feature baseline** — the one
feature with a real, non-ambiguous signal to add anywhere (`HOLD_CREATED_WHILE_BOOK_ON_LOAN`) was
classified KEEP-CONDITIONAL specifically because its effect (helps B3, on n=2) is too thin to
freeze as a confirmatory hypothesis yet. There is therefore **no new configuration to validate** —
validating "the current 2-feature baseline against itself" is not a meaningful experiment, and
Section 11 explicitly endorses this exact situation: "if no reduced configuration is sufficiently
promising, retain the original." Per the master campaign's own established discipline (the
immediately preceding `corrected_ranking_state_optimization` campaign made an identical, explicitly
endorsed deferral decision for its own Phase 9, for the same reason), running an underpowered
confirmatory campaign now would risk wasting a one-time fresh-pool population on a hypothesis that
isn't ready, rather than being scientific rigor.

## What a future, properly-scoped confirmatory protocol would need, if evidence strengthens

If a larger follow-up development experiment (see `FINAL_STATE_SELECTION_DECISION.md`'s "further
investigation" list) establishes `HOLD_CREATED_WHILE_BOOK_ON_LOAN`'s removal as a real, non-random
B3-detection benefit on a larger sample (e.g. 10+ pools instead of 2), the protocol to freeze before
seeing results would be:

- **Frozen challenger**: current 2-feature baseline minus `HOLD_CREATED_WHILE_BOOK_ON_LOAN`'s
  disadvantageous interaction — exact mechanism to be specified once understood (this campaign
  found the effect, not its cause).
- **Frozen reference**: current production baseline, unchanged (`hy3ProfileALogRankingFunction`,
  26-unit CTD, 50/50 weight, ensemble size 5, deterministic tie-break).
- **Sampling regime**: both natural and B2/B3-enriched populations, reported separately (per
  Section 9's "distinguish natural Provengo sampling from enriched research-layer sampling").
- **Primary endpoint**: distinct faults detected per ensemble (count), with B3-specific detection
  rate as a pre-specified secondary endpoint, given that is the exact mechanism under
  investigation.
- **Sample size**: given the effect being tested is specifically about a RARE fault (B3, 3.3% base
  rate on the enriched population), a meaningfully-powered test needs considerably more than 12
  pools — a rough calculation from this campaign's own observed B3-opportunity rate (8/12 pools
  per `data/frequency_and_correlation.json`) suggests at least 20-30 fresh pools to get a
  double-digit count of B3-opportunity pools to actually compare paired outcomes on.
- **Non-inferiority margin**: 0 faults on the primary endpoint (the challenger must not lose any
  currently-detected fault to gain B3), consistent with every prior phase's "do not trade a
  detected fault for an undetected one silently" discipline.
- **Statistical test**: paired sign test on non-tied pools, same as every comparison in this
  campaign and its predecessors.
- **Stopping rule**: fixed sample size, no early stopping, pre-registered before any fresh pool is
  generated.
