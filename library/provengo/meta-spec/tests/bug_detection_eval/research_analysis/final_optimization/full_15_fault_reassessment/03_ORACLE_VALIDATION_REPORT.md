# 03 — Oracle Validation Report (Stage 2 audit)

This is not a re-implementation of oracle work — it is an independent, source-level re-verification
of the existing `fault_oracles.py` / `ORACLE_VALIDATION_REPORT.md` / `ALL_FAULTS_REACHABILITY_REPORT.md`
evidence, per the master brief's explicit instruction not to assume historical diagnoses are
correct without checking the source, and to inspect the original Oracle code directly.

## 1. Does an Oracle exist, for each of the 15 faults?

14 of 15: yes (`fault_oracles.py`'s `ORACLES` dict has one `check_<ID>` entry each for B1-B6,
F1-F6, C1, C3). C2 deliberately has none — confirmed by direct inspection of the file (a comment
block explains why, and `test_fault_oracles.py::test_c2_has_no_oracle_entry` asserts
`"C2" not in fo.ORACLES`).

## 2. Does each Oracle check the correct faulty behavior (not a loosely related symptom)?

Verified by reading every `check_<ID>` function's assertion logic directly (not its docstring
alone) against the corresponding mutation in `library/mutants-v003/mutants.py`,
`doctoral_sut_copies/library_sut_netbox_gitea.py`, or `feature-mutants-v001/server.py`:

- Each assertion targets the *specific* field/relationship/status the fault's own mutated code
  path is documented to corrupt (e.g. F2/F5 check the exact wrong **id value**, not merely "an
  error occurred"; F3/B3 check that a specific hold **id** is or isn't present in a follow-up read,
  not just a count; B4/B5 check that the **wrong loan id** specifically is returned, not just that
  a loan exists).
- Two real precondition bugs were found and fixed in this oracle's own history, both already
  disclosed in `ORACLE_VALIDATION_REPORT.md` and re-verified here by reading the current code: (a)
  B6's original sequence gave one user two simultaneous loans, which the SUT itself rejects (400),
  silently preventing the delete from ever happening and producing a false positive on the
  *healthy* arm — fixed by using two separate borrowers; (b) B4 and B5's first sequences reached
  Provengo-level reachability without ever activating the mutation branch, root-caused to an
  incomplete precondition (not a wrong assertion) and fixed without touching `mutants.py`.

## 3. Can any Oracle produce a false positive?

Across every paired healthy/faulty run recorded in `ORACLE_VALIDATION_REPORT.md` §7 (14/14 testable
faults, both rounds), **every healthy-arm run returned `detected=False`** — zero false positives
recorded. This audit did not re-run the live paired validation (out of scope for a read-only Stage
2 audit — see integrity report), but did re-run the scripted, no-live-SUT regression suite
(`test_fault_oracles.py`): **31/31 passed** just now, confirming the assertion logic itself has not
regressed since that report was written.

## 4. Does each Oracle require specific preconditions, and can it inspect the necessary state?

Yes for every implemented oracle — each `check_<ID>` function explicitly constructs its fault's
documented precondition via the `Client` wrapper before asserting, and every assertion operates on
response bodies / follow-up `GET` reads already available through the existing REST API (no
oracle needs state the SUT doesn't expose).

## 5. Is each Oracle compatible with the existing Replay Driver?

Yes. `fault_oracles.py`'s own `Client` class is a thin wrapper that reuses
`replay_driver.http_request` verbatim (never reimplements HTTP logic) — confirmed by reading
`Client._req`, which delegates directly. B1/F1/F6 (status-only) are additionally confirmed
compatible with `replay_driver.ExpectationCheck`'s existing status-code oracle, which the
module's own header comment states is "already sufficient" for these three.

## 6. Is each Oracle integrated into the generic evaluation pipeline actually used by experiments?

**This is where the audit found the most important, previously-undisclosed gap.** See
`02_FAULT_INVENTORY_15.md`'s "central finding" section and `05_FAULT_ACTIVATION_ANALYSIS.md`.
Short version: 10 of 14 implemented oracles (B1, F1, F2, F3, F4, F5, F6, C1, C3, B2) are wired into
the generic per-trace pipeline (`evaluate_selected_ensemble.py`'s `FROZEN_FAULT_INVENTORY`); B4,
B5, B6, and B3 are not, despite B4/B5/B6 being fully oracle-validated.

## 7. Positive / negative / applicability controls

- **Positive control** (a known-faulty scenario the Oracle correctly flags): present and
  evidenced for all 12 VALIDATED_DETECTED faults, via real paired live-SUT runs
  (`ORACLE_VALIDATION_REPORT.md` §7, `paired_validation_results.json`).
- **Negative control** (a healthy scenario the Oracle correctly does not flag): present for the
  same 12, same evidence source — zero false positives across every healthy run, in both
  validation rounds.
- **Applicability control** (a scenario where the fault's own preconditions are deliberately not
  satisfied, confirming the Oracle reports `NOT_APPLICABLE` rather than a false `DETECTED`): **not
  found as a dedicated, separately-documented test** for any of the 15 faults in the existing
  reports or test suite. The generic adapters' `NOT_APPLICABLE` status code path exists in
  `evaluate_selected_ensemble.py`'s `_ensemble_status_from_adapter_result` (confirmed by reading
  it), so the *mechanism* is implemented, but no report claims a dedicated applicability-control
  run was ever executed to prove that mechanism actually fires correctly rather than silently
  defaulting. **This audit does not claim applicability controls are validated** — this is an
  honest gap, flagged for Stage 3, not fabricated evidence.

## 8. Scientific-integrity note

No original Oracle, SUT, or model file was modified by this audit. The only command executed was
`python test_fault_oracles.py` (scripted, no live SUT process started or stopped). No new trace
pools were generated. No candidate-pool replay was run.
