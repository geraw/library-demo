# Stage 3.7 — Integrity Report

## Branch / git / disk

- Branch: `ranking-framework-improvements` (unchanged throughout).
- `git diff --stat` against every protected file (`ensemble-code.js`, `dal.js`,
  `interfaces.library.js`, `lib_stories.js`) — **empty**, confirmed at end of stage.
- `lib_stories.js` was read (lines 360–470, to recover the real state-feature predicate logic for
  the observability investigation) but never written to.
- Nothing staged or committed. Nothing pushed.
- Disk: 27GB free at start, 27GB free at end — this stage's largest new artifacts
  (`b2_three_book_chain_candidate_trace.json` and its variants) are all small (tens of KB), well
  under the 5GB floor.

## New files this stage (all research-layer, all under `full_15_fault_reassessment/`)

| File | Purpose |
|---|---|
| `scripts/reconstruct_original5_from_rest.py` | REST-only reconstruction of the 5 original state features |
| `scripts/extract_marker_ground_truth.js` | Real marker ground truth, via the unmodified `ensemble-code.js` (vm sandbox, same technique as `extract_pool_features.js`) |
| `scripts/validate_reconstruction_against_markers.py` | Empirical validation driver (110 real traces) |
| `scripts/build_b2_real_candidate_trace.py` | Builds the missing, real, replayable B2 trace |
| `data/b2_three_book_chain_candidate_trace.json` | The built B2 trace (new — previously only a non-replayable finder-test fixture existed) |
| `scripts/parameterized_trigger_generator.py` | Parameterized filler-injection generators for B2/B3 |
| `scripts/validate_generators.py` | Generator diversity/correctness validation |
| `scripts/sampling_validation.py` | Population-mixing and pool-drawing empirical validation |
| `data/stage_3_7_reconstruction_validation.json`, `data/stage_3_7_generator_validation.json`, `data/stage_3_7_sampling_statistics.json` | Raw results |

All new file timestamps are 2026-12-02; every file from the prior (Stage 3.5/3.6) session is
2026-12-01 and untouched (verified by timestamp, since this entire research tree is untracked by
git and a plain `git status` cannot distinguish "untouched" from "new" on its own).

## Decision-by-decision compliance check

1. ✅ Both B2 and B3 covered by the generalized parameterized generators.
2. ✅ 10% used as an initial hypothesis and empirically validated (not asserted) — see
   `STAGE_3_7_SAMPLING_STATISTICS.md`.
3. ✅ Random pool generation preserved; generated candidates mixed into a shared population; **no
   pool was manually hand-edited this stage** (`sampling_validation.py` only ever calls
   `random.sample(population, 10)`).
4. ✅ State-feature observability investigated as a first-class task — see
   `STAGE_3_7_STATE_FEATURE_OBSERVABILITY.md`. Conclusion: all 5 are reconstructable; the
   "silently assign false" risk does not materialize because reconstruction is complete.
5. ✅ No silent `false`-on-unavailable: the reconstruction function returns real computed values
   for all 5 features on every input, with the 3 real bugs along the way found and fixed before
   trusting the result (not asserted correct from the first draft).
6. ✅ Original Provengo model, SUTs, Oracles, Ranking formulas, historical results — all read-only,
   confirmed via diff.
7. ✅ Verified structurally: all 4 real selection scripts derive pool size dynamically from
   `extraction["poolSize"]` (re-confirmed from Stage 3.6's prior finding, unchanged); the population/
   pool-drawing code in `sampling_validation.py` writes ordinary trace lists with no
   seeded/natural label consumed by any scoring path.
8. ✅ Generator diversity, fault-trigger-shape preservation, duplicate rates, pool-level
   applicability, and cross-pool statistical-independence properties all measured empirically with
   real numbers (not asserted) — see `STAGE_3_7_GENERATOR_VALIDATION.md` and
   `STAGE_3_7_SAMPLING_STATISTICS.md`.
9. ✅ `data/pools_augmented/pool_1_plus_b3.json` left exactly as Stage 3.6 wrote it (timestamp
   2026-12-01 20:11, unmodified) — kept as disclosed development evidence only, not used anywhere
   in this stage's population/sampling work.
10. ✅ C2 untouched this stage — confirmed by file timestamp (all C2-related files are from
    2026-12-01, before this session), still pending your discussion with Gera/Yehoshua.
11. ✅ No Stage 4 work begun. No Ranking Function, State Feature, CTD, or Ensemble-size comparison
    experiment was run. This stage's scope was strictly: reconstruction validation, generator
    validation, and population/sampling-ratio validation — all preparatory, no fault-detection
    outcome was measured or compared anywhere in this stage.

## Honest limitations disclosed (not hidden)

- The generator's filler-only design (Decision 1/8) is conservative by choice — it does not vary
  entity-role assignment, which would add more diversity at some additional validation cost. Noted
  as a possible future-stage improvement, not pursued here.
- Generator duplicate rate (15.8% for both B2 and B3 at the tested settings) is higher than ideal
  for large-volume production use; disclosed with the actual number rather than rounded away.
- "Independent pools" in this methodology means independently-drawn, not mutually disjoint — 42.9%
  of drawn pool-pairs share at least one trace. This is statistically fine for the paired-pool
  comparison design already used throughout this campaign, but must be stated precisely in any
  future report, not left to a reader's assumption.
