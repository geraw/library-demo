# Implementation Changelog — Phase 3

Continues directly on branch `ranking-framework-improvements` (unchanged from Phase 2, still at
`b1bf56f`). Master `44adbe9` and backup `parameter-coverage-redesign-backup-ece67d7` untouched.
All work is new files under `research_analysis/ranking_framework_v3/`; **no existing file,
research-owned or protected, was modified** (verified at the end of this report). Nothing staged,
committed, or pushed.

## Change 1 — Reusable write-read observation mechanism (`src/trace_observer.py`)

**Issue** (brief §2.1): the 9 faults Phase 2 left unimplemented are STATE/BODY+STATE type — the
bug only shows in a *later read*, not the write's own response — and no shared infrastructure
existed to relate a write event to a later read by entity identity.

**What was built**: `TraceObserver`, built on a real finding confirmed from actual trace JSON
(not assumed from any docstring): **writes and reads encode entity references two different
ways** in the same trace. POST/DELETE events (`data.parameters.<field>`) carry a plain
model-local number (Phase 2 already found this for F2/F5). GET events carry an `"@{TYPE<n>}"`
RTV placeholder string in `data.parameters` (when used as a query filter) and the same
placeholder embedded directly in `data.url` for resource-specific reads
(`"/books/@{BOOK3}"`). Conflating the two encodings would silently never match anything — kept
as two separate extraction functions (`entity_key_from_plain_number` /
`entity_key_from_placeholder`), unified into one id_map-compatible key format (`"BOOK3"`).
`TraceObserver` tracks per-entity create/delete lifecycle (handling delete-then-recreate-same-id)
and exposes `find()`/`path_keys()`/`read_param_key()`/`write_param_key()` for fault-specific
finders to compose.

**A bug caught by the new module's own unit tests, before any real-SUT use**: `find()` matches a
method + path **suffix** (`endswith`), which is correct for collection-level creates
(`POST /loans`) but silently matches NOTHING for a resource-specific path with extra segments
(`DELETE /loans/{user}/{book}`, `DELETE /holds/{id}`, `GET /books/{id}`) — `"...{book}".endswith("/loans")`
is false. First caught as 3 failing unit tests (`test_f3_positive_unfiltered_read`,
`test_f4_positive`, `test_c3_positive`), not discovered empirically against a real trace. Fixed by
using `find(method, "")` (matches any path, since `str.endswith("")` is always true) plus an
explicit `path_keys()` filter wherever the match needs a specific entity in a multi-segment path —
documented inline at every call site that needed it, not silently patched over.

**Validation**: 7/7 unit tests, `tests/test_trace_observer.py`, pure logic, no SUT.

## Change 2 — STATE/BODY+STATE fault adapters for F3, F4, C1, C3, and B2 (`src/state_fault_adapters.py`)

**Issue** (brief §2.2, resolving the discrepancy the brief itself flags): Phase 2's own list of
"remaining faults" (F3, F4, B2, B4, B5, B6, C1, C3 — 8 identifiers) does not match
`fault_oracles.py`'s actual 14-fault `ORACLES` dict once B1/F1/F6/F2/F5 (already handled) are
subtracted: the real remaining set is **9**, not 8 — **B3 was missing from Phase 2's list**,
confirmed by reading `ORACLES` directly rather than trusting the prior report's prose.

**What was built, and why only 5 of the 9**: each fault's own `fault_oracles.py` docstring states
its precondition shape precisely. Four were judged tractable from a naturally-sampled trace
without any dedicated scenario: F3 (loan+2 holds+return+delete-one-hold+later `/holds` read), F4
(loan+return+reloan-by-different-user+filtered `/loans` read), C1 (2 loans+filtered read+
unfiltered read), C3 (2 books+delete first+create third+read-back). **B2 was added beyond the
brief's own list** after a direct scan showed its base "crossed" shape (u1 loans b1 & holds b2;
u2 loans b2 & holds b1) occurs in 69/220 real traces (31%) — not rare at all, unlike B3/B4/B5/B6
whose docstrings specify much longer, more precisely-ordered multi-step dances with no such
base-shape evidence. This follows the brief's own "do not leave a fault unimplemented merely
because integration requires effort" instruction: once the data showed B2's core shape was common,
not implementing it would have been exactly that.

