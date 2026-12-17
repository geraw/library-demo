# Integrity and Regression Report

## Protected files: untouched

`git status`/`git diff` confirm `library/provengo/meta-spec/ensemble-code.js` has zero diff
against HEAD throughout this phase. `fault_oracles.py`, `sut_launcher.py`, the doctoral
`replay_driver.py`, `doctoral_sut_copies/`, the original Provengo model, DAL, ESS, and
`StrictGuidedRun.java` were read but never modified. Branch remained `ranking-framework-improvements`
throughout. Nothing was staged, committed, or pushed (`git status --short` shows only pre-existing
untracked files from earlier phases, no staged changes).

## Regression check: zero reimplementation gap for the 5 original features

`subset_select_7.js` restricted to mask 31 (5 originals, 2 new features off) reproduces the real,
unmodified `hy3ProfileALogRankingFunction`'s own score exactly on `v4_pool_0`'s `[0,1,7,8,9]`
ensemble: **100 = 100**. See `ALL_SEVEN_FEATURES_INVENTORY.md` for the full verification.

## Disclosed divergence: `seven_feature_evaluator.js` vs. the real marker, and how it was handled

`src/verify_seven_feature_consistency.js` found 6 of 21 pools where the standalone
`seven_feature_evaluator.js` reimplementation's `LOAN_BLOCKED` (once also
`USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS`) count disagrees with the real marker-based
`pilotStateFeaturesHitByTrace`, off by exactly 1 trace. Resolution: the 5 originals' per-trace
hits are sourced from the real marker everywhere in this phase's selection engine;
`seven_feature_evaluator.js` is used only for the 2 new features, which have no marker at all.
Full detail in `ALL_SEVEN_FEATURES_INVENTORY.md`.

## Procedural issue found and disclosed: fresh pools were generated before the freeze file existed

The brief requires freezing the challenger configuration (section 7/8) **before** generating any
Phase-6 fresh pool. This phase's pool-generation script (`scripts/generate_pools_p6.sh`) was
deliberately stopped early via `TaskStop` immediately after being launched, specifically to
enforce that ordering (the challenger had not yet been decided). **`TaskStop` killed the
orchestrating bash wrapper but not the already-spawned native `provengo.bat`/Java process tree**,
which continued running unsupervised. By the time this was discovered (checking disk usage showed
4.1GB unexpectedly already consumed), 12 of 15 pools already existed and the 13th was mid-write;
the process was allowed to finish naturally to 15 rather than interrupted mid-write a second time.

**Why this does not compromise the independent validation's integrity**: no selection, scoring,
or replay was performed against any Phase-6 pool before `data/frozen_config_p6.json` was written.
The challenger decision (sections 4-7: the 128-subset exhaustive math and the mandatory A-H real
replays) was derived **entirely** from the 11 pre-existing development pools and the cross-phase
replay cache (Phases 2/4/5) -- never from the content of any `pools_p6/*.json` file. The freeze
file's own `note` field records this disclosure and the exact timing. Independence of the 15
pools from all 21 prior pools (not just non-leakage into the challenger decision) was separately
verified by hashing, below.

## Independence verification (15 fresh pools vs. 21 prior pools)

`src/verify_independence_p6.py`: 210 trace hashes collected from all 21 prior pools (11
development + 10 Phase-4 fresh); 150 trace hashes from the 15 Phase-6 fresh pools (15 x 10).
**Overlap: 0. Duplicates within the 15 fresh pools: 0. No prior pool files missing.**
`VERIFIED_INDEPENDENT = True`. Raw data: `data/independence_verification_p6.json`.

## Infrastructure issue found and fixed: wrong Python interpreter broke the first replay attempt

The first run of the 13 mandatory real replays failed uniformly (`SUT process exited with code 1
before port ... became ready` on every item, both the body and state fault adapters). Root-caused
directly (not guessed): the orchestrating script's `python3` resolved to the Microsoft Store
WindowsApps Python alias, which lacks the `flask` package the doctoral SUT copies require. Since
`sut_launcher.py` spawns child SUT processes via `sys.executable` (the *calling* process's own
interpreter, by design -- this is correct, protected code, not a bug in it), running the
orchestration script under that interpreter broke every SUT launch. **No protected file was
modified to fix this.** The fix was simply invoking the orchestration script with the
already-installed `C:\Users\layan\AppData\Local\Programs\Python\Python314\python.exe` (confirmed
to have `flask` 3.1.3 installed), which is what prior phases' sessions evidently used. All 13
mandatory replays were re-run cleanly after this fix; the two all-`ORACLE_ERROR`/`REPLAY_ERROR`
placeholder result files from the broken run were deleted before re-running, not retained or
averaged in.

## Disk space

Never dropped below 28GB free at any point this phase (floor: 5GB), ending at 28GB free. Phase-6's
own data (`pools_p6/`: ~5.3GB for 15 pools, `all128/`: <1MB, replay outputs: a few hundred KB)
added roughly 5.4GB total to the already-known 25GB of disposable `ranking_pilot_3fault/` data
flagged for deletion in an earlier phase (still not deleted -- destructive-delete permission was
denied by the tool classifier in that earlier phase and was not re-attempted here, out of this
phase's scope).

## Status-vocabulary integrity

Every replay result in this phase (`data/new_replays/*.json`, `data/new_replays_p6/*.json`)
preserves the full six-status vocabulary (DETECTED/NOT_DETECTED/NOT_APPLICABLE/NOT_EVALUATED/
REPLAY_ERROR/ORACLE_ERROR) via the unmodified, imported `evaluate_ensemble_full`. No status was
ever recoded; the two initially-broken replay attempts correctly surfaced as REPLAY_ERROR/
ORACLE_ERROR (never silently coded as a miss) before being discarded and re-run.
