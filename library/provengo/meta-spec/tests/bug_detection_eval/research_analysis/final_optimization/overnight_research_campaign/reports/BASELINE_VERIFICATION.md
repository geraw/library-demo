# Baseline Verification (Overnight Campaign, Part 4)

Verified directly from source/frozen reports at campaign start, not assumed.

## Repository state
- Branch: `ranking-framework-improvements` (confirmed via `git branch --show-current`).
- `git status --short`: only pre-existing untracked research directories; nothing staged, nothing
  from this campaign committed.
- Disk: 27GB free at start (C: drive, 95% used). Monitored throughout; see
  `INTEGRITY_AND_REGRESSION_REPORT.md` for the full trace of free-space readings.
- Protected files (`dal.js`, `interfaces.library.js`, `lib_stories.js`, `ensemble-code.js`,
  `StrictGuidedRun.java`, original `fault_oracles.py`/`sut_launcher.py`/`replay_driver.py`,
  `doctoral_sut_copies/`): read-only throughout this campaign. No `Write`/`Edit` tool call targeted
  any of them; verified unmodified at the end (see integrity report).

## Ranking configuration, re-verified from source
- `hy3ProfileALogRankingFunction` (ensemble-code.js:663-666): `100 * (0.5 * pilotHybridFrequencyImportance(r, PILOT_PROFILE_A, pilotLogFreq) + 0.5 * r.ctd)`.
- `PILOT_PROFILE_A` (ensemble-code.js:596-599): `{LOAN_BLOCKED:1, BOOK_LOANED_WITH_ACTIVE_HOLD:3, LOAN_AND_HOLD_SAME_PAIR:3, BOOK_WITH_MULTIPLE_ACTIVE_HOLDS:3, USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS:1}`.
- `STATE_FEATURES` (ensemble-code.js:57-61) is a `const` array of exactly the original 5 features.
  **Important correction to this campaign's own framing, surfaced by reading the source directly**:
  the real, unmodified ranking/selection formulas have always scored on all 5 original features
  via a frequency-importance profile, not on a reduced 2-feature set. The "2 retained State
  Features" (`BOOK_WITH_MULTIPLE_ACTIVE_HOLDS`, `USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) established
  by the Phase 6 ablation campaign govern a separate, research-layer FAULT-EVALUATION adapter set
  (which original features' presence is used as a precondition signal when checking for faults
  like F3/F4/C1/C3/B2), not the ranking formula's own feature weighting. This distinction was not
  previously stated explicitly in this form anywhere in the campaign's reports and materially
  affects how Part 7 (individual State weights) must be scoped — see
  `INDIVIDUAL_STATE_WEIGHT_ANALYSIS.md`.
- Ensemble size: **5**, confirmed from `full_15_fault_reassessment/RECOVERY_STATE.md`'s own citation
  of `phase_4_final_validation/reports/FROZEN_FINAL_CONFIGURATION.md` (prior campaign stages had at
  one point mis-cited this as 10; that was corrected in Stage 1 of the `full_15_fault_reassessment`
  sub-campaign and is reconfirmed here).
- CTD: full 26-unit universe (`ensemble-code.js`'s `CTD_UNIVERSE_SIZE`), State/CTD weight 50/50,
  tie-breaking deterministic (lowest lexicographic index tuple among exact-score ties) — all as
  used unmodified by `select_all_functions.js` and this campaign's own `select_weighted_variants.js`.

## Fault inventory status, re-verified from `full_15_fault_reassessment/FULL_15_FAULT_VALIDATION.csv`
and the v4 evaluator's own module docstring:
- **12 faults** validated and generically evaluable since Stage 2/3: B1, B4, B5, B6, F1, F2, F3,
  F4, F5, F6, C1, C3.
- **B3**: resolved in Stage 3.6 (real 23-event pure-REST multi-user trigger, live-confirmed), wired
  into the v4 pipeline. Prior to this campaign, B3 had never naturally occurred in any pool
  (0/1573 traces) — this campaign is the first to give it a genuine, non-manually-inserted chance
  of appearing in an experimental pool (via the Stage 3.7-validated population-seeding mechanism;
  see `B2_B3_SAMPLING_ANALYSIS.md`).
- **B2**: wired via a generalized adapter (Stage 3.5); Stage 3.7 discovered the previously-existing
  "trace" was a finder-only fixture with no real entity-creation events and built an actual
  replayable one. Same natural-non-occurrence situation as B3 before this campaign.
- **C2**: left exactly as the user's last decision — **unresolved, explicitly excluded from the
  evaluable inventory pending the user's discussion with their advisor/collaborator**. Reported as
  `NOT_APPLICABLE` in every per-ensemble record in this campaign, never as `NOT_DETECTED`, and never
  silently dropped from the visible 15-fault inventory (see `FAULT_INVENTORY_15.csv`).
- **Evaluable inventory for this campaign: 14 of 15.**

## State feature observability, re-verified from Stage 3.7's validation data
All 5 original state features are reconstructable from REST events alone (100% agreement on 4/5,
98.2% on the 5th across 110 real traces, with disagreements traced to a trace-truncation edge case
where REST reconstruction is actually *more* complete). This matters specifically for generator-
produced (B2/B3) traces, which carry no native marker events — the real ranking functions'
*internal* feature detection (marker-based, inside the protected `ensemble-code.js`) will score such
traces as having zero original-state-feature presence regardless of true content; this is a known,
disclosed limitation of using generator-produced candidates with the unmodified ranking formulas,
not a bug — see `B2_B3_SAMPLING_ANALYSIS.md` for the full discussion.

## Conclusion
The baseline this campaign tests against is confirmed as: ranking=`hy3ProfileALogRankingFunction`,
State/CTD=50/50 (intra-state weighting = `PILOT_PROFILE_A`, the production default — not the
"2-feature" ablation set, per the correction above), CTD=26 units, size=5, deterministic tie-break,
evaluable fault inventory=14 (C2 excluded pending user decision). This is the starting point for
every comparison in this campaign, not an assumption that it remains optimal.
