# Fresh Candidate Report

## Generation (real, this sprint — not a reuse of the 132 historical candidates)

- **Command**: `provengo --batch-mode sample --overwrite --size 10 --max-length 80 -o
  real_fault_detection_sprint/data/fresh_pool.json .` run from `library/provengo` (the project
  root containing `config/provengo.yml`), per `CANDIDATE_GENERATION_DESIGN.md`'s own documented
  Track-1 command — unchanged.
- **Model revision**: branch `parameter-coverage-redesign`, HEAD `b1bf56f` (confirmed unchanged
  before and after generation).
- **Generated**: 2026-11-23, 12:55:15–12:55:52 local (per `provengo`'s own log timestamps,
  `logs/fresh_pool_generation.log`). **Duration: 36 seconds** (tool-reported: "Duration: 36
  seconds").
- **Random seed**: not separately specified — `provengo sample` does not expose a `--seed` flag
  in this CLI version (`provengo sample --help` was not separately re-verified beyond the command
  actually run; the tool's own internal seeding is whatever its default random-walk sampler uses,
  undisclosed by the tool itself). This is a real limitation for exact reproducibility, disclosed
  here rather than papered over with an invented seed value.
- **10 traces produced**, 70–80 events each (one trace hit a different natural stopping condition
  at 70 events; the other nine hit the `--max-length 80` depth limit).

## Independence from the 132 historical candidates

Each trace was hashed (SHA-256 of its full JSON, truncated to 16 hex chars) immediately after
generation:

| Index | Hash | Total events | REST events |
|---|---|---|---|
| 0 | `f77f0a95af9c320c` | 80 | 76 |
| 1 | `a7032915efed1833` | 80 | 80 |
| 2 | `6c15afea11b67c4f` | 80 | 75 |
| 3 | `af92175904644fba` | 80 | 77 |
| 4 | `2f8de00bc57ceb62` | 80 | 78 |
| 5 | `e9780d7095efe692` | 70 | 70 |
| 6 | `68708534c74e3cfc` | 80 | 76 |
| 7 | `acac617aae3688d9` | 80 | 76 |
| 8 | `ba214d2abda3c0b1` | 80 | 76 |
| 9 | `83cc53e0b06f1b77` | 80 | 78 |

These are **freshly sampled traces from this sprint**, not the `ranking_pilot_3fault/pools/`
corpus and not re-selections from it. No trace was filtered, discarded, or regenerated based on
whether it activates any feature or detects any fault — the pool was generated once, with
`--overwrite`, before any ranking, coverage, or fault-detection step ran against it.

## Ensemble generation (sizes 3 and 5, identical process for every method)

For every one of the 8 production/research ranking functions:
`provengo --batch-mode ensemble --ranking-function=<fn> --size=<3|5> -s
real_fault_detection_sprint/data/fresh_pool.json -o
real_fault_detection_sprint/data/ens_<fn>_size<size>.json .` — the exact same fresh pool, the
exact same command shape, for every method, both sizes. Full tool log in
`logs/ensemble_generation.log`.

Fixed-seed random baselines: `ranking_pilot/scripts/random_candidates.py` (pre-existing,
unmodified) against the same fresh pool, seeds `101`, `202`, `303`, sizes 3 and 5 (6 baseline
ensembles total) — seeds recorded in the script's own stdout and in the filenames
(`ens_random_seed<seed>_size<size>.json`), chosen before any replay or scoring, never tuned
afterward.

## Note on file size (an artifact of the tool, not a sprint anomaly)

`fresh_pool.json` is ~366MB and each individual ensemble file ~110–185MB. This is because every
`REST` event's `data.callback` field embeds a full serialized Rhino `InterpretedFunction`
(~480KB per event, base64 Java serialization) — `provengo`'s own representation of the live
in-model callback for that event, not something this sprint added or could shrink without
touching the sample/ensemble tool itself. This sprint's own tooling (`seven_feature_evaluator.js`,
`evaluate_candidate_3fault.py`) only ever reads `data.lib`/`method`/`url`/`parameters`/
`expectedResponseCodes`, so it is unaffected by this field's size beyond slower JSON parsing
(observed: ~70–130s per `provengo ensemble` invocation against this pool, almost entirely
dominated by reading/writing this field, confirmed by the tool's own "Reading samples file" /
"Read 10 samples" log timestamps a full minute apart for the very first invocation).

## Suggested-scope conformance

Brief suggested 10 fresh traces, ensemble sizes 3 and 5 — matched exactly. "A manageable set of
candidate ensembles" — 8 ranking methods × 2 sizes = 16, plus 3 random seeds × 2 sizes = 6, for
22 total natural-track candidate ensembles, all against the one fresh pool above.
