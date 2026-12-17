# Phase 3 Protocol Recommendation (final-optimization campaign)

## What this phase changes about the plan

Phase 1 recommended testing ranking-function dependence next, using `iw2ProfileBRankingFunction`
as the primary structurally-distinct candidate. **This phase found and corrects that pick before
spending any replay budget on it**: `ensemble-code.js`'s own source comments (lines 634-655, not
previously weighted into Phase 1's recommendation) and the original `ROBUSTNESS_RESULTS.md` pilot
study it cites both independently document that `IW2_profileB`'s independence from the baseline
"does NOT replicate within single independent subsets" (mean rho=0.991 vs. the baseline — nearly
perfect correlation) and in fact *shrinks further* as ensemble size grows, making it **the worst
possible choice** for a single-fresh-pool structural test — exactly the failure mode this phase's
own data reproduced (`iw2ProfileB` selected identically to `combinedCoverageFunctionV3`/
`ws1Balanced` on all 11 pools tested, 11/11 agreement, see `PRIMARY_RANKING_COMPARISON.md`).

`HY2_profileB_linear` is explicitly documented in the same source and the same robustness study as
**"the most robustly independent of all 20 pilot candidates... confirmed across ensemble sizes 3-5
and all 4 independent trace pools tested."** This phase used `hy2ProfileBLinearRankingFunction`
(and incidentally `mink5`/`hy3ProfileALog`, already covered by Phase 4/5's existing data) as the
actual structurally-distinct test instead, and found real fault-detection differences from the
baseline family (see `PRIMARY_RANKING_COMPARISON.md`) — confirming H3 is worth pursuing further,
unlike what `iw2ProfileB` would likely have shown.

## What remains open after this phase

1. **Feature-interaction matrix (brief section 10) was not run this phase** — deferred for
   budget, not attempted-and-abandoned. The only A/B/C evidence that exists remains Phase 4/5's
   `mink5` null result. Whether the **frequency-family** functions (`hy2`/`hy3`, confirmed this
   phase to behave differently from the union family on fault detection) show the same null when
   the state feature set is swapped is still completely untested. This is now the single most
   valuable next experiment, because Phase 2 established that the ranking formula *does* matter —
   so a feature-configuration test under a formula that actually discriminates (`hy2`/`hy3`)
   is a meaningfully different question from Phase 4/5's test under `mink5` alone.
2. **5 of 11 pools (Phase-5 pools 1,2,4,5,7) have incomplete data for the union/mink2/mink3
   families** — their non-reused ensembles were never replayed this phase (explicit
   `NOT_EVALUATED`, not silently dropped). Completing these would strengthen (or weaken) this
   phase's n=6-pool finding with 5 more paired observations at near-zero marginal cost (the
   selection work is already done; only replay remains).
3. **No seeded-random tie-breaking sensitivity analysis was run** (brief section 11's secondary
   check) — only the deterministic policy was used. Given this phase's direct demonstration that
   tie-breaking changes real fault counts within the union family's huge equivalence class, a
   seeded-random sweep over that same class would quantify the *variance* this introduces, not
   just its existence.
4. **mink2/mink3 remain mathematically and empirically distinct from both clusters** (see pairwise
   agreement matrix in `PRIMARY_RANKING_COMPARISON.md`) but have the least fault-detection data of
   any function this phase (only on the 6-pool subset). They are not yet eliminable nor
   recommendable.

## Recommended Phase 3

**Priority 1**: Complete the remaining 13 (pool,ensemble) replays on Phase-5 pools 1/2/4/5/7 for
the union/mink2/mink3 families (cheap — selection work already done, ~13×85s ≈ 18 minutes of
replay) to bring this phase's n=6 finding to the full n=11 before drawing any stronger conclusion
than PRELIMINARY.

**Priority 2**: Run the feature-interaction matrix (A/B/C) specifically under
`hy2ProfileBLinearRankingFunction`, reusing this phase's exhaustive-selection infrastructure
(`src/select_all_functions.js` already supports it; needs a feature-set-parametrized
reimplementation of `hy2`'s state term analogous to Phase 4's `select_ensemble.py` for `mink5`) on
fresh pools — per Phase 1's original protocol, do not reuse pools already used to pick this
function as "independent" validation a second time.

**Not recommended yet**: developing new ranking formulas, or an ensemble-size 3/10 study — both
remain correctly out of scope per the brief's own section 13-equivalent boundary, and neither is
blocked by anything found this phase.

## Stopping criteria carried forward

Unchanged from Phase 1's protocol: do not claim significance from n=6 or n=11 pools; if Priority 2
reproduces Phase 4/5's null under a genuinely different, non-saturated formula, that is strong
(though still not definitive) evidence state features are not the bottleneck at size 5 under any
tested formula; if it does not reproduce the null, this is the first real evidence for H3 and
should trigger pool expansion before any claim, exactly as Phase 1 specified.
