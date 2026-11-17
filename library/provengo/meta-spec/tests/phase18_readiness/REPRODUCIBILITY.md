# Phase 18 Reproducibility

All commands run from `library/provengo/meta-spec/tests/`.

## Start servers (ports distinct from all prior phases)
```
python ../../../sut/sut.py 23250                                              # reference
python phase18_readiness/mutant_c3_loan_filter_validation_removed_sut.py 23260  # C3 mutant
```
(N1/N2/N3 servers at 23256/23257/23258, from `phase15_evaluation/`, are only needed to
re-run `phase17_sensitivity`'s own live-integration tests -- not needed for anything
new in Phase 18.)

## Regenerate this phase's evidence
```
cd phase18_readiness
python run_c3_full_corpus_diagnosis.py        # -> c3_full_corpus_diagnosis_results.json (DETECTED=37, STATE_NOT_REACHED=63)
python phase18_feasibility_gate_results.py > phase18_feasibility_gate_output.txt
python selector_scaling_benchmark.py
```

## Tests
```
python -m unittest discover -s phase18_readiness -p "test_*.py"
```

## Full regression (all historical suites, run this phase and found unaffected)
```
python -m unittest discover -s mutation_pilot -p "test_*.py"
python -m unittest discover -s ranking_eval -p "test_*.py"
python -m unittest discover -s ranking_eval/phase12_diagnostics -p "test_*.py"
python -m unittest discover -s ranking_eval/phase13_diagnostics -p "test_*.py"
python -m unittest discover -s phase14b_features -p "test_*.py"
python -m unittest discover -s phase15_evaluation -p "test_*.py"
python -m unittest discover -s phase15_evaluation/phase16_diagnostics -p "test_*.py"
python -m unittest discover -s phase17_sensitivity -p "test_*.py"   # needs 23250/23256/23257/23258 running
python -m unittest discover -s phase18_readiness -p "test_*.py"     # needs 23250/23260 running
```

## No commits made this phase
`git status` shows only new, untracked files under `phase18_readiness/`; zero changes
to `sut.py`, `phase14b_features/`, `phase15_evaluation/` (including its mutants and
results), `phase16_diagnostics/`, or `phase17_sensitivity/`.
