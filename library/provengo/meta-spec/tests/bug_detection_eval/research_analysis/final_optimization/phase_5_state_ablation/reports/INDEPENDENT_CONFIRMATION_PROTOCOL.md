# Independent Confirmation Protocol

Per the brief's section 10: "if we identify a reduced Feature configuration... if the time or disk
budget does not permit fresh independent pools, report the reduced configuration as preliminary
only." This phase's entire ablation (Experiments A, B, C) ran exclusively on the 11 pools already
used for development/model-selection in Phases 2-4 of this campaign (`v4_pool_0-2`, `v5_pool_0-7`).
No fresh independent pools were generated in this phase -- disk headroom was tight throughout this
session (34GB free at last check, after earlier dropping to single-digit GB) and real SUT replay
time was the binding constraint (27 new real replays already consumed in Experiments A/C; see
`INTEGRITY_AND_REGRESSION_REPORT.md` for the exact count and timing).

**Therefore, per the brief's own fallback: any reduced Feature configuration identified by this
phase (see `FINAL_STATE_FEATURE_RECOMMENDATION.md`) is PRELIMINARY, development-set evidence, not
independently validated.** This protocol specifies exactly what independent confirmation would
require, so a future phase can execute it directly without re-deriving the design.

## If this phase recommends keeping all five features (Outcome D)

No confirmation experiment is required -- the default configuration is unchanged, and Phase 4's
already-completed independent validation (10 fresh pools, `phase_4_final_validation/`) already
covers the full five-feature configuration's real-world performance. No further action needed on
this axis.

## If this phase recommends removing or demoting any feature (Outcomes B or C)

A confirmatory experiment, structured identically to Phase 4's own validation:

1. **Freeze** the reduced feature set exactly as identified in `FINAL_STATE_FEATURE_RECOMMENDATION.md`,
   together with the unchanged ranking formula (`hy3ProfileALogRankingFunction`), CTD (full 26-unit,
   50/50 weight), ensemble size (5), and tie-breaking policy (deterministic). Record a config hash
   and timestamp exactly as `phase_4_final_validation/reports/FROZEN_FINAL_CONFIGURATION.md` did.
2. **Generate genuinely fresh pools** -- at least 10, via `provengo.bat --batch-mode sample
   --overwrite --size 10 --max-length 80`, independent seeds, none of the 11 development pools or
   the 10 pools already used in Phase 4's validation may be reused.
3. **Compare, paired per pool**: full-five baseline vs. the reduced configuration, same ranking
   formula/CTD/weight/size/tie-break/fault-inventory, real SUT replay against the frozen 9-fault
   primary inventory (B1,F1,F6,F2,F5,F3,F4,C3,B2 -- excluding C1 from the denominator per Phase 4's
   established convention; still recorded, not discarded).
4. **Primary metric**: paired difference in distinct faults detected per pool (reduced minus full).
   **Decision rule**: do not adopt the reduced configuration unless it is non-inferior (no
   statistically or practically meaningful loss) across the fresh pools -- parsimony is a tie-breaker
   among equivalent options, not a license to accept a worse-performing smaller set, per the brief's
   section 11 explicit instruction.
5. **Stopping rule**: fixed at the pre-registered pool count; no early stopping, no extension based
   on interim results (same discipline as Phase 4).
6. Reuse Phase 4's existing `src/orchestrate_primary.py` and `evaluate_ensemble_full` machinery
   unmodified -- no new replay infrastructure needs to be built for this confirmation; only the
   feature-subset restriction (`subset_select.js`, built this phase) is new.

## What NOT to do (explicitly, per the brief)

- Do not treat this phase's own 11 development pools as independent confirmation of a reduced set
  identified using those same 11 pools (circular -- the brief's section 10 explicitly forbids this).
- Do not reuse Phase 4's 10 validation pools as "independent" for this new question either -- those
  pools were used to validate the *ranking function* choice (full five features, fixed), not to
  screen the *feature set* itself; reusing them now would let this phase's feature-selection decision
  see data it could, in principle, have been tuned against were the order of operations reversed.
  Genuinely fresh pools are required.

This protocol is intentionally not executed in this phase, consistent with the brief's explicit
instruction to report a preliminary reduced-set finding with a stated confirmation plan rather than
either skip the caveat or spend this phase's remaining budget generating and replaying a fourth
batch of pools.
