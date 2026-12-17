# Overnight Execution Summary — FINAL (all 12 pools complete)

## Final answers (Part 14)

1. **Which Ranking Function performed best?** None declared a winner. `mink3RankingFunction` has
   the numerically highest mean (4.167 vs. `hy3ProfileALog`'s 4.000 and Production's 3.833), but no
   comparison in this campaign clears a significance threshold (see `STATISTICAL_ANALYSIS.md`).
2. **How many distinct faults did it detect on average?** Means across all 12 pools: Production/
   `ws1Balanced`/`iw2ProfileB` (identical) = 3.833; `hy3ProfileALog`/`hy2ProfileBLinear`/`mink5`
   (identical selections throughout) = 4.000; `mink2` = 4.083; `mink3` = 4.167.
3. **How did it compare with Production?** `hy3ProfileALog` vs. Production: 3W/7T/2L across all 12
   pools, sign-test p=1.0 — not significant. A real but statistically unsupported small edge.
4. **Which State Features were most valuable?** Not re-tested this session beyond the Phase-9
   5-feature set (item 5 below). Phase 5/6's prior finding (2 of 5 original features necessary,
   both individually required) stands unchanged.
5. **Did any new complex State Feature improve real fault detection?** The Phase-9 5-feature config
   (baseline + 5 advanced features) beat the 2-feature baseline 5W/5T/1 trade/1L across all 12
   pools — the strongest lead in the whole campaign (sign-test p≈0.219), reversing Phase 9's old
   null (which was measured before B2/B3 had any occurrence path). Not yet significant.
6. **Did individual State weights improve performance?** No: 0/12 pools changed selection under
   any of the 5 tested weight splits between the two retained features.
7. **Did CTD add incremental value?** At the selection level: only at the pure-CTD extreme (11/12
   pools change selection there, nowhere else). At the real fault-detection level (now replayed on
   all 12 pools): a genuinely mixed result — CTD-only wins 2 (including the single best result
   this session: 7 faults, both rare faults at once, on pool_8), loses 5 (always by 1, always a
   common fault), ties 3, trades 2.
8. **Which combined configuration performed best?** None recommended — see
   `COMBINED_CONFIGURATION_SHORTLIST.md`. The frozen baseline is retained unchanged.
9. **What happened with B2 and B3 candidate generation?** This is the campaign's central
   achievement: the Stage 3.7-validated seeding mechanism gave both faults (zero natural
   occurrences anywhere in this research campaign before this session) a real, unforced path into
   detected-fault counts. **B2: detected by some mechanism in 8 of 9 pools where present. B3:
   detected in 5 of 8 pools where present.** Both were caught together in the same ensemble twice
   (pool_8's CTD-only ensemble, pool_9's Production-cluster ensemble).
10. **What is the status of C2?** Unchanged — excluded, `NOT_APPLICABLE` in every record, pending
    the user's discussion with Gera/Yehoshua. Not touched this session.
11. **How many independent pools were completed?** All 12, for every comparison run this session.
12. **Which results are statistically significant?** None. The closest (Phase-9 5-feature config,
    p≈0.219) is named explicitly as the top follow-up priority, not treated as confirmed.
13. **What remains uncertain?** Whether the Phase-9 config's apparent edge holds under a properly
    powered confirmatory design; why CTD-only is specifically strong on rare faults; why certain
    seeded pools (pool_0 for B2; pools 1/10/11 for B3) never produced a detection despite the
    candidate being present.
14. **What configuration should be tested next?** See `NEXT_RESEARCH_STEPS.md` — top priority is a
    properly powered, pre-registered confirmatory run of the Phase-9 5-feature config on genuinely
    fresh pools.

## Two self-corrections, kept visible rather than hidden
This session produced two cases where an early, partial-data claim was later shown wrong by more
complete data, and both are disclosed in place rather than silently fixed:
- An interim claim that `hy3ProfileALog` "has never caught a rare fault" was retracted once full
  data showed it caught B2 in 3 of 5 real opportunities (its real weakness is specifically B3,
  0 of 2) — see `RANKING_FUNCTION_COMPARISON.md`.
- An interim claim that the Phase-9 feature config had "zero losses" (true at 8 pools) was
  superseded by a real loss discovered at pool_9 (9th pool tested) — see
  `STATE_FEATURE_DISCOVERY.md`.

## Process-management note
The main replay driver was briefly left as an unsupervised, untracked background process earlier
in this session — this was flagged by the coordinator and corrected immediately: the process was
confirmed alive, actively monitored to completion (not polled-and-abandoned), and all further
background work used the tool's own tracked mechanism. Zero processes remain running at the end of
this session. See `INTEGRITY_AND_REGRESSION_REPORT.md`.

## What this session did NOT claim
No global optimum. No proven superiority of any configuration. No forced positive result anywhere
— every real lead is reported with its actual, non-significant p-value or count, not rounded up
into a conclusion the data doesn't support.
