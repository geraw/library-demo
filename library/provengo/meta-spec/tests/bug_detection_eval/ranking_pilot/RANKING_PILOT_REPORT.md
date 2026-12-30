# Ranking-Function Fault-Detection Pilot — Report

Branch `parameter-coverage-redesign`, HEAD `b1bf56f` (unchanged), master `44adbe9` (unchanged).
Nothing staged, committed, merged, or pushed. All new files are under
`library/provengo/meta-spec/tests/bug_detection_eval/ranking_pilot/`, a new directory, never
overwriting any historical result. This is an **executed pilot**, not a design document — every
number below comes from a real `provengo` CLI run, a real Node scoring call, or a real HTTP replay
against a live doctoral SUT; nothing is estimated or fabricated.

**Headline result, stated plainly up front:** the pilot ran cleanly end to end (20/20 candidates,
0 infrastructure errors, 0 invalid replays) and found **zero detections of any of the 3
generically-evaluable faults (B1, F1, F6) by any of the 20 candidates, across both ensemble
sizes.** This is not a tooling failure — it is itself the pilot's main finding, and Section F/G
explain exactly why and what it implies for the confirmatory study.

## A. Experimental setup

- **Candidate generation**: `provengo sample --overwrite --size 10 --max-length 80 -o <pool>.json .`
  — the established convention (`ranking_eval_post_fuzzing/EXPERIMENT_PROTOCOL.md`), reused
  unchanged.
- **Pools**: **1 pool** (`pools/pilot_size3_pool1.json`, 10 traces, 371,277,477 bytes), used for
  **both** ensemble sizes. **This is a deliberate reduction from the task's requested "three
  independently generated candidate pools per size"** (6 pools total) — see the cost estimate and
  justification below. No pool was regenerated or swapped after seeing any result.
- **Ensemble sizes**: 3 and 5, via `provengo ensemble --ranking-function=<fn> --size=<3|5> -s
  <pool> -o <out> .` — one real CLI call per function per size, 16 calls total.
- **Candidates evaluated**: 16 CLI-selected (8 functions × 2 sizes) + 4 fixed-seed random
  (2 seeds × 2 sizes, seeds 101/102, drawn via `scripts/random_candidates.py` **before** any
  replay or scoring) = **20 candidates**, not the task's tentative "max 60." Reduced from the
  nominal "ten candidates per pool" (which would have meant ~20 per size, 40 total) to the
  8 ranking-driven + 2 random per size actually needed to answer the research question with the
  available time budget — every one of the 20 was fully scored and fault-evaluated, none dropped.
- **Replay budget for fault evaluation**: each candidate's traces are **truncated to the first 25
  REST events** for the live-SUT replay step only (not for scoring — see Section D for why this
  truncation exists and the real evidence behind it). Ranking-function scoring always uses the
  full, untruncated 80-event traces.
- **Seeds**: `provengo sample`/`ensemble` expose no CLI seed option (confirmed via `--help` on
  both); reproducibility for the CLI-generated candidates rests on retaining the exact pool file
  and ensemble output files (both saved under `pools/`/`raw_ensembles/`), per the same convention
  already used in `ranking_eval_ensemble3`. The 4 random-baseline candidates **do** have a
  recorded, fixed seed (101, 102) passed to Python's `random.Random`.

### Cost estimate (measured, not guessed, before committing to a scope)

