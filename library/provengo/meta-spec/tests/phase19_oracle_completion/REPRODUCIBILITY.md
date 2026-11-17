# Phase 19 Reproducibility

All commands run from `library/provengo/meta-spec/tests/`.

## Start servers (ports distinct from all prior phases)
```
python ../../../sut/sut.py 23250                                                    # reference
python phase19_oracle_completion/mutant_c1_loan_filter_or_semantics_sut.py 23261    # C1 mutant
python phase19_oracle_completion/mutant_c2_create_echo_normalized_sut.py 23262     # C2 mutant
```
(C3's mutant at 23260, from `phase18_readiness/`, is not needed for anything new in
Phase 19.)

## Regenerate this phase's evidence
```
cd phase19_oracle_completion
python run_c1_c2_full_corpus_diagnosis.py        # -> c1_c2_full_corpus_diagnosis_results.json
                                                  #    (C1: DETECTED=0, TRIGGER_EXECUTED_NO_DIVERGENCE=41, STATE_NOT_REACHED=59)
                                                  #    (C2: DETECTED=87, STATE_NOT_REACHED=13)
python phase19_feasibility_gate_results.py > phase19_feasibility_gate_output.txt
```

## Tests
```
python -m unittest discover -s phase19_oracle_completion -p "test_*.py"
```
(35 tests; the live-server classes auto-skip if 23250/23261/23262 aren't running.)

## Full regression (all historical suites, re-run this phase and found unaffected)
```
python -m unittest discover -s mutation_pilot -p "test_*.py"                              # 55
python -m unittest discover -s ranking_eval -p "test_*.py"                                # 40
python -m unittest discover -s ranking_eval/phase12_diagnostics -p "test_*.py"            # 18
python -m unittest discover -s ranking_eval/phase13_diagnostics -p "test_*.py"            # 14
python -m unittest discover -s phase14b_features -p "test_*.py"                           # 38
python -m unittest discover -s phase15_evaluation -p "test_*.py"                          # 14
python -m unittest discover -s phase15_evaluation/phase16_diagnostics -p "test_*.py"      # 6
python -m unittest discover -s phase17_sensitivity -p "test_*.py"   # 27, needs 23250/23256/23257/23258
python -m unittest discover -s phase18_readiness -p "test_*.py"     # 17, needs 23250/23260
python -m unittest discover -s phase19_oracle_completion -p "test_*.py"  # 35, needs 23250/23261/23262
```
Total: 229 pre-existing + 35 new = 264, all passing.

## No commits made this phase
`git status` shows only new, untracked files under `phase19_oracle_completion/`; zero
changes to `sut.py`, `phase14b_features/`, `phase15_evaluation/` (including its
mutants and results), `phase16_diagnostics/`, `phase17_sensitivity/` (including
`contract_aware_oracle.py`, which stays byte-for-byte unchanged), or
`phase18_readiness/`.
