# Integrity and Regression Report

## Protected-file integrity

`git diff --stat` against the working tree (nothing committed this phase or any prior phase on
this branch, so the comparison is simply "has the file changed since the clean checkout"), run
at both the start and end of this phase:

| File | Changed? |
|---|---|
| `library/provengo/meta-spec/ensemble-code.js` | No |
| `library/provengo/meta-spec/interfaces.library.js` | No |
| `library/provengo/meta-spec/lib_stories.js` | No |
| `library/provengo/meta-spec/dal.js` | No |
| `StrictGuidedRun.java` (both repo copies) | No |
| `bug_detection_eval/fault_oracles.py` | No |
| `bug_detection_eval/sut_launcher.py` | No |
| `bug_detection_eval/doctoral_sut_copies/*` | No |
| All prior-phase report directories (`real_fault_detection_sprint/`, `ranking_audit/`,
  `research_analysis/next_research_audit/`, `ranking_framework_v2/`, `ranking_framework_v3/`
  — except `ranking_framework_v3/data/stability_analysis.json`, intentionally regenerated this
  phase per `PHASE_4_READINESS.md` §3.1 since it was incomplete, not historical) | No (except the one documented regeneration) |

## Git state

- Branch: `ranking-framework-improvements` (unchanged for the whole phase).
- `master`: `44adbe9` (unchanged). Backup `parameter-coverage-redesign-backup-ece67d7`
  (unchanged).
- `git status --short --untracked-files=no`: empty throughout — nothing staged, committed, or
  pushed.

## Environment issue found and fixed in THIS phase's own tooling (not the research infrastructure)

Early fault-evaluation attempts failed with `RuntimeError: SUT process exited with code 1 before
port ... became ready` for every fault family that spins up a doctoral SUT subprocess. Root
cause, confirmed by replicating the subprocess call directly: this phase's own shell invocations
used `python3`, which on this machine resolves to a Flask-less Windows Store Python stub
(`ModuleNotFoundError: No module named 'flask'`), not the `python` command actually used by
every prior phase's scripts (which has Flask installed). **This was a mistake in how this
phase's own ad-hoc shell commands invoked Python, not a defect in `sut_launcher.py` or any
doctoral SUT** — confirmed by the fact that switching the invocation to `python` immediately
resolved every subsequent replay without any code change. Recorded here rather than silently
corrected, since it cost real time and could recur for the next person running these scripts
from a fresh shell.

## New regression tests added this phase

`tests/test_select_ensemble.py` (4 tests, all passing):
1. The `mink5` reimplementation's Approach-A score matches the real CLI's logged score
   (92.000) on the shared development pool — guards against silent formula drift.
2. Exact-tie detection requires float equality (1e-12), not rounded-score equality.
3. Approach A/B/C feature sets are exactly 5/2/7 with no duplication.
4. The MIN-k state term stays bounded in [0,1].

## Disk usage note

`ranking_framework_v4/data/` is ~1.1GB, almost entirely the 3 pool JSON files (~350MB each),
for the same reason documented in the earlier sprint's `FRESH_CANDIDATE_REPORT.md`: each `REST`
event embeds a full base64-serialized Rhino `InterpretedFunction` callback (~480KB/event), a
`provengo sample` artifact, not something this phase's own tooling adds. Flagged for cleanup
alongside the sprint's own large files if the repository needs trimming.

## Phase 3 leftover resolved

The Phase 3 stability batch (`ranking_framework_v3/scripts/run_stability_all7.sh`) was still
running when this phase began (contrary to Phase 3's own final report, which believed it had
finished). It was left to complete undisturbed; its existing analysis script was re-run once over
the complete data, rather than restarting or duplicating any of its work. See
`PHASE_4_READINESS.md` §3.1 for the resulting data.
