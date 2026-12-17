# Experimental Protocol — Approach A/B/C State-Feature Comparison

## Design summary

A **paired, within-pool** comparison. Each of 3 freshly-generated, mutually independent candidate
pools (10 traces each) is scored and selected **three times** — once per feature configuration
(A/B/C) — with every other condition held fixed:

| Held fixed across A/B/C | Value |
|---|---|
| Candidate pool | same 10-trace pool, per comparison |
| Ensemble size | 5 |
| Ranking formula | `mink5`-equivalent (MIN-5 state redundancy + CTD, 50/50) |
| CTD definitions/weighting | real, unmodified `ensemble-code.js` CTD computation |
| Optimizer | exhaustive enumeration (C(10,5)=252 combinations), not GeneticOptimizer |
| Tie-breaking policy | deterministic: lowest lexicographic trace-index tuple among exact (1e-12) ties |
| Fault inventory | frozen 10-fault list (`PHASE_4_READINESS.md` §3.2) |
| Replay/oracle semantics | Phase 2/3's adapters, unmodified, same fault_ids list every time |

**The only thing that varies between A/B/C is which state features feed the state term** —
Approach A: 5 original; B: 2 validated new; C: all 7 combined (`FINAL_FEATURE_SET_DEFINITIONS.md`).

## Why exhaustive search instead of the real `provengo ensemble` CLI

The CLI's ranking functions read `STATE_FEATURES` as a hardcoded constant inside the protected
`ensemble-code.js` — there is no flag to substitute a different feature list, and that file must
not be edited. Reimplementing the identical formula in the research layer, parameterized by
feature list, was the only way to hold the ranking formula mathematically fixed while varying the
feature set — exactly what the brief's section 6 isolation requirement demands. Exhaustive search
at this pool size (252 combinations, milliseconds) also sidesteps `PHASE_4_READINESS.md` §3.1's
finding that the real optimizer never produces a stable selection among tied scores — a
confound this comparison cannot afford.

**Correctness of the reimplementation was independently validated**, not assumed: on the shared
development pool (`real_fault_detection_sprint/data/fresh_pool.json`, used ONLY for this
validation check, never as one of the 3 independent evaluation pools below), the reimplementation
computed a Approach-A score of 92.000000 for ensemble size 5 — an exact match (to the CLI's own
3-decimal reporting) of the real `provengo ensemble --ranking-function=mink5RankingFunction`
run's logged result ("`GeneticOptimizer generated an ensemble of size 5 with rank 92.000`",
`real_fault_detection_sprint/logs/ensemble_generation.log:220`). Automated as
`tests/test_select_ensemble.py::test_mink5_matches_real_cli_score_on_shared_dev_pool`.

## Pool generation (development vs. independent evaluation — kept separate)

- **Development pool**: `real_fault_detection_sprint/data/fresh_pool.json` (generated in an
  earlier phase). Used only to (a) validate the reimplementation's correctness against real CLI
  ground truth, and (b) as the shared pool for the already-existing 7-function stability batch.
  **Never used to select or tune anything evaluated in the main A/B/C comparison below.**
- **Independent evaluation pools**: `pool_0.json`, `pool_1.json`, `pool_2.json` — three fresh,
  mutually independent 10-trace pools, each generated this phase via
  `provengo --batch-mode sample --overwrite --size 10 --max-length 80 -o <path> .` (identical
  command, identical model revision `b1bf56f`, no `--seed` flag exists in this CLI version — see
  `FRESH_CANDIDATE_REPORT.md`). No trace was filtered, discarded, or regenerated based on whether
  it activates a feature or detects a fault.

**Scope reduction, disclosed**: the brief suggested targeting ~10 independent pools "if
computationally feasible." Given this phase's actual time budget — most of it consumed by real
SUT replay, not pool generation — **3 independent pools were generated and fully carried through
selection and replay**, explicitly smaller than the suggested target. This is a real reduction in
statistical power, not a silent one; every downstream report treats n=3 findings as PRELIMINARY,
never as confirmed.

## Independence verification

All 30 traces across the 3 pools were hashed (SHA-256, first 16 hex chars) immediately after
generation; all 30 hashes are distinct — no trace repeats within or across pools, and none
match any trace in the `fresh_pool.json` development pool used only for validation:

| Pool | Trace hashes (truncated) |
|---|---|
| `pool_0.json` | a603546c5accbdc8, 3a1fe6acfa06daec, eb1cea4bf135aabe, f569ab8fe5132d95, 928f8219e54334af, 1e864ebb57f66481, 628015deb82212f3, 91214a8345117cca, 78f49b3ef52ca8a5, d5d89cfb6dc22c4e |
| `pool_1.json` | 4f8b9c5bfd6b75b0, ee66f660637f5e18, 458dfdeb0a4ceff1, 11e93bef48116fa9, 050e89b3a73b0341, 96068432e91ea948, af0fcd21ac0a3253, e439f03239da2670, 5d5b19a7da081613, 6042afcc2a54918b |
| `pool_2.json` | a88dc3426132109c, 0f9268848642a28e, 76c8e7b5c3632fb7, 52dece79a7145e78, 331876e18799c588, a621bb62581c9255, 65fd6eb9e7f75c2c, 87f8ffac43dd2cad, 033c5f57c70e7466, 99a0beeea480c559 |

No trace was filtered, discarded, or regenerated based on activating any feature or detecting any
fault — each pool was generated once with `--overwrite`, before any extraction, selection, or
replay step ran against it.

## Selection pipeline, per pool, per approach

1. `extract_pool_features.js <pool>.json <extraction>.json` — real per-trace state-feature hits
   (original 5 via the unmodified `ensemble-code.js`'s own marker-matching logic; new 2 via the
   unmodified `seven_feature_evaluator.js`) and real CTD units hit (via `ensemble-code.js`'s own
   `ctdParameterCoverageDetails`). Pure extraction, no ranking math.
2. `select_ensemble.py <extraction>.json {A|B|C} <select>.json` — exhaustive search + frozen
   tie-break, as above.
3. `evaluate_selected_ensemble.py <pool>.json <select>.json <label> <eval>.json` — replays the
   selected 5-trace ensemble through the frozen fault inventory using Phase 2/3's unmodified
   adapters, derives the correct ensemble-level 6-status classification from each adapter's
   per-trace records (never from their lossy top-level boolean convenience dict — see that
   script's module docstring for why this distinction matters).
4. `aggregate_results.py` — collects all 9 (3 pools × 3 approaches) selection+evaluation pairs
   into the paired comparison in `FAULT_DETECTION_COMPARISON.md` / `STATISTICAL_ANALYSIS.md`.

## Statistical unit of analysis

The **pool** is the unit (brief section 10: "the comparison is paired because Approaches A, B,
and C use identical pools... do not treat multiple Ensembles from the same pool... as independent
observations"). With 3 pools, this yields n=3 paired observations per comparison (e.g. B−A,
C−A) — reported with means and the full per-pool breakdown, explicitly labeled PRELIMINARY, no
formal significance test attempted (see `STATISTICAL_ANALYSIS.md`).