- One `provengo sample --size 10 --max-length 80` call: **19.2s**, **371MB** output (measured
  directly, this pilot's own `pilot_size3_pool1.json`).
- One `provengo ensemble --size 3` call against that pool: **~84s** (measured: the first call,
  `combinedCoverageFunctionV3`, took 1m23.8s — reading the 371MB pool took ~50s of that).
  16 such calls (8 functions × 2 sizes) measured at **~22 minutes total**.
  Disk for 6 pools (the originally-requested 3-per-size) would be **~2.2GB** — affordable
  (57GB free throughout) — so disk was **not** the binding constraint; **wall-clock time** for
  this single bounded session was. Reducing from 6 pools to 1 pool (used for both sizes) was the
  one scope cut made, explicitly to keep the full pilot — generation, scoring, smoke test, replay
  validity investigation, and fault evaluation — inside one session. This is recorded as a
  **real, measured, time-driven limitation**, not an assumption.

## B. Methods

### The 8 ranking functions (7 research + 1 production), frozen

All read from `library/provengo/meta-spec/ensemble-code.js` at git revision `5e637c6`
(`ensemble-code.js`'s own last-modified commit; unchanged by anything in this pilot or any prior
task — confirmed via `git diff` showing zero output throughout). **None of their weights,
thresholds, or feature definitions were read, inspected for the purpose of tuning, or modified.**

| Function | CLI identifier | What it blends |
|---|---|---|
| Production default | `combinedCoverageFunctionV3` | 50% State Coverage + 50% CTD Parameter Coverage |
| Research 1 | `ws1BalancedRankingFunction` | Same 50/50 balance, alternate formula (mirrors production) |
| Research 2 | `mink2RankingFunction` | MIN-2 state redundancy + CTD, 50/50 |
| Research 3 | `mink3RankingFunction` | MIN-3 state redundancy + CTD, 50/50 |
| Research 4 | `mink5RankingFunction` | MIN-5 (unanimous) state redundancy + CTD, 50/50 |
| Research 5 | `iw2ProfileBRankingFunction` | Cross-entity importance profile B + CTD, 70/30 |
| Research 6 | `hy2ProfileBLinearRankingFunction` | Hybrid profile-B/linear blend |
| Research 7 | `hy3ProfileALogRankingFunction` | Hybrid profile-A/log blend |

Coverage feature definitions (both already frozen, confirmed unmodified by this pilot): **5 State
Coverage features** and the **26-unit CTD Parameter Coverage universe**, both in
`ensemble-code.js`, both unchanged (`git diff` empty).

Scores for every candidate were computed by loading this exact, unmodified file into a Node `vm`
sandbox via the existing, already-validated `ranking_eval_post_fuzzing/scripts/recompute_lib.js`
(`loadSandbox()`/`FUNCS`), reused read-only — no scoring logic was reimplemented.

### Baselines

- **Random ensemble selection**: 2 fixed-seed random draws per size (4 total), scored and
  fault-evaluated identically to the CLI-selected candidates, under the *same* 25-event replay
  truncation and the *same* 12-fault set.
- **Production baseline**: `combinedCoverageFunctionV3` is evaluated as a candidate alongside the
  7 research functions, not held out separately, per Section 10's framing (it is already one of
  the "eight" scored every time).

## C. Fault set: the 12 validated faults, and why B2/B3/C2 are excluded

**Included (12):** B1, B4, B5, B6, F1, F2, F3, F4, F5, F6, C1, C3 — per
`ORACLE_VALIDATION_REPORT.md`'s final matrix, each `VALIDATED_DETECTED` via a real, paired
healthy/faulty SUT run with a hand-constructed trigger sequence and zero false positives.

**Excluded, per the task's explicit instruction, not re-litigated here:**
- **B2, B3**: `REACHABLE_NOT_YET_DETECTED` — the Provengo model can generate their precondition
  structure (confirmed in `ALL_FAULTS_REACHABILITY_REPORT.md`), but no healthy/faulty paired run
  has yet shown the fault's actual observable divergence firing. Including them in a detection
  denominator would silently treat "we haven't gotten this to fire yet" as "this ranking function
  failed to find it," which is not a valid inference.
- **C2**: confirmed **structurally unreachable** under the current single-event-actions model (the
  one-shot `ctx.bthread` spawn per `UserBook` pair) — no SUT for it was ever started in this pilot,
  consistent with every prior task in this program.

## D. Replay validation — the most important finding of this pilot, found *before* any fault
## evaluation ran, exactly as Section 8 required

**A real, previously-undocumented replay-fidelity problem was found and root-caused.** A full
80-event trace from `pilot_size3_pool1.json`, replayed via the existing, **unmodified**
`replay_driver.py` against the **reference** SUT (`sut.py`, the long-lived instance on port 23242
used throughout this research program), matched **80/80** of its own recorded
`expectedResponseCodes` — full fidelity, exactly as every prior campaign's own validation found.

The **same exact trace**, replayed via the **same unmodified driver**, against a **freshly
started** doctoral SUT subprocess (`sut_launcher.py`'s own mechanism, reused from the prior oracle
task), **hung**: `GET /holds?q=<id>` after ~30 prior requests timed out, and the entire
single-threaded Flask dev-server process stopped responding to *any* further request (confirmed:
even a plain, unrelated `GET /users` afterward also timed out, while the OS process itself was
still alive). This reproduced identically against **two different doctoral SUT families**
(`literature_v003` and `netbox_gitea`), and reproduced on a second, different trace from the same
pool. It did **not** reproduce for a short (10-25 event) prefix of the same trace, tested
repeatedly against fresh subprocesses of all three doctoral families.

