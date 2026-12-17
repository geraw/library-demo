# Stage 3.5, Task 4: Unified Evaluation Pipeline

## 13 of 15 faults are wired into one generic per-trace pipeline

`scripts/evaluate_selected_ensemble_v3.py` extends Stage 3's v2 (10 original + B4/B5/B6) by
swapping B2's finder/detector for the corrected generalized version (Task 1), in a **copy** of
`state_fault_adapters.py`'s `FINDERS`/`DETECTORS` dicts -- that module, and every other protected
file, remains byte-identical (confirmed by `git diff`).

**Wired in (13):** B1, F1, F2, F3, F4, F5, F6, C1, C3, B2 (corrected), B4, B5, B6.
**Not wired in (2), each with a reproducible, documented reason (not a silent exclusion):**
- **B3** -- proven mathematically unreachable given the current `mutants.py` source
  (`STAGE_3_5_B3_ACTIVATION.md`).
- **C2** -- oracle-validated and activation-proven via a scripted direct-API trigger, but proven
  unreachable by the Provengo model's own generation mechanism, and not fairly incorporable into
  Ranking-Function evaluation without a model change (`STAGE_3_5_C2_REACHABILITY.md`).

## Status vocabulary

The full six-status vocabulary is preserved exactly as it has been throughout this research
program: `DETECTED`, `NOT_DETECTED`, `NOT_APPLICABLE`, `NOT_EVALUATED`, `REPLAY_ERROR`,
`ORACLE_ERROR`. Internally, `REPLAY_INCOMPLETE` (per-trace label) rolls up to the ensemble-level
`REPLAY_ERROR` via `_ensemble_status_from_adapter_result` -- the SAME function v2 already used,
reused here rather than reimplemented (see `STAGE_3_5_REGRESSION_RESULTS.md` for why that
distinction mattered in practice).

## Fault activation recorded independently of the 6-status outcome

Per the brief's Task 4 instruction, each per-trace record in `per_trace` carries its own
`classification` (`NOT_APPLICABLE` / `REPLAY_INCOMPLETE` / `DETECTED` / `NOT_DETECTED`)
**separately from** whether a candidate was found at all (`len(candidates) > 0`, visible via
`candidates_checked` in the record) -- so "the precondition shape never occurred" (activation)
and "the precondition occurred but the oracle didn't catch it" (detection) are never conflated,
exactly as the original architecture already did for the other faults.

## No technical error is ever counted as a miss

- `NOT_APPLICABLE` (no candidate found) and `REPLAY_ERROR` (candidate found, replay failed) are
  structurally distinct branches in every adapter -- confirmed by the regression fix in Task 1,
  which caught and corrected exactly a case where they were being incorrectly conflated.
- `ORACLE_ERROR` is reserved for the adapter-call-level `_safe()` wrapper catching an unexpected
  Python exception in an entire fault-family's evaluation (unchanged from v2).

## What this pipeline does NOT do

It does not generate new candidate pools, does not run any Ranking Function, and does not touch
CTD or State Feature scoring -- it only evaluates a GIVEN selected ensemble's real fault-detection
outcome, exactly like v2 before it. Running it against real Ranking-Function-selected ensembles
for comparison purposes is explicitly Stage 4 of the master campaign, not this stage.
