# Corrected Advanced-State Ablation (Phase 3)

## Method
Built `scripts/select_corrected_phase9.js`, which:
- Computes **Corrected-Baseline** by calling `hy3ProfileALogRankingFunction` directly, unmodified —
  the real production function, exactly as it runs today (5 original features, `PILOT_PROFILE_A`).
- Computes **Corrected-Challenger** by calling the real `pilotHybridFrequencyImportance` building
  block (zero reimplementation) with a `perFeatureTraceCount`/`weights` object genuinely extended to
  10 features: the 5 originals at their real `PILOT_PROFILE_A` weights plus the 5 Phase-9 advanced
  features at weight 1 each, normalized by the sum of **all 10** active weights (den=16) — this is
  what "properly integrating the 5 new features into the real ranking mechanism" actually means,
  as opposed to the custom, differently-normalized `scoreWithSubset` formula documented as the real
  source of Phase 9's and the overnight campaign's prior results (`RANKING_INTEGRATION_AUDIT.md`).
- Ran exhaustive C(10,5) selection for both on all 12 of the overnight campaign's real,
  B2/B3-seeded pools.

## Result: the "most promising lead" of the entire research campaign does not survive correct
integration
**0 of 12 pools changed selection.** Corrected-Baseline and Corrected-Challenger select the
byte-identical ensemble on every single pool (full table in
`data/corrected_selections/corrected_phase9_results.json`).

This directly reverses the overnight campaign's `STATE_FEATURE_DISCOVERY.md` finding (5W/5T/1
trade/1L, p≈0.219) — not because that finding was fabricated or miscounted, but because it measured
a different formula (per `RANKING_INTEGRATION_AUDIT.md`). Once the 5 new features are folded into
the *same* normalized weighted sum the real production formula already uses for the 5 originals,
their influence is diluted below the threshold needed to ever flip the argmax on these 12 pools:
the state term's denominator grows from 11 to 16, so even a feature present in every single
candidate trace of an ensemble can contribute at most `1 * pilotLogFreq(5,5) / 16 ≈ 0.043` to the
combined score versus up to `3 * pilotLogFreq(5,5) / 11 ≈ 0.191` for one of the three
weight-3 originals — never enough, on these pools, to outweigh a loss on an original feature's
count.

## No new replay was needed
Since the selected ensemble is byte-identical to the baseline on every pool, the baseline's
already-replayed fault-detection results (from the overnight campaign's main `run_ranking_comparison.py`
run, which replayed `hy3ProfileALogRankingFunction`'s own selection on all 12 pools) apply unchanged
to the challenger too — reusing, not reproducing, real prior replay results.

## What this does and does not establish
- It does **not** mean the 5 Phase-9 advanced features are valueless in every possible integration.
  It means that *this specific, naive, equal-footing-with-the-originals integration* has zero effect
  on selection across these 12 pools. See `NEW_RANKING_FUNCTIONS.md` (Phase 6) for an alternative
  integration (an independently-weighted bonus term, not folded into the same sum) that does change
  selection, with real replay-confirmed gains on both pools where it does.
- It does **not** retroactively invalidate Phase 5/6's original ablation of the 5 *original*
  features (which never involved the new Phase-9 features and used the custom-but-internally-
  consistent subset formula uniformly across all 32 original subsets) — that result stands as
  evidence about the research-layer fault-evaluation adapter's own feature-redundancy properties,
  not about the production ranking function's state term.
- A caveat carried over from the overnight campaign and Stage 3.7: the B2/B3-seeded pools' generated
  candidates carry no native markers, so the real `pilotStateFeaturesHitByTrace` reads zero for all
  5 originals on those specific traces regardless of true content — this affects both Corrected-
  Baseline and Corrected-Challenger identically (both read the same marker-based counts for the 5
  originals), so it does not bias this particular comparison, but it does mean the 5 originals'
  counts on these 12 pools are systematically undercounted relative to a hypothetical fully-marked
  population. This is a pre-existing, disclosed limitation of this pool population, not new to this
  phase.