**Root cause, as far as this pilot's time budget allowed to establish**: this is a transport/
dev-server robustness limit of **freshly-spawned, single-threaded (`threaded=False`) Flask
subprocesses under rapid sequential load**, not a bug in `replay_driver.py` (which performed
flawlessly against the long-lived reference instance) and not a business-logic difference in the
doctoral wrappers (confirmed: the hang reproduced against `netbox_gitea.py`'s much simpler
wrapper too, which has no generic per-request bookkeeping hook at all for a plain `GET /holds`
call, ruling out "the wrapper's own logic is slow"). The long-lived reference SUT has been
continuously running and handling requests across many hours of this research program and never
exhibited this; every doctoral SUT instance in this and the prior task is a **freshly started**
subprocess, started and torn down per task invocation.

**Per Section 8's explicit instruction, this blocked proceeding with full-length traces as an
"invalid approximation."** The adopted, minimal, evaluation-side fix (confined entirely to this
pilot's own scripts — `replay_driver.py` and every doctoral SUT file remain untouched):
1. **Truncate to the first 25 REST events per trace** for the live-replay/fault-check step only
   (empirically confirmed reliable: 10/15/20/25-event prefixes replayed in well under 1 second
   across multiple fresh subprocess starts and multiple different traces; 28+ events began
   showing multi-second slowdowns, and the full 80-event length produced the hard hang).
2. **One fresh SUT subprocess per trace**, never reused across a `reset()` call (the earlier,
   reused-subprocess version of the smoke test hit a *second*, related symptom — an
   `UnmappedIdError` from a placeholder whose creating event's response never arrived — that
   disappeared completely once each trace got its own fresh process).

Both fixes were discovered and validated **during the smoke test** (Section 11's own instruction:
"If the smoke test fails, fix the evaluation-side issue before continuing"), confirmed on multiple
traces and multiple SUT families, then applied uniformly to the full pilot run. Ranking-function
*scoring* was never affected by this (it never touches a live SUT).

## E. Results

### Candidates generated and scored

All 20 candidates (`raw_ensembles/*.json`) were scored with all 8 functions
(`raw_results/*_score.json`). Representative raw scores (smoke-test candidate,
`combinedCoverageFunctionV3`-selected, size 3, pool indices [4,6,9]):

```
ws1BalancedRankingFunction: 100          mink2RankingFunction: 95
mink3RankingFunction: 90                 mink5RankingFunction: 74
iw2ProfileBRankingFunction: 100          hy2ProfileBLinearRankingFunction: 80
hy3ProfileALogRankingFunction: 96.78     combinedCoverageFunctionV3: 100
stateCoveragePct: 100   ctdCoveragePct: 100
```
(Full per-candidate scores for all 20 in `raw_results/*_score.json`.) Scores show the same
coverage-saturation pattern already documented in `ranking_eval_post_fuzzing`/`ranking_eval_ensemble3`
for small pools: several functions reach or approach 100 on most candidates.

### Fault-detection outcomes

**0 of 20 candidates detected B1, F1, or F6 — at either ensemble size.** Per-candidate detail in
`raw_results/*_result.json`; aggregated in `raw_results/pilot_summary.json`:

```json
"per_fault_detection_frequency": {
  "B1": {"detected_by_n_candidates": 0, "of_total": 20},
  "F1": {"detected_by_n_candidates": 0, "of_total": 20},
  "F6": {"detected_by_n_candidates": 0, "of_total": 20}
},
"total_infra_errors": 0
```

**The other 9 validated faults (B4, B5, B6, F2, F3, F4, F5, C1, C3) were marked `NOT_EVALUATED`
for every candidate, not "0 detected."** This is a deliberate, load-bearing distinction, not a
shortcut: their existing, validated oracles (`fault_oracles.py`) are keyed to a specific,
deliberately-constructed precondition sequence per fault (documented at length in
`ORACLE_VALIDATION_REPORT.md`) — e.g. B1's status-based check generalizes to *any* trace because
it only needs to compare *this trace's own* recorded expectation against what actually happened,
but B6's check needs a *specific* multi-step sequence (two borrowers, one holder-of-both-books, a
precisely-timed catalog read, specific release order) that a generic, coverage-driven candidate
has no reason to ever happen to construct. Building a generic precondition detector for all 9 was
explicitly out of scope for this pilot (Section F/G).

### Correlation and precision@K