**Scope deliberately not attempted**: B3, B4, B5, B6 — their documented preconditions (e.g. B4's
9-step cache-dirty-then-recreate-then-release-both-leases dance, B5's "a THIRD loan must set
specific internal cross-reference fields before the trigger") require a dedicated scripted
sequence, not a pattern a generic finder can locate in an arbitrary natural trace. See
`COMPLETE_FAULT_CAPABILITY_MATRIX.md` and `ORACLE_VALIDATION_RESULTS.md` for what their own
positive controls additionally revealed (not merely an engineering-effort judgment — real
evidence).

**Validation — unit tests (pure logic, no SUT)**: 12/12 pass, `tests/test_state_fault_adapters.py`
(includes 2 negative cases per fault, confirming the finder does NOT fire on an incomplete shape).

**Validation — real SUT replay (small sample)**: see `ORACLE_VALIDATION_RESULTS.md` for the full
account; summary — C3 **DETECTED** on a real natural trace; F3, F4, B2 **NOT_DETECTED** on
applicable natural traces (0 infra errors in every case); all four's underlying oracles were then
positive-controlled directly (run via their own `fault_oracles.py` scripted scenario) to determine
whether NOT_DETECTED means "genuine negative on this trace" or "the fault doesn't currently
activate at all" — outcome differs by fault, see below.

## Change 3 — F2 root-cause investigation (brief §2.3)

**Issue**: Phase 2 reported F2 NOT_DETECTED on one applicable natural trace and left the cause
open (precondition insufficient? adapter missed an observation? oracle correctly says no fault?).

**What was done**: ran `fault_oracles.check_F2` directly against the real `F2`-faulty SUT (its own
minimal 4-call scripted scenario, not the adapter) as a positive control. Result: **`detected=True`**
— the oracle itself fires correctly under its own precondition. Combined with Phase 2's finding
that the *faulty arm's* response on the natural trace showed the *correct* (non-buggy) value, this
is a double-confirmed **genuine negative**, not an adapter defect: the natural trace's longer,
more-interleaved precondition does not activate this specific fault, even though it structurally
satisfies the documented precondition shape. No adapter change was needed or made.

## Change 4 — Positive controls for F3, F4, B2, B3, B4, B5, B6, C1 (brief §2.2 point 9 & §2.4)

**What was done**: for every fault NOT in the original B1/F1/F6/F2/F5 generic set, ran its own
`fault_oracles.py` scripted scenario directly (not through any adapter) to establish, independent
of natural-trace sampling, whether the fault can activate AT ALL under the current SUT code.

**Result — a materially important, and partially surprising, finding**:
| Fault | Own scripted scenario | Notes |
|---|---|---|
| F3 | **detected=True** | Oracle fires correctly |
| F4 | **detected=True** | Oracle fires correctly |
| C1 | **detected=True** | Oracle fires correctly |
| B4 | **detected=True** | Oracle fires correctly |
| B5 | **detected=True** | Oracle fires correctly |
| B6 | **detected=True** | Oracle fires correctly |
| **B2** | **detected=False**, 3/3 repeated runs | Does not activate even on its own documented trigger |
| **B3** | **detected=False**, 3/3 repeated runs | Does not activate even on its own documented trigger |

B2 and B3 are exactly the two faults `fault_oracles.py`'s own code comment labels
"not-yet-reachability-verified" — this independently reconfirms that label with fresh evidence,
3 repeats each, ruling out one-off flakiness as the explanation. This matters directly for
`COMPLETE_FAULT_CAPABILITY_MATRIX.md`: B2's NOT_DETECTED on a natural trace (Change 2) should be
read as "this fault may not currently be triggerable at all under this SUT version," not as an
adapter gap — a meaningfully different, more cautious conclusion than "needs more candidates."

## Change 5 — Extended ranking-function stability probe (brief §3)

Extends Phase 2's 3-function × 3-repeat probe to all **7 research ranking functions**, target 10
repeats each (≥10 "if computationally inexpensive" — measured at ~1 run/56–90s depending on
system load; run in the background throughout this phase's other work; see
`ALL_RANKING_FUNCTIONS_STABILITY.md` for how many repeats each function reached and the full
per-function distinct-ensemble/exact-tie/Jaccard results). Script:
`scripts/run_stability_all7.sh`, analysis: `scripts/analyze_stability.py` (canonicalizes by pool
trace index via content hash, not file order, and checks **exact** score equality, not rounded).

## Change 6 — Tie-breaking strategies A–D (brief §4, `src/tie_breaking.py`)

Implemented as pure research-layer selection logic over a set of *already-discovered* equally
(exactly) scored ensembles — none of them touch `StrictGuidedRun.java` or any ranking formula.
Strategy D's secondary objective is a simple, explicitly-labeled entity-touch-set Jaccard-diversity
proxy, **not** a reimplementation of the real 5/7 State Features or 26-unit CTD universe (that
logic stays in `ensemble-code.js`, untouched) — see `TIE_BREAKING_IMPLEMENTATION.md` for why a
simplified, clearly-labeled proxy was judged acceptable here. 11/11 unit tests pass,
`tests/test_tie_breaking.py`.

## Change 7 — Does tie-breaking affect actual fault detection? (brief §5)

Took 2 pairs of same-function, same-pool, same-size, exact-score-tied, *different-trace*
ensembles discovered by Change 5 (`ws1BalancedRankingFunction` and `mink2RankingFunction`,
each with two genuinely different 3-trace selections at the identical top score) and ran the
**full currently-available detector set** (B1/F1/F6 generic + F2/F5 BODY + F3/F4/C3/B2 STATE)
against each. Script: `scripts/tie_breaking_fault_experiment.py`. Result in
`TIE_BREAKING_FAULT_DETECTION_RESULTS.md`.

## Change 8 — State-feature configuration readiness (brief §6) and a discrepancy correction

**Finding**: Phase 1's `real_fault_detection_sprint/src/seven_feature_evaluator.js` **already**
implements exactly what brief §6 asks for (`CONFIGURATIONS = {A: original 5, B: +CROSSED_LOAN_HOLD,
C: +USER_RELOANS, D: both}`, `configCoverage()`) — re-verified working against `fresh_pool.json`
in this pass, no new code needed.

**A real, consequential discrepancy caught**: three consecutive reports this session
(`ranking_audit` → `next_research_audit` → Phase 2's `STATE_FEATURE_VALIDATION.md`) repeated,
without independent re-derivation each time ("time-boxed — flagged" by the second of them), that
`CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS` occurs in **31.8%** of "the one independent pool" and is
"the standout finding of the whole state-feature research line." Tracing this to its origin
(`state_feature_discovery/RECOMMENDED_FEATURE_SETS.md`) shows it comes from the **original
discovery-phase simulator**, not the real, bug-fixed `seven_feature_evaluator.js` run against
real independent trace data. Re-measuring directly with the CURRENT evaluator: **0/10 (0%)** on
`fresh_pool.json`, **8/120 (6.7%)** on the larger `ranking_pilot_3fault` natural-pool set — both
far below 31.8%. See `STATE_FEATURE_CONFIGURATION.md` for the full account; this does not
retract the feature's correctness (confirmed correct in Phase 2) but does retract the specific
discrimination number three reports have now repeated uncritically.

## Change 9 — Ensemble-size configurability smoke test (brief §7)

Ran `provengo ensemble` at sizes 3, 5, and 10 against `fresh_pool.json` (10 traces). All three
completed without error. Size 10 (== pool size) degenerates sanely: a `WARN` log line
("Desired suite size is the same size as the size of samples, therefore sample will stay the
same") and the whole pool is returned unchanged — a real, useful edge-case finding for
`ENSEMBLE_SIZE_READINESS.md`, not a bug.

## Final integrity check

```
git branch --show-current          -> ranking-framework-improvements
git log -1 --oneline                -> b1bf56f (unchanged)
git status --short --untracked-files=no   -> (empty: no tracked file changed)
git diff -- ensemble-code.js dal.js lib_stories.js interfaces.library.js \
    fault_oracles.py sut_launcher.py replay_driver.py StrictGuidedRun.java   -> (empty: byte-identical)
```

All new files are under `research_analysis/ranking_framework_v3/`. No file under
`real_fault_detection_sprint/`, `ranking_audit/`, `next_research_audit/`, or `ranking_framework_v2/`
was modified — only read.
