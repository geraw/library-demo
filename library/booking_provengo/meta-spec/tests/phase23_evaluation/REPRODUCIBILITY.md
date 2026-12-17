# Phase 23 Reproducibility Instructions

## 1. Start the reference SUT and all 6 mutants (each in its own process)
```
python library/booking_sut/sut.py                                                      # :23252 reference
python library/booking_provengo/meta-spec/tests/phase23_evaluation/mutants/mutant_m1_resource_slot_removed.py       # :23353
python library/booking_provengo/meta-spec/tests/phase23_evaluation/mutants/mutant_m2_employee_slot_removed.py       # :23354
python library/booking_provengo/meta-spec/tests/phase23_evaluation/mutants/mutant_m3_active_check_inverted.py       # :23355
python library/booking_provengo/meta-spec/tests/phase23_evaluation/mutants/mutant_m4_resource_delete_guard_wrong_fk.py # :23356
python library/booking_provengo/meta-spec/tests/phase23_evaluation/mutants/mutant_m5_double_cancel_allowed.py        # :23357
python library/booking_provengo/meta-spec/tests/phase23_evaluation/mutants/mutant_m6_cancelled_still_blocks_slot.py  # :23358
```

## 2. Run the SUT's own unit tests (no server needed - uses Flask's test_client)
```
python library/booking_sut/test_sut.py
```

## 3. Run the feature verifier's synthetic tests (no server needed)
```
python library/booking_provengo/meta-spec/tests/phase23_evaluation/test_booking_features.py
```

## 4. Validate all 6 mutants against the live reference+mutant servers (step 1 required)
```
python library/booking_provengo/meta-spec/tests/phase23_evaluation/validate_mutants.py
```

## 5. Generate a fresh trace pool (reference SUT from step 1 required, port 23252)
```
provengo sample --overwrite --size 10 --max-length 60 -o <absolute_output_path> library/booking_provengo
```

## 6. Validate replay fidelity against the reference
```
python library/booking_provengo/meta-spec/tests/phase23_evaluation/validate_replay_against_reference.py <trace_file>
```

## 7. Run the method-blind feasibility pilot (all 7 servers from step 1 required)
```
python library/booking_provengo/meta-spec/tests/phase23_evaluation/run_method_blind_pilot.py <trace_file>
```

## Notes
- `provengo sample`'s `-o` path is resolved relative to the Provengo project directory when
  relative - use an absolute path to avoid writing into a nested, unintended location.
- All ports (23252 reference, 23353-23358 mutants) were deliberately chosen distinct from
  library-demo's own historical port ranges (23242, 23250-23262) to avoid colliding with any
  leftover process from earlier phases in a long-running session - verify with `netstat -ano`
  before reusing a port if servers were ever left running across sessions.
