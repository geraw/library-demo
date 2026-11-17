# Phase 18 Section 6 -- Contract-Aware Oracle Re-Verification

Re-read `phase17_sensitivity/contract_aware_oracle.py` and
`test_contract_aware_oracle.py` fresh this phase (not trusted from Phase 17's narrative
alone), against the task's 9-point checklist:

1. Correct status comparison: confirmed -- `HISTORICAL_STATUS_ONLY` byte-for-byte
   reproduces `replay_driver.ExpectationCheck.match`'s status-only comparison
   (`TestHistoricalModeUnaffected`, 4 tests, re-run this phase: pass).
2. Correct response-body validation: confirmed for field-presence/type on 2xx responses
   (`TestContractAwareModeCatchesBodyDefects`, tests 5/6/8: wrong type, missing field,
   bad list-item shape -- re-run: pass).
3. Correct handling of missing bodies: confirmed (test 9, `None` 2xx body -- this is
   the exact case Phase 17 found and fixed a real bug in; re-run: pass).
4. Correct JSON validation: confirmed (test 11, malformed JSON represented as `None`
   body, handled without a crash).
5. Correct dynamic ID normalization: **not exercised by any of the 13 tests** --
   re-checked the module directly this phase: `contract_aware_oracle.py` does not
   itself perform id substitution; it operates on already-captured `actual_body` data
   from `replay_driver.py`, which performs id mapping upstream, before the oracle ever
   sees a response. This is correct by construction (the oracle consumes
   already-normalized data) but means the ORACLE module itself has no dedicated id-
   normalization test -- flagged as a minor test-coverage gap, not a defect.
6. Correct handling of expected errors: confirmed (test 10, error-status bodies are
   never contract-checked in either mode).
7. Correct handling of unexpected but contractually-relevant fields: not separately
   tested (the built contract only checks for REQUIRED fields' presence/type; it does
   not flag UNEXPECTED extra fields as a violation) -- this is a deliberate, disclosed
   design choice (Phase 17), not re-opened or changed this phase.
8. Correct classification of network failures: confirmed (test 12, `None` status
   represented and handled).
9. Correct reference-baseline validation: confirmed structurally -- the
   `expected_reference_status_at_trigger` check in
   `precondition_trigger_instrumentation.diagnose_one_trace` (used for N1/N2/N3/C3
   alike) classifies a non-conforming reference as `INVALID_BASELINE` before any
   mutant comparison is attempted; re-confirmed no `INVALID_BASELINE` rows exist in
   either `full_corpus_diagnosis_results.json` or `c3_full_corpus_diagnosis_results.json`
   (all reference replays conformed as expected).

**No body-aware detection is claimed anywhere in this phase without a demonstrated real
contract violation catch** -- C3 (the only mutant implemented this phase) is a pure
status-code defect and never needed or exercised `CONTRACT_AWARE` mode at all; the
oracle's body-awareness capability remains validated only by Phase 17's synthetic tests
plus the historical-mode-unaffected regression tests, not by a new real-SUT
demonstration in this phase (none of C1/C2 -- the candidates that would have needed it
-- were implemented).

The historical `mutation_pilot/replay_driver.py` oracle itself was re-confirmed
unmodified this phase (`git status` / `git diff` show zero changes to that file, to
`sut.py`, or to `contract_aware_oracle.py` since Phase 17).
