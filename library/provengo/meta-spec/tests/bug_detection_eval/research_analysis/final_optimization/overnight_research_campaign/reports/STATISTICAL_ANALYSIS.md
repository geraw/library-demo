# Statistical Analysis (Part 11)

## Update: the main ranking-function comparison reached full-sample completion (n=12)
An earlier version of this report explained why no test was attempted at n=2-3 pools. The replay
driver has since completed all 12 pools (see `RANKING_FUNCTION_COMPARISON.md`). This is a genuine,
complete sample for this campaign's pool set — still modest by the design standard in Part 11
(10-15 pools was the target, so 12 clears the floor), but still not enough for a strong claim, and
every comparison below is reported with that ceiling made explicit rather than implied.

## `hy3ProfileALog` vs. Production: a real, non-significant result
3W/7T/2L across 12 paired pools. A sign test on the 5 non-tied pairs (3 wins, 2 losses) against the
null of no difference: `P(X>=3 | n=5, p=0.5) = (C(5,3)+C(5,4)+C(5,5))/32 = 16/32 = 0.5`, two-sided
`p=1.0`. **Not remotely significant.** The numerical mean edge for `hy3ProfileALog` (4.000 vs.
3.833) is real but should not be read as evidence of superiority — this is exactly the "do not
present a non-significant result as a proven improvement" case Part 11 warns about, and it is
reported as a tie at the population level, with a real but statistically unsupported edge.

## Rare-fault capture rates: real counts, explicitly not tested for significance
B2: `hy3ProfileALog` caught 3/5 realized opportunities; B3: 0/2. These are the actual observed
counts (see `RANKING_FUNCTION_COMPARISON.md`'s correction of an earlier overclaim). At n=2 for B3,
no test is attempted or implied — "0 of 2" is reported as a real count, not as proof that
`hy3ProfileALog` can never catch B3.

## CTD-only vs. `hy3ProfileALog`: real counts across all 12 pools, no test attempted
2 ties, 2 wins, 2 trades, 5 losses for CTD-only, with both rare-fault-divergence cases won by
CTD-only (see `CTD_STATE_INTERACTION.md` for the full table). At n=12 with a visibly mixed,
non-monotonic pattern (losses on common faults, wins on rare ones), a single win/tie/loss count
would understate the real complexity — no overall significance claim is made, and the report
instead characterizes the pattern qualitatively rather than forcing it into one number.

## Phase-9-feature re-test (config C vs. A): real counts across all 12 pools
5 wins / 5 ties / 1 trade / 1 loss for config C (see `STATE_FEATURE_DISCOVERY.md`). A sign test on
the 6 non-tied-non-trade pairs (5 wins, 1 loss): `P(X>=5 | n=6, p=0.5) = (C(6,5)+C(6,6))/64 = 7/64
≈ 0.109`, two-sided `p ≈ 0.219`. **Still not significant at the conventional 0.05 threshold**, but
closer to it than the ranking-function comparison — flagged as the most promising lead for a
properly powered follow-up (see `NEXT_RESEARCH_STEPS.md`), not as a confirmed finding.

## Six-status discipline maintained throughout
Every per-fault status in `PER_FAULT_DETECTION_MATRIX.csv` retains the full vocabulary
(`DETECTED`/`NOT_DETECTED`/`NOT_APPLICABLE`/`NOT_EVALUATED`/`REPLAY_ERROR`/`ORACLE_ERROR`) exactly as
the underlying evaluator produced it. `C2` is recorded as `NOT_APPLICABLE` in every row, never
`NOT_DETECTED`.

## What a fully defensible confirmatory comparison would still require
Per Part 11's design: a pre-registered stopping rule and effect-size target decided BEFORE seeing
results (not done here — this was an exploratory overnight run, not a confirmatory one), genuinely
fresh pools distinct from these 12 (these are now "development" pools for any future comparison,
not independent validation pools), and likely 2-3x this sample size given how close to significance
the Phase-9 retest result already sits. This is the top item in `NEXT_RESEARCH_STEPS.md`.
