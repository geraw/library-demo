# Phase 17 — Reproducibility

## Start the 4 SUT instances needed (reference + N1 + N2 + N3)

```
cd library/provengo/meta-spec/tests
python mutation_pilot/start_reference_sut.py 23250
python phase15_evaluation/mutant_n1_empty_title_accepted_sut.py 23256
python phase15_evaluation/mutant_n2_delete_loan_noop_sut.py 23257
python phase15_evaluation/mutant_n3_hold_delete_blocked_by_loan_sut.py 23258
```

## Re-run the full-corpus diagnosis (reproduces Section C's 69/31, 97/3, 100/0 counts)

```
cd library/provengo/meta-spec/tests/phase17_sensitivity
python run_full_corpus_diagnosis.py
```
Writes `full_corpus_diagnosis_results.json`. Read-only over the already-frozen
`../phase15_evaluation/fresh_pools/pool01..10.json` — generates no new traces.

## Re-run the saturation/feasibility analyses (no SUT required)

```
python feasibility_gate.py
python generator_saturation_analysis.py
```

## Run all new tests

```
python -m unittest discover -s . -p "test_*.py" -v
```
`TestDiagnosticInstrumentationAgainstRealCorpus` requires the reference SUT (23250)
running; it will `SkipTest` cleanly (not fail) if unreachable.

## Run the full historical regression suite

```
cd library/provengo/meta-spec/tests
for d in mutation_pilot ranking_eval ranking_eval/phase12_diagnostics ranking_eval/phase13_diagnostics phase14b_features phase15_evaluation phase15_evaluation/phase16_diagnostics phase17_sensitivity; do
  python -m unittest discover -s "$d" -p "test_*.py"
done
```
Expected: 212/212 passing (185 pre-existing + 27 new), 0 failures.
