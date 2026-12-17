# Next Research Steps — updated after full 12-pool completion

Ranked by expected information value per unit of replay cost, given this campaign's complete,
real findings.

1. **Run a properly powered confirmatory comparison of the Phase-9 5-feature config (baseline +
   `DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD` + 4 others) vs. the 2-feature baseline.** This is the
   strongest lead from the whole campaign: 5W/5T/1 trade/1L across all 12 pools, sign-test
   p≈0.219 — close to, but not at, significance. A pre-registered run on genuinely fresh pools
   (these 12 are now "development" pools) with a larger sample (20+ pools, per Part 11's guidance
   when a lead is this close) could settle it either way.

2. **Investigate CTD-only's rare-fault advantage directly** — it caught both B2 and B3 together on
   pool_8 (7 total faults, the best single result this session) and won pool_4 outright, while
   losing on common faults elsewhere. Understanding WHY (is it because generated B2/B3 traces'
   CTD profile is unusually strong, making a CTD-heavy formula more likely to select them?) could
   turn into an actual, principled new ranking function rather than just an observed curiosity.

3. **Isolate pool_0 (never detected B2 despite 1 seeded candidate present) and pools 1/10/11 (never
   detected B3 despite presence)** — understand why these specific pools' seeded candidates were
   never selected by any of the three mechanisms tried. This could reveal whether certain seeded
   variants are systematically weaker (e.g. lower CTD contribution from that particular generated
   instance) — a generator-quality question, not a ranking-function question.

4. **Resolve C2** — still blocked on the user's outstanding discussion with Gera/Yehoshua. Not
   something further research work can resolve on its own.

5. **Investigate `mink3RankingFunction`'s numerically highest mean (4.167)** — it was never
   directly, individually paired against `hy3ProfileALog` the way Production was; worth a dedicated
   comparison given it is the top performer on raw mean in this dataset.

6. **Design the pre-registered confirmatory protocol** (sample size, stopping rule, margin) for
   item 1 specifically, since it's the lead closest to a real result — decide these BEFORE running
   it, per Part 11's discipline.
