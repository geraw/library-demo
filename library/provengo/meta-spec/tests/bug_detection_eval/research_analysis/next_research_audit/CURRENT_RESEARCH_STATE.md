# Current Research State — What Has Actually Been Implemented and Completed

Read-only audit. Branch `parameter-coverage-redesign` @ HEAD `b1bf56f`. Master `44adbe9`. Backup
`parameter-coverage-redesign-backup-ece67d7`. `git status --short` unchanged at 25 lines
throughout this audit; nothing staged, committed, or pushed.

## 1. Inventory

| Component | Location | Status |
|---|---|---|
| Original Provengo model (business rules) | `library/provengo/meta-spec/interfaces.library.js`, `lib_stories.js`, `dal.js` | Untouched by this and the two prior sessions' audits (CONFIRMED — `git diff` empty on all three) |
| 5 original State Features | `ensemble-code.js:57-61` (`STATE_FEATURES` const) | Unchanged (CONFIRMED) |
| CTD, 26-unit feasible universe | `ensemble-code.js:117-349` | Unchanged (CONFIRMED) |
| 7 research ranking functions + production | `ensemble-code.js:606-666` (research), `:470` (production `combinedCoverageFunctionV3`) | Unchanged (CONFIRMED) |
| ESS reachability tool | `library/ess-experiment/src/StrictGuidedRun.java` | Unchanged; role is reachability-proof only, not selection (CONFIRMED, see `CTD_ESS_AUDIT.md`) |
| Doctoral fault-detection infrastructure (Yeshayahu) | `bug_detection_eval/fault_oracles.py`, `sut_launcher.py`, `doctoral_sut_copies/`, `feature-mutants-v001/` | Read-only this session; hash-verified provenance in `doctoral_sut_copies/PROVENANCE.md` (CONFIRMED) |
| 15-fault matrix (B1-B6, F1-F6, C1-C3) | `fault_oracles.py` (`check_<ID>` per fault) | 12/15 VALIDATED_DETECTED, 2 REACHABLE_NOT_YET_DETECTED (B2, B3), 1 UNREACHABLE by design (C2) — `ORACLE_VALIDATION_REPORT.md` §5 (CONFIRMED) |

## 2. What has genuinely been completed, in order

1. **Rhino single-event-actions migration** (commit `5e637c6` and earlier) — ranking functions and
   CTD classification rewritten to read `data.method`/`data.url`/`data.parameters` instead of the
   old `data.model`. Independently re-verified in this audit by reading `ensemble-code.js` directly
   (CONFIRMED).
2. **Doctoral SUT integration** (`DOCTORAL_SUT_INTEGRATION_REPORT.md`,
   `ORACLE_VALIDATION_REPORT.md`) — 14/15 faults given real, paired-validated oracles against live
   healthy/faulty SUTs; B4/B5 fixed in a follow-up round; B2/B3 remain reachable-but-undetected; C2
   confirmed structurally unreachable via `GuidedReachabilityProbe.java` (3/5 steps, natural
   BProgram termination) (CONFIRMED).
3. **Ranking-function screening pilot + robustness follow-up**
   (`tests/ranking_function_screening/`) — selected the 7 research functions audited here.
4. **`ranking_eval_post_fuzzing`** (72/72 real runs, 3 pools) — found and *corrected* a CSV-parsing
   bug in its own analysis script (`CORRECTION_hy2_optimizer_finding.md`); survived a large-file
   I/O corruption incident with a documented, disclosed fix (`INCIDENT_large_file_io_corruption.md`).
   Corrected finding: the genetic optimizer reaches the exact global optimum for all 8 functions,
   every pool, every time at this (10-trace pool, 5-trace ensemble) configuration — i.e. this
   configuration is too easy to separate the functions (CONFIRMED).
5. **`ranking_eval_ensemble3` / `ranking_eval_harder_pilot`** — size-3-vs-5 and harder-pool
   follow-ups to the above.
6. **State Feature discovery** (`research_analysis/state_feature_discovery/`) — 10 new candidate
   features measured against the 132 real 3-fault-pilot candidates; most saturated, one
   (`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS`, 42/132 = 31.8%) genuinely non-saturated.
7. **`ranking_pilot_3fault`** (this session's most load-bearing prior dataset) — 132 real candidates
   (12 pools × 11), real healthy/faulty replay against B1/F1/F6, with honest `REPLAY_INCOMPLETE`
   accounting (185/1,716 pairs). First real fault-detection signal this program has produced from
   generically-generated candidates (CONFIRMED, `RANKING_PILOT_3FAULT_REPORT.md`).
8. **`real_fault_detection_sprint`** (this session, immediately prior task) — one fresh 10-trace
   pool, 22 ensembles (8 functions × 2 sizes + 3 random seeds × 2 sizes), real replay against
   B1/F1/F6. Found+fixed a real bug in the `USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK` feature
   evaluator.
9. **`ranking_audit`** (this session, immediately prior task) — independent re-derivation of
   function formulas from source, confirming `ws1BalancedRankingFunction` is mathematically
   identical to `combinedCoverageFunctionV3`, and `iw2ProfileBRankingFunction` ranks identically to
   both on the existing corpus without being formula-identical.

## 3. Correction to this brief's own premise

This brief's Part 3 opens by naming two experiments to verify: "132 candidates across 12 pools, 11
per pool" and "an independent pool containing 22 candidates." Both numbers are **CONFIRMED** against
raw data, but refer to two different, non-comparable prior tasks, not two phases of one experiment:

- **132 candidates** = `ranking_pilot_3fault` (step 7 above): 12 independently-sampled pools ×
  (8 ranking-selected + 3 fixed-seed random) = 132, verified directly in
  `RANKING_PILOT_3FAULT_REPORT.md:20-24` against its own reconciled file counts.
- **22 candidates** = `real_fault_detection_sprint` (step 8 above): **not 22 raw traces** — the
  underlying fresh pool has only **10 traces** (`real_fault_detection_sprint/data/fresh_pool.json`).
  The 22 is the count of *selected ensembles* derived from that one pool: 8 functions × 2 ensemble
  sizes (3, 5) = 16, plus 3 random seeds × 2 sizes = 6, total 22 — confirmed by listing
  `real_fault_detection_sprint/data/ens_*.json` (16 named-function files + 6 random-seed files).
  This distinction matters: 22 ensembles drawn from one 10-trace pool is a much smaller independent
  sample than "22 candidates" might suggest, and should not be read as comparable in power to the
  132-candidate pilot's 12 independent pools.

## 4. Confidence label legend

CONFIRMED (verified directly in code or raw data this session) / SUPPORTED BY EXISTING DATA
(verified against raw data, but the raw data itself is small-sample or single-configuration) /
PRELIMINARY (limited experiments) / HYPOTHESIS (proposed, untested) / UNKNOWN (not verifiable from
available evidence).
