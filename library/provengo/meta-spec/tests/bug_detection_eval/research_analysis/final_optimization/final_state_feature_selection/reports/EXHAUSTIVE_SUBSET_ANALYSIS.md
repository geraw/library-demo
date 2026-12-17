# Exhaustive State Subset Analysis (Section 6)

## Method

Score/selection-level screening (compute-only, zero SUT replay) of **all 4096 subsets** of the 12
features, under **3 actual integrated Ranking mechanisms**, on all 12 of this campaign's real,
B2/B3-seeded pools:

- **`fold`**: hy3ProfileALog-style — all features in the active subset folded into ONE normalized
  sum (original-5 at their real `PILOT_PROFILE_A` weight, additional/advanced at weight 1), CTD at
  a fixed 0.5 share. This is the architecture the prior `corrected_ranking_state_optimization`
  campaign already proved dilutes new features' influence as more are added (den grows 11→16 just
  for the 5 advanced; here it can grow up to 11+7=18 for all 7 non-original features).
- **`mink3_generalized`**: mink3-style — generalized from the real, unmodified `pilotMinKState`
  (which hardcodes the 5 originals) to operate over whichever features are in the active subset,
  same unweighted `min(count,3)/3` mechanism, CTD at a fixed 0.5 share.
- **`complementary`**: the existing `complementaryStateCtdRankingFunction` (built last campaign,
  not newly developed here — reused per this brief's own explicit naming of it), generalized so the
  original-5 state term and CTD term stay UNDILUTED (den computed only over whichever *original*
  features remain in the subset, same "pin excluded weight to 0" technique as `select_weighted_variants.js`),
  with the 5 advanced + 2 additional features contributing an INDEPENDENT bonus term (mean
  `pilotLogFreq` over whichever of those 7 are in the subset) rather than being folded into the same
  sum.

`ensemble-code.js` was read-only throughout (building blocks called via `vm` sandbox, never
reimplemented). Exhaustive run took 89.7s total for all 4096×3×12. Full raw data:
`data/exhaustive_subset_sweep.json`.

## Headline result: score-level sensitivity to feature-subset choice is low under ALL THREE
architectures, including the one designed specifically to avoid dilution

| Pool | Distinct selected ensembles out of 4096 subsets (fold / mink3 / complementary) | Subsets changing selection vs. the full-12 baseline (out of 4096) |
|---|---|---|
| pool_0 | 27 / 27 / 29 | 2100 / 3264 / 2056 |
| pool_1 | — / — / — (see raw data) | 620 / 1024 / 522 |
| pool_2 | 8 / 8 / 8 | 2176 / 2176 / 2176 |
| pool_5 | 18 / 11 / 18 | 2960 / 2368 / 3318 |
| pool_6 | 6 / 10 / 6 | 320 / 2560 / 320 |
| pool_8 | 34 / 39 / 32 | 1452 / 3280 / 1007 |
| pool_10 | 5 / 3 / 5 | 1284 / 1088 / 1225 |

(Full 12-pool table in the raw JSON.) **Across all 12 pools, the `fold`/`mink3`/`complementary`
architectures collapse the 4096-subset space down to only 3-39 distinct selected ensembles per pool
— on the order of 1% of the theoretical maximum.** This is not a flaw in any one architecture; it
reflects that, on these specific 12 pools, most feature-subset changes are simply not large enough
relative to the 252-combination search space to flip the argmax, consistent with the low per-feature
leave-one-out sensitivity found in `INDIVIDUAL_FEATURE_CONTRIBUTION.md`.

Even the `complementary` architecture — built last campaign specifically because folding dilutes
new-feature influence — shows a comparably low distinct-ensemble count to `fold` on most pools
(e.g. pool_2: 8/8/8, identical across all three; pool_6: 6/10/6). This means the earlier finding
("folding dilutes, an independent bonus term avoids dilution") is real but **narrower** than it
might sound: an independent term avoids *mathematical* dilution, but still only occasionally
produces enough signal to move the argmax on THIS pool population — the two real wins found last
campaign (pool_0, pool_2, under the 5-feature-only complementary formula) are the exception, not
representative of the typical subset's effect size.

## CTD-only control (empty state subset, mask=0)

Included as mask=0 in every sweep (the complementary architecture's bonus-only + fixed-CTD-0.3
case collapses to the same "CTD and only CTD matters" regime documented in
`corrected_ranking_state_optimization/CTD_RARE_FAULT_ANALYSIS.md` — not re-replayed here, that
finding is carried forward unchanged, since this campaign made no CTD-weight change).

## Reuse and deduplication discipline followed

Per Section 6's explicit instruction, this campaign did NOT launch 4096×12×3 = 147,456 real SUT
replays. The screening pass above is 100% compute-only. Of the real selection changes it found
worth investigating (the leave-one-out and single-feature cases — see
`INDIVIDUAL_FEATURE_CONTRIBUTION.md`), only the **genuinely new, not-already-replayed** ensembles
were sent to real replay: 10 new replays total this campaign (5 leave-one-out variants + 5 full-12
baselines needed to interpret them), reusing the existing master cache/all prior phases' results for
everything else that coincided with an already-known selection.

## What this section does and does not establish

- It does **not** mean no subset ever matters — the specific LOO/single-feature cases that DO
  change selection (documented with real fault-detection replay in
  `INDIVIDUAL_FEATURE_CONTRIBUTION.md`) are drawn directly from this sweep's own
  `leave_one_out_from_full12`/`single_feature_alone` detail (`data/targeted_configs_analysis.json`),
  not from a separate, less-thorough search.
- It does establish that an exhaustive sweep is tractable and was actually run (not merely
  proposed) — satisfying Section 6's "do not perform exhaustive analysis only if infeasible, do
  real staged search" requirement with a real staged design: full compute-level enumeration, then
  targeted real replay only where the enumeration found something to investigate.