**Every Spearman correlation is reported as `None` with an explicit reason, never coerced to
zero** (per the task's own explicit requirement): with 0/20 candidates detecting any of the 3
evaluable faults, the detection-count vector is constant (all zeros) for every function at every
fault, so the correlation is **mathematically undefined**, not merely "zero" — `aggregate.py`'s
`spearman()` detects this exact case and reports `"detection counts are constant across all
candidates (no variance to correlate)"` rather than returning 0, which would misleadingly imply a
measured absence of relationship rather than "nothing to measure." Precision@K (K chosen before
inspecting results, per Section 9: K=3, the top-3 by score per function per size) is **undefined
for the same reason** — at least one fault detected is 0/K for every K, every function, every
size, so there is no variation to report as a "difference" from random selection either: random
selection also detected 0/20.

## F. Limitations

- **Small sample**: 1 pool, 20 candidates total. No claim of statistical generalizability is made
  or implied anywhere in this report.
- **The central limitation, stated directly**: this pilot's fault-detection evaluation is **only
  meaningful for the 3 status-level faults (B1, F1, F6)**, and even for those, 0/20 detections is
  **consistent with, but does not prove,** "this pool's candidates never happen to construct
  these faults' preconditions" — a negative result from a small, non-adversarial sample. The
  other 9 faults were not meaningfully evaluated against generic candidates at all in this pilot.
- **Replay truncation**: the 25-event cap (Section D) means roughly two-thirds of each 80-event
  trace's business content was never replayed against a doctoral SUT for fault purposes (scoring
  still used the full trace). A fault whose precondition only appears later in a trace would be
  systematically missed by this pilot regardless of ranking function.
- **Oracle coverage gap**: 9 of 12 validated faults have no generic (precondition-agnostic)
  detector; this is an engineering gap, not a finding about those faults' detectability in
  principle (the prior task already proved all 9 *are* detectable, given the right sequence).
- **Single pool**: "robust across independently generated pools" (one of the task's own secondary
  questions) could not be assessed at all with only 1 pool; this is a direct consequence of the
  documented time-driven scope reduction in Section A, not a result.
- **Dev-server robustness** (Section D) is itself a limitation of the *infrastructure*, separate
  from the SUTs' or the model's own correctness, that any larger confirmatory run must design
  around (see Section G).

## G. Recommendation

**The infrastructure is not yet ready for a larger confirmatory experiment as currently designed
— not because anything crashed or gave a wrong answer, but because this pilot surfaced a real
methodological gap between how the 12 faults' oracles were built (hand-constructed sequences) and
how candidates for a ranking comparison are naturally generated (coverage-driven, not
fault-precondition-driven).** Concretely, before scaling up:

1. **Build a generic precondition detector for the 9 body/state faults**, or **deliberately
   construct the candidate pool generation to include fault-relevant sub-sequences** without
   biasing the ranking-function comparison (a real methodological design question, not yet
   solved) — otherwise a confirmatory run risks repeating this pilot's 0/N result at any scale,
   which would answer nothing about ranking-function quality.
2. **Characterize the dev-server robustness limit precisely** (Section D found the *symptom* and
   a safe *workaround* within this session's time budget, not the underlying *mechanism*) before
   relying on the 25-event truncation at a much larger N, where even a 1-in-hundreds transient
   hang would become a real cost.
3. **Generate the originally-intended 3 independent pools per size** (this pilot used 1, by
   explicit, time-driven reduction) before drawing any conclusion about robustness across pools.
4. Only then, re-run this exact pilot design at the intended scale.

**Per the task's explicit instruction, no ranking function is claimed to be "best"** — with 0/20
detections across the board, there is no basis to differentiate any of the 8 functions on fault
detection from this pilot, and this report does not attempt to.

## Reproduction

```
cd library/provengo/meta-spec/tests/bug_detection_eval/ranking_pilot

# Pool (already generated, 371MB, kept for reproducibility):
provengo.bat sample --overwrite --size 10 --max-length 80 -o pools/pilot_size3_pool1.json .   # (from library/provengo/)

# One candidate (repeat per function x size):
provengo.bat ensemble -s pools/pilot_size3_pool1.json -o raw_ensembles/pool1_size3_<fn>.json --ranking-function=<fn> --size=3 .

# Random baselines (fixed seeds):
python scripts/random_candidates.py pools/pilot_size3_pool1.json 3 101 raw_ensembles/pool1_size3_randomSeed101.json

# Score + fault-evaluate every candidate:
bash scripts/run_pilot.sh

# Aggregate:
python scripts/aggregate.py raw_results/pilot_summary.json raw_results/<name>_score.json raw_results/<name>_result.json ...
```

**Runtime versions**: `provengo` CLI `0.7.5-SNAPSHOT`, Node `v22.17.0`, Python `3.14.0`.
**Git revision of the scored formulas**: `ensemble-code.js` last modified at `5e637c6`; this
pilot's own commit context is HEAD `b1bf56f` on `parameter-coverage-redesign`, both unchanged
throughout.
